"""M5 足で 1 件の結果を計算する (計画 3.7)。トリガ・出口・コスト・M5 足だけで決まる。

チャートの価格は bid とみなす。simulate は numpy で、simulate_reference は 1 本ずつの定義どおりで、
同じ結果を返す。
"""

from __future__ import annotations

import dataclasses
import weakref
from dataclasses import dataclass
from typing import Literal, Mapping, Sequence

import numpy as np

from fx_monitor.market import clock
from fx_monitor.market.bars import TF_SECONDS, BarArray
from fx_monitor.market.events import Event
from fx_monitor.research import params as P
from fx_monitor.research.costs import CostModel, spread_pips, spread_series
from fx_monitor.research.exits import ExitSpec
from fx_monitor.research.triggers import Trigger

Outcome = Literal["TARGET", "STOP", "TIMEOUT", "WEEKEND", "NO_ENTRY", "NO_DATA", "UNEVALUABLE"]
CLOSED: tuple[str, ...] = ("TARGET", "STOP", "TIMEOUT", "WEEKEND")
_EPS = 1e-9


@dataclass(frozen=True)
class SimResult:
    trigger_id: str
    exit_id: str
    cost_tag: str
    outcome: str
    reason: str
    entry_t: int | None
    entry: float | None
    stop: float | None
    target: float | None
    exit_t: int | None
    exit: float | None
    pips: float | None
    r: float | None
    risk_pips: float | None
    bars_held: int | None
    ambiguous: bool
    mfe_pips: float | None
    mae_pips: float | None
    overlap: bool = False


@dataclass(frozen=True)
class _Plan:
    """ENTRY が決まった後の値。"""

    e: int
    long: bool
    entry: float
    stop: float
    target: float
    risk: float
    t_limit: int
    cutoff: int
    slip_stop: float


def _empty(trig: Trigger, spec: ExitSpec, cost_tag: str, outcome: str, reason: str = "",
           entry_t: int | None = None) -> SimResult:
    return SimResult(trig.id, spec.exit_id, cost_tag, outcome, reason, entry_t, None, None, None,
                     None, None, None, None, None, None, False, None, None)


def _width(mode: str, val: float, atr_pips: float, pip: float) -> float:
    return val * pip if mode == "PIPS" else val * atr_pips * pip


def _prepare(m5: BarArray, trig: Trigger, spec: ExitSpec, cost: CostModel, pip: float,
             events: Sequence[Event] | None, cost_tag: str) -> _Plan | SimResult:
    """手順 1〜3。"""
    e = int(np.searchsorted(m5.t, trig.t_close_k, side="left"))
    if e >= len(m5):
        return _empty(trig, spec, cost_tag, "NO_DATA")
    t_e = int(m5.t[e])
    if t_e - trig.t_close_k > P.ENTRY_MAX_DELAY_S:
        return _empty(trig, spec, cost_tag, "NO_ENTRY", "ENTRY_GAP")
    if clock.is_week_edge(t_e):
        return _empty(trig, spec, cost_tag, "NO_ENTRY", "WEEK_EDGE")
    o = float(m5.o[e])
    long = trig.side == "LONG"

    if spec.stop_mode == "TRIGGER":
        if (long and trig.stop >= o) or (not long and trig.stop <= o):
            return _empty(trig, spec, cost_tag, "NO_ENTRY", "STOP_SIDE", t_e)
        stop_d = abs(o - trig.stop)
    else:
        stop_d = _width(spec.stop_mode, spec.stop_val, trig.atr_pips, pip)
    if spec.target_mode == "RR":
        tgt_d = spec.target_val * stop_d
    else:
        tgt_d = _width(spec.target_mode, spec.target_val, trig.atr_pips, pip)
    if not stop_d / pip >= P.MIN_EVAL_PIPS - _EPS:  # NaN も評価不能
        return _empty(trig, spec, cost_tag, "UNEVALUABLE", "STOP_LT_5", t_e)
    if not tgt_d / pip >= P.MIN_EVAL_PIPS - _EPS:
        return _empty(trig, spec, cost_tag, "UNEVALUABLE", "TARGET_LT_5", t_e)

    sp = spread_pips(t_e, cost, events) * pip
    se = cost.slip_entry_pips * cost.multiplier * pip
    ss = cost.slip_stop_pips * cost.multiplier * pip
    if long:
        entry = o + sp + se
        stop = trig.stop if spec.stop_mode == "TRIGGER" else entry - stop_d
        risk = entry - stop
        target = entry + (spec.target_val * risk if spec.target_mode == "RR" else tgt_d)
    else:
        entry = o - se
        stop = trig.stop if spec.stop_mode == "TRIGGER" else entry + stop_d
        risk = stop - entry
        target = entry - (spec.target_val * risk if spec.target_mode == "RR" else tgt_d)
    t_limit = trig.timeout_t
    if spec.time_bars is not None:
        t_limit = min(t_limit, trig.t_close_k + spec.time_bars * TF_SECONDS[trig.tf])
    return _Plan(e, long, float(entry), float(stop), float(target), float(risk), int(t_limit),
                 clock.friday_cutoff(t_e), ss)


def _finish(m5: BarArray, trig: Trigger, spec: ExitSpec, cost_tag: str, pip: float, plan: _Plan,
            hit, spread: np.ndarray) -> SimResult:
    """手順 5。hit = (outcome, reason, i, exit, 始値で決済したか, ambiguous) か None (NO_DATA)。

    spread は足 e から決済の足までのスプレッド (価格の単位)。
    """
    e = plan.e
    risk_pips = plan.risk / pip
    if hit is None:
        return SimResult(trig.id, spec.exit_id, cost_tag, "NO_DATA", "", int(m5.t[e]), plan.entry,
                         plan.stop, plan.target, None, None, None, None, risk_pips, None, False,
                         None, None)
    outcome, reason, i, exit_price, at_open, ambiguous = hit
    exit_price = float(exit_price)
    hi = m5.h[e:i + 1].copy()
    lo = m5.l[e:i + 1].copy()
    if at_open:  # 始値で決済した足は、始値より後の値動きを数えない
        hi[-1] = lo[-1] = m5.o[i]
    if plan.long:
        pips = (exit_price - plan.entry) / pip
        mfe = (float(hi.max()) - plan.entry) / pip
        mae = (plan.entry - float(lo.min())) / pip
    else:
        pips = (plan.entry - exit_price) / pip
        mfe = (plan.entry - float((lo + spread).min())) / pip
        mae = (float((hi + spread).max()) - plan.entry) / pip
    exit_t = int(m5.t[i]) if at_open else int(m5.t_close[i])
    return SimResult(trig.id, spec.exit_id, cost_tag, outcome, reason, int(m5.t[e]), plan.entry,
                     plan.stop, plan.target, exit_t, exit_price, pips, pips / risk_pips,
                     risk_pips, i - e + 1, bool(ambiguous), max(mfe, 0.0), max(mae, 0.0))


_SPREADS: dict[int, tuple[weakref.ref, dict]] = {}


def _spreads(m5: BarArray, cost: CostModel, events: Sequence[Event] | None) -> np.ndarray:
    """M5 の全足のスプレッド (pips)。同じ足の配列では 1 回だけ作る。"""
    key = id(m5)
    slot = _SPREADS.get(key)
    if slot is None or slot[0]() is not m5:
        slot = (weakref.ref(m5, lambda _r, key=key: _SPREADS.pop(key, None)), {})
        _SPREADS[key] = slot
    sub = (cost, tuple(events or ()))
    arr = slot[1].get(sub)
    if arr is None:
        arr = slot[1][sub] = spread_series(m5.t, cost, events)
    return arr


def simulate(m5: BarArray, trig: Trigger, spec: ExitSpec, cost: CostModel, pip: float, *,
             events: Sequence[Event] | None = None, cost_tag: str = "x1") -> SimResult:
    plan = _prepare(m5, trig, spec, cost, pip, events, cost_tag)
    if isinstance(plan, SimResult):
        return plan
    e, n = plan.e, len(m5)
    # 終値時刻が t_limit 以上の最初の足で必ず終わる
    end = min(max(int(np.searchsorted(m5.t_close, plan.t_limit, side="left")), e), n - 1)
    stop_at = end + 1
    t, tc = m5.t[e:stop_at], m5.t_close[e:stop_at]
    o, h, l, c = (x[e:stop_at] for x in (m5.o, m5.h, m5.l, m5.c))
    sp = _spreads(m5, cost, events)[e:stop_at] * pip

    friday = t >= plan.cutoff
    if plan.long:
        open_past = o <= plan.stop
        hit_stop = l <= plan.stop
        hit_tgt = h >= plan.target
    else:
        open_past = o + sp >= plan.stop
        hit_stop = h + sp >= plan.stop
        hit_tgt = l + sp <= plan.target
    friday[0] = open_past[0] = False
    timeout = tc >= plan.t_limit
    nxt = m5.t[e + 1:stop_at + 1]
    gap = np.ones(len(t), dtype=bool)  # 次の足がない所は True
    gap[:len(nxt)] = nxt - tc[:len(nxt)] > P.MAX_GAP_S

    any_hit = friday | open_past | hit_stop | hit_tgt | timeout | gap
    j = int(np.argmax(any_hit))
    i = e + j
    ss = plan.slip_stop
    ask = 0.0 if plan.long else float(sp[j])
    sign = -1.0 if plan.long else 1.0
    if friday[j]:
        hit = ("WEEKEND", "FRIDAY", i, float(o[j]) + ask, True, False)
    elif open_past[j]:
        hit = ("STOP", "", i, float(o[j]) + ask + sign * ss, True, False)
    elif hit_stop[j]:
        hit = ("STOP", "", i, plan.stop + sign * ss, False, bool(hit_tgt[j]))
    elif hit_tgt[j]:
        hit = ("TARGET", "", i, plan.target, False, False)
    elif timeout[j]:
        hit = ("TIMEOUT", "", i, float(c[j]) + ask, False, False)
    elif i + 1 >= n:
        hit = None
    else:
        hit = ("WEEKEND", "GAP", i, float(c[j]) + ask, False, False)
    return _finish(m5, trig, spec, cost_tag, pip, plan, hit, sp[:j + 1])


def simulate_reference(m5: BarArray, trig: Trigger, spec: ExitSpec, cost: CostModel, pip: float, *,
                       events: Sequence[Event] | None = None, cost_tag: str = "x1") -> SimResult:
    """計画の逐次の定義そのまま (simulate との突き合わせ用)。"""
    plan = _prepare(m5, trig, spec, cost, pip, events, cost_tag)
    if isinstance(plan, SimResult):
        return plan
    e, n, ss = plan.e, len(m5), plan.slip_stop
    spread: list[float] = []
    hit = None
    for i in range(e, n):
        t = int(m5.t[i])
        o, h, l, c = float(m5.o[i]), float(m5.h[i]), float(m5.l[i]), float(m5.c[i])
        sp = spread_pips(t, cost, events) * pip
        spread.append(sp)
        ask = 0.0 if plan.long else sp
        if i > e and t >= plan.cutoff:
            hit = ("WEEKEND", "FRIDAY", i, o + ask, True, False)
            break
        if i > e and plan.long and o <= plan.stop:
            hit = ("STOP", "", i, o - ss, True, False)
            break
        if i > e and not plan.long and o + sp >= plan.stop:
            hit = ("STOP", "", i, o + sp + ss, True, False)
            break
        if plan.long:
            hit_stop, hit_tgt = l <= plan.stop, h >= plan.target
        else:
            hit_stop, hit_tgt = h + sp >= plan.stop, l + sp <= plan.target
        if hit_stop:  # 同じ足なら損切りを先に
            hit = ("STOP", "", i, plan.stop - ss if plan.long else plan.stop + ss, False, hit_tgt)
            break
        if hit_tgt:
            hit = ("TARGET", "", i, plan.target, False, False)
            break
        if int(m5.t_close[i]) >= plan.t_limit:
            hit = ("TIMEOUT", "", i, c + ask, False, False)
            break
        if i + 1 >= n:
            break
        if int(m5.t[i + 1]) - int(m5.t_close[i]) > P.MAX_GAP_S:
            hit = ("WEEKEND", "GAP", i, c + ask, False, False)
            break
    return _finish(m5, trig, spec, cost_tag, pip, plan, hit, np.array(spread))


def mark_overlap(results: Sequence[SimResult],
                 trig_by_id: Mapping[str, Trigger]) -> list[SimResult]:
    """保有中に始まるものに overlap の印を付ける。行は消さず、並びも変えない。"""
    groups: dict[tuple, list[int]] = {}
    for n, res in enumerate(results):
        trig = trig_by_id[res.trigger_id]
        if trig.dup_of is None and res.outcome in CLOSED:
            key = (trig.source, trig.kind, trig.tf, res.exit_id, res.cost_tag)
            groups.setdefault(key, []).append(n)
    marked: set[int] = set()
    for members in groups.values():
        busy_until = None
        for n in sorted(members, key=lambda i: (results[i].entry_t, results[i].trigger_id)):
            res = results[n]
            if busy_until is not None and res.entry_t < busy_until:
                marked.add(n)
            else:
                busy_until = res.exit_t
    return [dataclasses.replace(res, overlap=n in marked) for n, res in enumerate(results)]
