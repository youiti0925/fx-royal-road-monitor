from __future__ import annotations

from dataclasses import replace

from fx_monitor.research.level_factors import level_factors
from fx_monitor.structure.level_sets import FAMILIES, Level

C, A = 1.1000, 0.0010


def _lv(price, family, level_type="x", source="REAL"):
    return Level(price, level_type, family, source, 0, 0, "k")


PDHL = [_lv(1.09976, "PDHL", "prev_day_low"), _lv(1.10020, "PDHL", "prev_day_high")]


def test_near_behind_and_ahead_independent():
    row = level_factors(PDHL, C, A, "LONG")
    assert row["lv_PDHL_near_behind"] == 1
    assert row["lv_PDHL_near_ahead"] == 1
    assert abs(row["lv_PDHL_dist_behind_atr"] - 0.24) < 1e-9
    assert abs(row["lv_PDHL_dist_ahead_atr"] - 0.20) < 1e-9
    assert abs(row["lv_PDHL_dist_atr"] - 0.20) < 1e-9
    short = level_factors(PDHL, C, A, "SHORT")
    assert abs(short["lv_PDHL_dist_behind_atr"] - 0.20) < 1e-9
    assert abs(short["lv_PDHL_dist_ahead_atr"] - 0.24) < 1e-9


def test_any_behind_counts_origins():
    levels = PDHL + [_lv(1.09980, "PP_TRAD")]
    row = level_factors(levels, C, A, "LONG")
    assert row["lv_any_behind_count"] == 1
    assert row["f_lv_confl"] == 0
    row = level_factors(levels + [_lv(1.1000, "ROUND", "round_00")], C, A, "LONG")
    assert row["lv_any_behind_count"] == 2
    assert row["f_lv_confl"] == 1


def test_missing_family_is_none():
    row = level_factors(PDHL, C, A, "LONG")
    for key, value in row.items():
        if key.startswith("lv_ROUND_"):
            assert value is None, key
    empty = level_factors([], C, A, "LONG")
    assert empty["lv_any_behind_count"] is None
    assert empty["f_lv_confl"] is None
    assert all(v is None for v in level_factors(PDHL, C, float("nan"), "LONG").values())


def test_every_lv_column_has_lvp_twin():
    cols = set(level_factors(PDHL, C, A, "LONG"))
    for fam in FAMILIES:
        assert f"lv_{fam}_near_behind" in cols
    for col in cols:
        if col.startswith("lv_"):
            assert "lvp_" + col[3:] in cols
        if col.startswith("f_lv_"):
            assert "f_lvp_" + col[5:] in cols


def test_real_and_placebo_same_path():
    levels = PDHL + [_lv(1.09980, "PP_TRAD"), _lv(1.1000, "ROUND", "round_00")]
    real = level_factors(levels, C, A, "LONG")
    fake = level_factors([replace(lv, source="PLACEBO") for lv in levels], C, A, "LONG")
    for key, value in real.items():
        if key.startswith("lv_"):
            assert fake["lvp_" + key[3:]] == value, key
    assert fake["f_lvp_confl"] == real["f_lv_confl"]
