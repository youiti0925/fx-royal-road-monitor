"""足を 1 本ずつ進める再生と、研究のシミュレータとの突き合わせ (CYCLE2_PLAN 4.7)。

「今」は足 j の終値。判断は足 0..j だけで行う。時計は読まない。
"""

from __future__ import annotations

import dataclasses
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Mapping

import numpy as np

from fx_monitor.execution.ledger import SCHEMA, Ledger
from fx_monitor.execution.notifier import Notifier, NullNotifier, format_alert
from fx_monitor.execution.risk import AccountSpec, plan_trade_structural
from fx_monitor.execution.risk_gate import GateLimits, evaluate, state_from_ledger
from fx_monitor.execution.rules import (PaperRule, allowed_range, is_validated, rule_matches)
from fx_monitor.execution.sim_gateway import SimGateway
from fx_monitor.market import clock
from fx_monitor.market.bars import completed_upto, load_ohlc_csv
from fx_monitor.market.event_coverage import load_covered_calendar
from fx_monitor.market.events import event_s_block
from fx_monitor.research import params as P
from fx_monitor.research import sim
from fx_monitor.research.c2.exits_c2 import exit_by_id_c2
from fx_monitor.research.c2.factors_c2 import compute_factors_c2
from fx_monitor.research.c2.prereg_c2 import prereg_hash
from fx_monitor.research.c2.profiles import (Profile, build_context_c2, build_store_c2,
                                             nights_held)
from fx_monitor.research.c2.triggers_c2 import find_triggers_c2, prepare_books
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.costs import COST_TAGS, spread_pips
from fx_monitor.research.stats import (breakeven_win_rate, longest_losing_streak,
                                       max_drawdown_r)
from fx_monitor.research.triggers import Trigger

CLOSED_MESSAGE = "この期間は検証・保留のために閉じています"
_DAY_S = 86400
_DAY_CODES = ("DAILY_LOSS", "CONSECUTIVE_LOSSES")


@dataclass(frozen=True)
class ReplayResult:
    ledger: Ledger
    n_signals: int
    n_taken: int
    n_blocked: int
    n_skipped: int
    summary: dict
    triggers: Mapping[str, Trigger] = field(default_factory=dict)


def load_context(profile: Profile, *, m5_path: Path | None, h1_path: Path, t_to: int,
                 owner_dir: Path = Path("owner_inputs")) -> ResearchContext:
    """t_to より後に終わる足は、読んだ直後に捨てる。"""

    def read(path: Path, tf: str):
        bars = load_ohlc_csv(Path(path), tf)
        bars = bars.slice(0, completed_upto(bars, t_to))
        if not len(bars):
            raise ValueError("指定の期間より前の足がありません")
        return bars

    h1 = read(h1_path, "H1")
    m5 = None
    if profile.base_tf == "M5":
        if m5_path is None:
            raise ValueError("この設定には M5 の足が要ります")
        m5 = read(m5_path, "M5")
    store = build_store_c2(profile, m5=m5, h1=h1)
    return build_context_c2(profile, store,
                            calendar=load_covered_calendar(Path(owner_dir)))


def _targets(rule: PaperRule, ctx: ResearchContext, profile: Profile, t_from: int,
             t_to: int) -> list[Trigger]:
    prepare_books(ctx, profile)
    cache: dict = {}
    out = []
    for t in find_triggers_c2(ctx, profile, rule.tf):
        if not t_from <= t.t_close_k < t_to:
            continue
        factors: Mapping = {}
        # 形が合うものだけ因子を計算する
        if rule.filters() and rule_matches(dataclasses.replace(rule, filt=None, extra_filt=()),
                                           t, {}):
            key = (t.tf, t.k, t.side)
            if key not in cache:
                cache[key] = compute_factors_c2(ctx, profile, t.tf, t.k, t.side)
            factors = cache[key]
        if rule_matches(rule, t, factors):
            out.append(t)
    out.sort(key=lambda t: (t.t_close_k, t.id))
    return out


def replay(rule: PaperRule, profile: Profile, *, m5_path: Path | None, h1_path: Path,
           t_from: int, t_to: int, account: AccountSpec, limits: GateLimits = GateLimits(),
           cost_tag: str = "x1", ledger: Ledger, notifier: Notifier = NullNotifier(),
           owner_dir: Path = Path("owner_inputs"),
           state_root: Path = Path("research_state/c2")) -> ReplayResult:
    if rule.profile_id != profile.profile_id:
        raise ValueError("規則とプロファイルが合いません")
    lo, hi = allowed_range(rule, profile, is_validated(rule, state_root))
    if not lo <= t_from < t_to <= hi:
        raise ValueError(CLOSED_MESSAGE)
    if ledger.records():
        raise ValueError("台帳が空ではありません。再生は新しい台帳に書きます")

    ctx = load_context(profile, m5_path=m5_path, h1_path=h1_path, t_to=t_to, owner_dir=owner_dir)
    base = ctx.store.tfs[profile.base_tf].bars
    pip = ctx.pip
    spec = exit_by_id_c2(profile.profile_id, rule.exit_id)
    cost = COST_TAGS[cost_tag]
    events = ctx.usable_events()
    cal = ctx.cache[("c2", "calendar")]
    s_events = [e for e in cal.events if e.tier == "S"]
    gateway = SimGateway(cost, cost_tag, pip, events)
    trigs = _targets(rule, ctx, profile, t_from, t_to)
    q2a = account.quote_to_account

    rule_dict = asdict(rule)
    ledger.append("RUN_START", {
        "rule": rule_dict, "account": asdict(account), "limits": asdict(limits),
        "cost_tag": cost_tag, "profile_id": profile.profile_id, "t_from": t_from, "t_to": t_to,
        "prereg_hash": prereg_hash(Path(state_root) / "prereg"), "schema": SCHEMA,
        "mode": "paper"})

    positions: dict[str, dict] = {}
    pending: list[tuple] = []
    day_limit_sent: set[int] = set()

    def base_payload(trig: Trigger) -> dict:
        return {"tf": trig.tf, "kind": trig.kind, "side": trig.side,
                "currency": account.currency}

    def signal(trig: Trigger, decision: str, first_block: str | None, gate, state) -> None:
        ledger.append("SIGNAL", {
            "trigger_id": trig.id, "t": trig.t_close_k, "side": trig.side, "kind": trig.kind,
            "tf": trig.tf, "decision": decision, "first_block": first_block,
            "blocks": [asdict(b) for b in gate.blocks], "state": asdict(state)})

    def poll(pid: str, visible) -> None:
        pos = positions[pid]
        out = gateway.poll(pos, visible)
        if out is None:
            return
        fill, res = out
        trig = pos["trig"]
        pnl = res.pips * pip * pos["units"] * q2a
        ledger.append("CLOSE", {
            "position_id": pid, "outcome": res.outcome, "fill": fill.to_dict(),
            "pips": res.pips, "r": res.r, "pnl_account": pnl, "bars_held": res.bars_held,
            "nights_held": nights_held(res.entry_t, res.exit_t),
            "balance_after": ledger.balance() + pnl})
        del positions[pid]
        notifier.emit(format_alert("CLOSE", {
            **base_payload(trig), "t": res.exit_t, "outcome": res.outcome, "pips": res.pips,
            "r": res.r, "pnl_account": pnl}))

    def open_pending(items: list[tuple], visible) -> None:
        opened = 0
        already = len(ledger.open_positions())
        for trig, gate, state in items:
            if already + opened >= limits.max_open_positions:
                # 同じ足で先に約定したもの (同じ足の中で決済したものも含む) がある
                signal(trig, "SKIPPED", "POSITION_OPEN", gate, state)
                continue
            out = gateway.open(trig, spec, visible)
            if isinstance(out, sim.SimResult):
                signal(trig, "SKIPPED", out.reason or out.outcome, gate, state)
                continue
            fill, res = out
            now_account = dataclasses.replace(account, balance=ledger.balance())
            plan = plan_trade_structural(trig.side, res.entry, res.stop, res.target,
                                         now_account, pip)
            if plan.rejected:
                signal(trig, "SKIPPED", plan.rejected, gate, state)
                continue
            fill = dataclasses.replace(fill, units=plan.units)
            signal(trig, "TAKE", None, gate, state)  # 判断の記録が約定の記録より先
            notifier.emit(format_alert("SIGNAL_TAKE", {
                **base_payload(trig), "t": trig.t_close_k, "units": plan.units,
                "risk_pips": plan.risk_pips, "risk_account": plan.risk_account}))
            pid = f"P-{trig.id}"
            ledger.append("OPEN", {"position_id": pid, "trigger_id": trig.id,
                                   "plan": asdict(plan), "fill": fill.to_dict(),
                                   "exit_id": spec.exit_id})
            notifier.emit(format_alert("OPEN", {
                **base_payload(trig), "t": fill.fill_t, "price": fill.actual_price,
                "units": plan.units}))
            positions[pid] = {"trig": trig, "spec": spec, "units": plan.units,
                              "entry": res.entry}
            opened += 1
            poll(pid, visible)  # ENTRY の足の中で決済することがある

    j0 = int(np.searchsorted(base.t_close, t_from, side="left"))
    prev_day = clock.trading_day_start(int(base.t[j0 - 1])) if j0 > 0 else None
    i_trig = 0
    for j in range(j0, len(base)):
        now = int(base.t_close[j])
        visible = base.slice(0, j + 1) if (positions or pending) else None
        # 1. 開いている位置の決済
        for pid in list(positions):
            poll(pid, visible)
        # 2. NY 17:00 をまたいだ最初の足
        day = clock.trading_day_start(int(base.t[j]))
        new_day = prev_day is not None and day != prev_day
        prev_day = day
        # 3. 前の足で関門を通ったものを、この足の始値で約定させる
        #    (この足の終値で関門を評価する前に済ませる。持ち高を数え落とさないため)
        if pending:
            open_pending(pending, visible)
            pending = []
        if new_day:
            unrealized = sum(
                (float(base.c[j]) - p["entry"]) * (1 if p["trig"].side == "LONG" else -1)
                * p["units"] * q2a for p in positions.values())
            ledger.append("MARK_DAY", {"t": now, "balance": ledger.balance(),
                                       "open_positions": len(positions),
                                       "unrealized_account": unrealized})
        # 4. この足の終値で分かったトリガの関門
        late: list[tuple] = []
        while i_trig < len(trigs) and trigs[i_trig].t_close_k <= now:
            trig = trigs[i_trig]
            i_trig += 1
            t = trig.t_close_k
            covered = cal.covered("S", t - _DAY_S, t + _DAY_S)
            state = state_from_ledger(
                ledger, t, spread_pips=spread_pips(t, cost, events),
                base_spread_pips=spread_pips(t, cost, None),
                s_event_block=event_s_block(t, s_events) if covered else None,
                data_ok=now - t <= P.ENTRY_MAX_DELAY_S)
            gate = evaluate(state, limits)
            if not gate.allow:
                signal(trig, "BLOCKED", gate.first_block, gate, state)
                codes = [b.code for b in gate.blocks if b.code != "EVENT_UNKNOWN"]
                alert = {**base_payload(trig), "t": t, "blocks": codes}
                notifier.emit(format_alert("SIGNAL_BLOCKED", alert))
                if set(codes) & set(_DAY_CODES):
                    today = clock.trading_day_start(t)
                    if today not in day_limit_sent:
                        day_limit_sent.add(today)
                        notifier.emit(format_alert("DAY_LIMIT", alert))
                continue
            # ENTRY の足がもう見えている (足が欠けていた) 時は、この足で約定させる
            (late if t < now else pending).append((trig, gate, state))
        if late:
            open_pending(late, base.slice(0, j + 1))

    for trig, gate, state in pending:  # 次の足が無い
        signal(trig, "SKIPPED", "NO_DATA", gate, state)

    signals = [r["payload"] for r in ledger.records("SIGNAL")]
    decisions = Counter(s["decision"] for s in signals)
    ledger.append("RUN_END", {
        "t": int(base.t_close[-1]), "n_signals": len(signals),
        "n_trades": len(ledger.closed_trades()), "balance": ledger.balance()})
    return ReplayResult(ledger, len(signals), decisions["TAKE"], decisions["BLOCKED"],
                        decisions["SKIPPED"], summarize(ledger, pip),
                        {t.id: t for t in trigs})


def summarize(ledger: Ledger, pip: float) -> dict:
    start = ledger.records("RUN_START")[0]["payload"]["account"]
    trades = ledger.closed_trades()
    r = [float(p["r"]) for p in trades]
    wins = [x for x in r if x > 0]
    losses = [-x for x in r if x < 0]
    signals = [x["payload"] for x in ledger.records("SIGNAL")]

    def count(decision: str) -> dict[str, int]:
        return dict(sorted(Counter(s["first_block"] for s in signals
                                   if s["decision"] == decision).items()))

    pnl = [float(p["pnl_account"]) for p in trades]
    return {
        "n_trades": len(trades),
        "n_open": len(ledger.open_positions()),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": len(wins) / len(trades) if trades else None,
        "breakeven": breakeven_win_rate(sum(wins) / len(wins) if wins else None,
                                        sum(losses) / len(losses) if losses else None),
        "exp_r": sum(r) / len(r) if r else None,
        "total_r": sum(r),
        "pnl_account": sum(pnl),
        "balance_start": float(start["balance"]),
        "balance_end": ledger.balance(),
        "max_dd_r": max_drawdown_r(r),
        "max_dd_account": max_drawdown_r(pnl),
        "longest_losing_streak": longest_losing_streak(r),
        "blocked": count("BLOCKED"),
        "skipped": count("SKIPPED"),
        "r_per_unit_account": float(start["balance"]) * float(start["risk_pct"]),
        "nights_held": sum(int(p["nights_held"]) for p in trades),
        "swap_modelled": False,
    }


def reconcile(ledger: Ledger, ctx: ResearchContext, profile: Profile,
              triggers: Mapping[str, Trigger]) -> dict:
    """台帳の決済を研究のシミュレータで作り直して比べる。"""
    start = ledger.records("RUN_START")[0]["payload"]
    spec = exit_by_id_c2(profile.profile_id, start["rule"]["exit_id"])
    cost_tag = start["cost_tag"]
    base = ctx.store.tfs[profile.base_tf].bars
    events = ctx.usable_events()

    def run(trig: Trigger) -> sim.SimResult:
        return sim.simulate(base, trig, spec, COST_TAGS[cost_tag], ctx.pip, events=events,
                            cost_tag=cost_tag)

    opens = {r["payload"]["position_id"]: r["payload"] for r in ledger.records("OPEN")}
    n_match, mismatches = 0, []
    trades = ledger.closed_trades()
    for close in trades:
        opened = opens[close["position_id"]]
        res = run(triggers[opened["trigger_id"]])
        got = {"entry": opened["fill"]["actual_price"], "exit": close["fill"]["actual_price"],
               "pips": close["pips"], "r": close["r"], "outcome": close["outcome"]}
        want = {"entry": res.entry, "exit": res.exit, "pips": res.pips, "r": res.r,
                "outcome": res.outcome}
        same = got["outcome"] == want["outcome"] and all(
            want[k] is not None and abs(got[k] - want[k]) <= 1e-9
            for k in ("entry", "exit", "pips", "r"))
        if same:
            n_match += 1
        else:
            mismatches.append({"trigger_id": opened["trigger_id"], "ledger": got,
                               "research": want})
    signals = {r["payload"]["trigger_id"]: r["payload"] for r in ledger.records("SIGNAL")}
    not_taken: Counter = Counter()
    for tid in triggers:
        s = signals.get(tid)
        if s is None:
            not_taken["NO_SIGNAL"] += 1
        elif s["decision"] != "TAKE":
            not_taken[s["first_block"]] += 1
    results = sim.mark_overlap([run(t) for t in triggers.values()], triggers)
    return {
        "n_closed": len(trades),
        "n_match": n_match,
        "mismatches": mismatches,
        "not_taken": dict(sorted(not_taken.items())),
        "research_total_r": float(sum(x.r for x in results
                                      if x.outcome in sim.CLOSED and not x.overlap)),
        "paper_total_r": float(sum(p["r"] for p in trades)),
    }
