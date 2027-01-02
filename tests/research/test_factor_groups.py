from __future__ import annotations

from collections import Counter
from pathlib import Path

from fx_monitor.research.factor_groups import (
    COUNTED_GROUPS,
    GROUP_VOTERS,
    TECH_GROUPS,
    count_groups,
    group_votes,
)
from fx_monitor.research.factor_registry import REGISTRY, factor_columns, registry_json
from fx_monitor.research.factors import compute_factors
from tests.helpers.realdata import small_ctx

ROOT = Path(__file__).resolve().parents[2]

EXPECTED_VOTERS = {
    "TREND": ("f_ma_side_x", "f_ma_slope_x", "f_ma_po_x", "f_ma_side_h1", "f_ma_side_h4",
              "f_ma_side_d1", "f_ma_slope_h4"),
    "MEAN_REVERSION": ("f_bb_rev", "f_rsi_extreme", "f_ma_dev"),
    "MOMENTUM": ("f_rsi_side", "f_macd_zero", "f_macd_hist3", "f_bar_body"),
    "STRUCTURE": ("f_wave_dow_x_m", "f_wave_dow_h1_m", "f_wave_break_x_m", "f_wave_leg_x_m",
                  "f_otl_cross", "f_otl_slope"),
    "PATTERN": ("f_bar_pin", "f_bar_engulf"),
    "LEVEL": ("f_lv_confl",),
    "TIME": ("f_time_liquid",),
    "VOLATILITY": ("f_vol_mid", "f_atr_ge_5x_spread", "f_shock_clear"),
    "FUNDAMENTAL": ("f_ev_clear60", "f_ev_s_clear", "f_ev_post_clear"),
}


def _row(**values):
    row = {col: None for cols in EXPECTED_VOTERS.values() for col in cols}
    row.update(values)
    return row


def test_group_vote_rule():
    a, b, c, d = EXPECTED_VOTERS["MOMENTUM"]
    cases = [
        ({}, None),
        ({a: 1, b: 0}, 1),
        ({a: 1, b: 0, c: 0}, 0),
        ({a: 0}, 0),
        ({a: 1, b: None}, 1),
        ({a: None, b: 0, c: 1, d: 1}, 1),
    ]
    for values, expected in cases:
        assert group_votes(_row(**values))["MOMENTUM"] == expected, values


def test_c_groups_counts_groups_not_factors():
    zero = _row(**{col: 0 for cols in EXPECTED_VOTERS.values() for col in cols})
    base = count_groups(group_votes(zero))[0]
    zero.update({col: 1 for col in EXPECTED_VOTERS["TREND"]})
    assert count_groups(group_votes(zero))[0] == base + 1


def test_c_groups_tech_ignores_fundamental():
    row = _row(**{col: 1 for col in EXPECTED_VOTERS["TREND"]})
    before = count_groups(group_votes(row), TECH_GROUPS)
    row.update({col: 1 for col in EXPECTED_VOTERS["FUNDAMENTAL"]})
    assert count_groups(group_votes(row), TECH_GROUPS) == before
    assert count_groups(group_votes(row), COUNTED_GROUPS)[0] == before[0] + 1


def test_registry_complete_and_unique():
    row = compute_factors(small_ctx(), "M5", 3000, "LONG")
    assert list(row) == factor_columns()
    every = Counter(col for fd in REGISTRY for col in fd.columns)
    assert set(every.values()) == {1}
    for fd in REGISTRY:
        if fd.voter:
            assert any(col.startswith("f_") for col in fd.columns), fd.name
    assert GROUP_VOTERS == EXPECTED_VOTERS


def test_factor_prereg_file_matches():
    path = ROOT / "research_state/c1/prereg/factors_c1.json"
    assert path.read_text(encoding="utf-8") == registry_json()
    assert "t_stop_ge_5x_cost" in factor_columns(("TRIGGER",))
