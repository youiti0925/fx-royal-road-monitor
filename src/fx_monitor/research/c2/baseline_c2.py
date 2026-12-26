"""公平なランダム基準 (CYCLE2_PLAN 1.6)。外すのは突き合わせる相手のトリガの近くだけ。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np

from fx_monitor.market.bars import TF_SECONDS
from fx_monitor.research import params as P
from fx_monitor.research import stats
from fx_monitor.research.c2.exits_c2 import exit_by_id_c2
from fx_monitor.research.c2.profiles import Profile, block_id
from fx_monitor.research.c2.stats_c2 import (
    BASELINE_SEEDS,
    BOOT_SEED,
    MIN_CELL,
    POOL_MIN_MEDIAN,
)
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.costs import COST_TAGS
from fx_monitor.research.sim import CLOSED, simulate
from fx_monitor.research.triggers import Trigger

_SIDES: tuple[str, ...] = ("LONG", "SHORT")


@dataclass(frozen=True)
class BarOutcomes:
    tf: str
    exit_id: str
    r: np.ndarray  # 形 (n, 2)。[k, 0] = LONG、[k, 1] = SHORT。CLOSED でなければ NaN
    ok: np.ndarray


@dataclass(frozen=True)
class FairBaseline:
    tf: str
    kind: str
    exit_id: str
    n_real: int
    pool_min: int
    pool_median: float
    pool_max: int
    n_unmatched: int
    status: str  # "OK" | "UNMEASURABLE"
    real_exp_r: float | None
    base_exp_r: float | None
    diff: float | None
    lo_a: float | None
    hi_a: float | None
    lo_b: float | None
    hi_b: float | None
    p_real_ge: float | None
    n_seeds: int


def _random_trigger(ctx: ResearchContext, profile: Profile, tf: str, k: int,
                    side: str) -> Trigger:
    data = ctx.store.tfs[tf]
    t_close = int(data.bars.t_close[k])
    return Trigger(
        id=f"RANDOM-{tf}-{t_close}-{side[0]}", kind="RANDOM", tf=tf, k=k, t_close_k=t_close,
        side=side, source="RANDOM", object_id="", family="", level_type="", origin="",
        level_price=float("nan"), stop=float("nan"), atr_pips=float(data.atr[k]) / ctx.pip,
        timeout_t=t_close + profile.timeout_bars[tf] * TF_SECONDS[tf], dup_of=None, attrs=())


def bar_outcomes(ctx: ResearchContext, profile: Profile, tf: str, exit_id: str) -> BarOutcomes:
    spec = exit_by_id_c2(profile.profile_id, exit_id)
    if spec.stop_mode == "TRIGGER":
        raise ValueError("トリガの損切りを使う出口には基準を作れません")
    key = ("c2", "bar_outcomes", tf, exit_id)
    if key in ctx.cache:
        return ctx.cache[key]
    base = ctx.store.tfs[profile.base_tf].bars
    n = len(ctx.store.tfs[tf].bars)
    r = np.full((n, 2), np.nan)
    ok = np.zeros((n, 2), dtype=bool)
    events = ctx.usable_events()
    for k in range(n):
        for j, side in enumerate(_SIDES):
            res = simulate(base, _random_trigger(ctx, profile, tf, k, side), spec,
                           COST_TAGS["x1"], ctx.pip, events=events, cost_tag="x1")
            if res.outcome in CLOSED:
                r[k, j], ok[k, j] = res.r, True
    ctx.cache[key] = out = BarOutcomes(tf, exit_id, r, ok)
    return out


def fair_pool(ctx: ResearchContext, profile: Profile, tf: str, trig: Trigger, tbl: BarOutcomes,
              split_mask: np.ndarray) -> np.ndarray:
    data = ctx.store.tfs[tf]
    t_close = data.bars.t_close
    mask = (
        np.asarray(split_mask, dtype=bool)
        & ((t_close // 3600) % 24 == (trig.t_close_k // 3600) % 24)
        & (np.abs(t_close - trig.t_close_k) <= profile.baseline_max_days * 86400)
        & (np.abs(np.arange(len(t_close)) - trig.k) > P.BASELINE_EXCLUDE_RADIUS)
        & tbl.ok[:, _SIDES.index(trig.side)]
        & np.isfinite(data.atr)
    )
    return np.flatnonzero(mask)


def fair_baseline(ctx: ResearchContext, profile: Profile, tf: str, kind: str,
                  rows: Sequence[tuple[Trigger, float]], tbl: BarOutcomes,
                  split_mask: np.ndarray, *, n_seeds: int = BASELINE_SEEDS,
                  seed0: int = 20261223) -> FairBaseline:
    rows = sorted(rows, key=lambda x: x[0].id)
    n = len(rows)
    pools = [fair_pool(ctx, profile, tf, t, tbl, split_mask) for t, _ in rows]
    sizes = np.array([len(p) for p in pools], dtype=np.int64)
    n_unmatched = int(np.sum(sizes == 0))
    median = float(np.median(sizes)) if n else 0.0
    r = np.array([x for _, x in rows], dtype=np.float64)
    head = (tf, kind, tbl.exit_id, n, int(sizes.min()) if n else 0, median,
            int(sizes.max()) if n else 0, n_unmatched)
    real = float(r.mean()) if n else None
    if median < POOL_MIN_MEDIAN or n_unmatched > 0 or n < MIN_CELL:
        return FairBaseline(*head, "UNMEASURABLE", real, *([None] * 7), n_seeds)

    cols = np.array([_SIDES.index(t.side) for t, _ in rows])
    means = np.array([tbl.r[p, j].mean() for p, j in zip(pools, cols)])
    d = r - means
    t_close = [t.t_close_k for t, _ in rows]
    bounds = []
    for scheme, seed in ((profile.block_a, BOOT_SEED), (profile.block_b, BOOT_SEED + 1)):
        blocks = np.array([block_id(scheme, t) for t in t_close])
        lo, hi, b = stats.block_bootstrap_mean_ci(d, blocks, seed=seed)
        bounds += [None, None] if b < 2 else [lo, hi]

    flat = np.concatenate(pools)
    start = np.concatenate([[0], np.cumsum(sizes)[:-1]])
    ge = 0
    for s in range(n_seeds):
        # 行の順に 1 つずつ引くのと同じ乱数列
        ks = flat[start + np.random.default_rng(seed0 + s).integers(0, sizes)]
        ge += int(np.mean(tbl.r[ks, cols]) >= real)
    p = (1 + ge) / (1 + n_seeds)
    return FairBaseline(*head, "OK", real, float(means.mean()), float(d.mean()), *bounds, p,
                        n_seeds)
