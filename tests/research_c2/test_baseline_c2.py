"""公平なランダム基準 (CYCLE2_PLAN 1.6)。"""

import dataclasses
from functools import lru_cache

import numpy as np

from fx_monitor.market.bars import TF_SECONDS
from fx_monitor.research.c2.baseline_c2 import bar_outcomes, fair_baseline, fair_pool
from fx_monitor.research.c2.profiles import P_H1, P_M5, build_context_c2, build_store_c2
from fx_monitor.research.c2.stats_c2 import se_from_interval
from fx_monitor.research.triggers import Trigger
from tests.helpers.c2 import small_h1_ctx
from tests.helpers.synth import make_h1_from_m5, make_m5


@lru_cache(maxsize=None)
def _ctx(n: int):
    m5 = make_m5(n, 0, sigma_pips=4.0)
    return build_context_c2(P_M5, build_store_c2(P_M5, m5=m5, h1=make_h1_from_m5(m5)))


def _trig(ctx, k: int, side: str = "LONG", tag: str = "") -> Trigger:
    data = ctx.store.tfs["M5"]
    t_close = int(data.bars.t_close[k])
    return Trigger(
        id=f"T{tag}-{t_close}", kind="B1_TOUCH", tf="M5", k=k, t_close_k=t_close, side=side,
        source="REAL", object_id="", family="", level_type="", origin="",
        level_price=float("nan"), stop=float("nan"), atr_pips=float(data.atr[k]) / ctx.pip,
        timeout_t=t_close + 96 * TF_SECONDS["M5"], dup_of=None, attrs=())


def _setup(n: int = 12000):
    ctx = _ctx(n)
    tbl = bar_outcomes(ctx, P_M5, "M5", "X_P10_10")
    return ctx, tbl, np.ones(len(ctx.store.tfs["M5"].bars), dtype=bool)


def _rows(ctx, tbl, n=300):
    atr = ctx.store.tfs["M5"].atr
    good = np.flatnonzero(tbl.ok[:, 0] & np.isfinite(atr))
    ks = np.sort(np.random.default_rng(7).choice(good, size=n, replace=False))
    return [(_trig(ctx, int(k)), float(tbl.r[k, 0])) for k in ks]


def test_pool_excludes_only_own_radius():
    ctx, tbl, mask = _setup(3000)
    pool = set(fair_pool(ctx, P_M5, "M5", _trig(ctx, 1000), tbl, mask).tolist())
    assert 1288 in pool  # 翌日の同じ時刻 (別の同種トリガがあっても外さない)
    assert not pool & set(range(997, 1004))


def test_pool_same_hour_same_split_same_side():
    ctx, tbl, mask = _setup(3000)
    mask = mask.copy()
    mask[2000:] = False
    trig = _trig(ctx, 1000, "SHORT")
    pool = fair_pool(ctx, P_M5, "M5", trig, tbl, mask)
    t_close = ctx.store.tfs["M5"].bars.t_close
    assert len(pool) > 0
    assert set(((t_close[pool] // 3600) % 24).tolist()) == {(trig.t_close_k // 3600) % 24}
    assert mask[pool].all() and tbl.ok[pool, 1].all()


def test_unmeasurable_when_pool_small():
    ctx, tbl, mask = _setup()
    profile = dataclasses.replace(P_M5, baseline_max_days=0)
    out = fair_baseline(ctx, profile, "M5", "B1_TOUCH", _rows(ctx, tbl, 40), tbl, mask)
    assert out.status == "UNMEASURABLE" and out.diff is None and out.p_real_ge is None
    assert out.pool_median == 0.0 and out.n_unmatched == 40


def test_unmeasurable_when_any_unmatched():
    ctx, tbl, mask = _setup()
    rows = _rows(ctx, tbl, 40)
    lonely = rows[0][0]
    mask = mask.copy()
    # この行の候補だけを消す: 同じ UTC の時の足を落とし、他の行はその時を使わないものにする
    hour = (ctx.store.tfs["M5"].bars.t_close // 3600) % 24
    mine = (lonely.t_close_k // 3600) % 24
    rows = [rows[0]] + [x for x in rows[1:] if (x[0].t_close_k // 3600) % 24 != mine]
    mask[hour == mine] = False
    out = fair_baseline(ctx, P_M5, "M5", "B1_TOUCH", rows, tbl, mask)
    assert out.n_unmatched == 1 and out.status == "UNMEASURABLE" and out.diff is None


def test_seeds_2000_and_deterministic():
    ctx, tbl, mask = _setup()
    rows = _rows(ctx, tbl, 100)
    a = fair_baseline(ctx, P_M5, "M5", "B1_TOUCH", rows, tbl, mask)
    b = fair_baseline(ctx, P_M5, "M5", "B1_TOUCH", rows[::-1], tbl, mask)
    assert a.status == "OK" and a.n_seeds == 2000
    assert dataclasses.asdict(a) == dataclasses.asdict(b)


def test_random_rows_have_no_edge_vs_pool():
    ctx, tbl, mask = _setup()
    out = fair_baseline(ctx, P_M5, "M5", "B1_TOUCH", _rows(ctx, tbl, 300), tbl, mask)
    assert out.status == "OK"
    assert abs(out.diff) <= 3 * se_from_interval(out.lo_a, out.hi_a)


def test_bar_outcomes_h1_base():
    tbl = bar_outcomes(small_h1_ctx(), P_H1, "H1", "X_H20_20")
    assert tbl.ok.mean() > 0.9
