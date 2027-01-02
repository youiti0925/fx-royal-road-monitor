"""第 2 周の因子 (CYCLE2_PLAN 2.8)。"""

from functools import lru_cache
from pathlib import Path

from fx_monitor.market.event_coverage import load_covered_calendar
from fx_monitor.research.c2.factors_c2 import compute_factors_c2
from fx_monitor.research.c2.profiles import P_H1, P_M5, build_context_c2, build_store_c2
from fx_monitor.research.c2.registry_c2 import c2_columns
from fx_monitor.research.factors import compute_factors
from tests.helpers.c2 import small_h1_ctx, small_m5_ctx_c2
from tests.helpers.realdata import real_h1

ROOT = Path(__file__).resolve().parents[2]
_BARS = (700, 1500, 2399, 2500)


@lru_cache(maxsize=None)
def _row(k, side="LONG"):
    return compute_factors_c2(small_h1_ctx(), P_H1, "H1", k, side)


def test_columns_superset_of_c1():
    base = compute_factors(small_h1_ctx(), "H1", 2500, "LONG")
    row = _row(2500)
    assert set(base) <= set(row)
    assert sorted(set(row) - set(base)) == sorted(c2_columns(("BAR",)))
    assert all(row[col] == base[col] for col in base)


def test_event_columns_none_without_calendar():
    row = _row(2500)
    assert row["f_ev2_s_clear"] is None and row["x_ev2_cov_s"] == 0


def test_event_columns_real_inside_coverage():
    store = build_store_c2(P_H1, m5=None, h1=real_h1().slice(0, 3000))
    ctx = build_context_c2(P_H1, store,
                           calendar=load_covered_calendar(ROOT / "owner_inputs"))
    row = compute_factors_c2(ctx, P_H1, "H1", 2500, "LONG")
    assert row["x_ev2_cov_s"] == 1 and row["f_ev2_s_clear"] in (0, 1)


def test_htf2_profile_columns():
    for k in _BARS:
        row = _row(k)
        assert row["c_htf2_known"] <= 3
        full = row["c_htf2_known"] == 3
        assert (row["f_htf2_all"] is not None) == full
        assert (row["f_htf2_none"] is not None) == full
    m5 = compute_factors_c2(small_m5_ctx_c2(), P_M5, "M5", 3000, "LONG")
    assert m5["f_ma_side_w1"] is None and m5["f_ma_slope_w1"] is None


def test_line_distance_mirror():
    seen = 0
    for k in _BARS:
        a, b = _row(k, "LONG"), _row(k, "SHORT")
        assert a["ln_dist_behind_atr"] == b["ln_dist_ahead_atr"]
        assert a["ln_dist_ahead_atr"] == b["ln_dist_behind_atr"]
        seen += a["ln_dist_behind_atr"] is not None
    assert seen


def test_groups_c2():
    for k in _BARS:
        row = _row(k)
        assert row["c2_groups_tech"] - row["c_groups_tech"] in (0, 1)
        assert row["c2_groups_placebo"] - row["c_groups_placebo"] in (0, 1)


def test_truncation_invariance_factors():
    store = build_store_c2(P_H1, m5=None, h1=real_h1().slice(0, 2400))
    ctx = build_context_c2(P_H1, store)
    for side in ("LONG", "SHORT"):
        short = compute_factors_c2(ctx, P_H1, "H1", 2399, side)
        long_ = _row(2399, side)
        assert [c for c in long_ if short[c] != long_[c]] == []
        assert list(short) == list(long_)
