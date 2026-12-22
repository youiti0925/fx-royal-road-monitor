"""ランダム基準 (計画 3.9)。損切り幅がトリガに依らない出口だけに作る。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping, Sequence

import numpy as np

from fx_monitor.market import clock
from fx_monitor.market.bars import TF_SECONDS
from fx_monitor.research import params as P
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.costs import COST_TAGS
from fx_monitor.research.exits import exit_by_id
from fx_monitor.research.sim import CLOSED, simulate
from fx_monitor.research.triggers import Trigger

BASELINE_EXITS: tuple[str, ...] = ("X_P10_10", "X_P5_5")
_SIDES: tuple[str, ...] = ("LONG", "SHORT")


@dataclass(frozen=True)
class BarOutcomeTable:
    tf: str
    exit_id: str
    cost_tag: str
    r: np.ndarray  # 形 (n, 2)。[k, 0] = LONG、[k, 1] = SHORT。CLOSED でなければ NaN
    pips: np.ndarray
    ok: np.ndarray


@dataclass(frozen=True)
class BaselineStats:
    kind: str
    tf: str
    exit_id: str
    n_real: int
    n_matched: int
    n_unmatched: int
    n_seeds: int
    real_win_rate: float | None
    real_exp_r: float | None
    win_rate_mean: float | None
    win_rate_lo: float | None
    win_rate_hi: float | None
    exp_r_mean: float | None
    exp_r_lo: float | None
    exp_r_hi: float | None
    exp_pips_mean: float | None
    diff_exp_r: float | None
    diff_exp_r_lo: float | None
    diff_exp_r_hi: float | None
    p_real_ge: float | None


def random_trigger(ctx: ResearchContext, tf: str, k: int, side: str) -> Trigger:
    """足 k で出たことにするトリガ (stop は使われない)。"""
    data = ctx.store.tfs[tf]
    t_close = int(data.bars.t_close[k])
    return Trigger(
        id=f"RANDOM-{tf}-{t_close}-{side[0]}", kind="RANDOM", tf=tf, k=k, t_close_k=t_close,
        side=side, source="RANDOM", object_id="", family="", level_type="", origin="",
        level_price=float("nan"), stop=float("nan"), atr_pips=float(data.atr[k]) / ctx.pip,
        timeout_t=t_close + P.TIMEOUT_BARS[tf] * TF_SECONDS[tf], dup_of=None, attrs=())


def bar_outcome_table(ctx: ResearchContext, tf: str, exit_id: str,
                      cost_tag: str = "x1") -> BarOutcomeTable:
    spec = exit_by_id(exit_id)
    if spec.stop_mode == "TRIGGER":
        raise ValueError("トリガの損切りを使う出口には基準を作れません")
    m5 = ctx.store.tfs["M5"].bars
    n = len(ctx.store.tfs[tf].bars)
    r = np.full((n, 2), np.nan)
    pips = np.full((n, 2), np.nan)
    ok = np.zeros((n, 2), dtype=bool)
    events = ctx.usable_events()
    for k in range(n):
        for j, side in enumerate(_SIDES):
            res = simulate(m5, random_trigger(ctx, tf, k, side), spec, COST_TAGS[cost_tag],
                           ctx.pip, events=events, cost_tag=cost_tag)
            if res.outcome in CLOSED:
                r[k, j], pips[k, j], ok[k, j] = res.r, res.pips, True
    return BarOutcomeTable(tf, exit_id, cost_tag, r, pips, ok)


def _clock_keys(ctx: ResearchContext, tf: str) -> tuple[np.ndarray, np.ndarray]:
    """足ごとの (セッション, ロンドンの時)。"""
    key = ("baseline_clock", tf)
    if key not in ctx.cache:
        t = ctx.store.tfs[tf].bars.t_close.tolist()
        ctx.cache[key] = (np.array([clock.session_label(x) for x in t]),
                          np.array([clock.local_dt(x, clock.LONDON).hour for x in t]))
    return ctx.cache[key]


def matched_candidates(ctx: ResearchContext, tf: str, real: Sequence[Trigger],
                       tbl: BarOutcomeTable,
                       split_of: Callable[[int], str]) -> dict[str, np.ndarray]:
    """本物の代表トリガの id -> 候補の足 (昇順)。seed に依らない。"""
    data = ctx.store.tfs[tf]
    t_close = data.bars.t_close
    session, hour = _clock_keys(ctx, tf)
    split = np.array([split_of(x) for x in t_close.tolist()])
    atr_ok = ~np.isnan(data.atr)
    n = len(t_close)
    mine = [t for t in real if t.source == "REAL" and t.tf == tf]
    far: dict[str, np.ndarray] = {}
    for t in mine:
        mask = far.setdefault(t.kind, np.ones(n, dtype=bool))
        radius = P.BASELINE_EXCLUDE_RADIUS
        mask[max(t.k - radius, 0):t.k + radius + 1] = False

    out: dict[str, np.ndarray] = {}
    for t in mine:
        if t.dup_of is not None:
            continue
        mask = (
            (session == clock.session_label(t.t_close_k))
            & (hour == clock.local_dt(t.t_close_k, clock.LONDON).hour)
            & (np.abs(t_close - t.t_close_k) <= P.BASELINE_MAX_DAYS * 86400)
            & (split == split_of(t.t_close_k))
            & far[t.kind]
            & atr_ok
            & tbl.ok[:, _SIDES.index(t.side)]
        )
        out[t.id] = np.flatnonzero(mask)
    return out


def baseline_stats(ctx: ResearchContext, tf: str, kind: str, real: Sequence[Trigger],
                   real_r: Mapping[str, float], tbl: BarOutcomeTable,
                   split_of: Callable[[int], str], *, n_seeds: int = P.BASELINE_SEEDS,
                   seed0: int = P.BASELINE_SEED0) -> BaselineStats:
    mine = [t for t in real if t.source == "REAL" and t.tf == tf and t.kind == kind]
    targets = sorted((t for t in mine if t.dup_of is None and real_r.get(t.id) is not None),
                     key=lambda t: t.id)
    cands = matched_candidates(ctx, tf, mine, tbl, split_of)
    matched = [t for t in targets if len(cands[t.id])]
    head = (kind, tf, tbl.exit_id, len(targets), len(matched), len(targets) - len(matched),
            n_seeds)
    if not matched or n_seeds < 1:
        return BaselineStats(*head, *([None] * 13))

    pools = [cands[t.id] for t in matched]
    cols = np.array([_SIDES.index(t.side) for t in matched])
    mine_r = np.array([real_r[t.id] for t in matched], dtype=np.float64)
    real_win = float(np.mean(mine_r > 0))
    real_exp = float(np.mean(mine_r))

    win = np.empty(n_seeds)
    exp_r = np.empty(n_seeds)
    exp_pips = np.empty(n_seeds)
    for s in range(n_seeds):
        rng = np.random.default_rng(seed0 + s)
        ks = np.array([pool[rng.integers(0, len(pool))] for pool in pools])
        r = tbl.r[ks, cols]
        win[s] = np.mean(r > 0)
        exp_r[s] = np.mean(r)
        exp_pips[s] = np.mean(tbl.pips[ks, cols])

    win_lo, win_hi = (float(x) for x in np.percentile(win, [2.5, 97.5]))
    lo, hi = (float(x) for x in np.percentile(exp_r, [2.5, 97.5]))
    mean = float(np.mean(exp_r))
    p = (1 + int(np.sum(exp_r >= real_exp))) / (n_seeds + 1)
    return BaselineStats(*head, real_win, real_exp, float(np.mean(win)), win_lo, win_hi, mean, lo,
                         hi, float(np.mean(exp_pips)), real_exp - mean, real_exp - hi,
                         real_exp - lo, p)


def all_bars_stats(tbl: BarOutcomeTable, k_mask: np.ndarray) -> dict[str, float | int | None]:
    """全部の足で (両方向に) 入った時の値 (参考)。"""
    use = tbl.ok & np.asarray(k_mask, dtype=bool)[:, None]
    r = tbl.r[use]
    if not len(r):
        return {"n": 0, "win_rate": None, "exp_r": None, "exp_pips": None}
    return {"n": int(len(r)), "win_rate": float(np.mean(r > 0)), "exp_r": float(np.mean(r)),
            "exp_pips": float(np.mean(tbl.pips[use]))}
