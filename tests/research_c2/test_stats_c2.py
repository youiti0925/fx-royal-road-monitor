"""第 2 周の統計 (CYCLE2_PLAN 1.5)。"""

import numpy as np
import pytest

from fx_monitor.research.c2.stats_c2 import (
    cell2,
    diff2,
    family_mde,
    gate_both,
    mde,
    sort_lifts,
    stratified_lift,
)


def test_gate_both():
    assert gate_both(0.01, 0.02)
    assert not gate_both(0.01, -0.01)
    assert not gate_both(0.01, None)
    assert not gate_both(0.0, 0.1)


def test_mde_numbers():
    assert mde(0.1, 0.05) == pytest.approx(0.28016, abs=1e-4)


def test_family_mde_uses_q_over_m():
    out = family_mde([(-0.2, 0.2)] * 10 + [(None, None)])
    assert out["m"] == 10
    assert out["alpha"] == pytest.approx(0.01)
    assert out["mde_median"] == pytest.approx((2.5758 + 0.8416) * 0.10204, abs=1e-3)
    assert family_mde([(None, 0.1)]) is None


def test_cell2_small_is_insufficient():
    r = np.ones(29)
    c = cell2(r, r, np.arange(29), np.arange(29))
    assert c.n == 29 and c.flag == "INSUFFICIENT" and c.exp_r is None and c.wins is None


def test_cell2_two_blocks():
    r = np.r_[np.ones(60), -np.ones(40)]
    r = r[np.random.default_rng(0).permutation(100)]
    c = cell2(r, r * 10, np.arange(100) // 10, np.arange(100) // 2)
    assert c.exp_r == pytest.approx(0.2)
    assert c.lo_a is not None and c.lo_b is not None
    assert (c.n_blocks_a, c.n_blocks_b, c.flag) == (10, 50, "OK")
    assert c.breakeven == pytest.approx(0.5)


def test_diff2_small_group_gives_only_diff():
    values = np.r_[np.ones(29), np.zeros(40)]
    group = np.r_[np.ones(29), np.zeros(40)].astype(int)
    out = diff2(values, group, np.arange(69) % 5, np.arange(69) % 7)
    assert out["diff"] == 1.0 and out["p_a"] is None and (out["n1"], out["n0"]) == (29, 40)


def _strata(r_long, r_short, long_share=0.8, short_share=0.2):
    side = np.array(["LONG"] * 200 + ["SHORT"] * 200)
    flag = np.r_[np.arange(200) < int(200 * long_share),
                 np.arange(200) < int(200 * short_share)].astype(int)
    r = np.r_[r_long(flag[:200]), r_short(flag[200:])]
    blocks = np.arange(400) % 20
    return r, flag, side, blocks


def test_stratified_lift_removes_side_confound():
    r, flag, side, blocks = _strata(lambda f: np.full(200, 0.5), lambda f: np.full(200, -0.5))
    assert r[flag == 1].mean() - r[flag == 0].mean() == pytest.approx(0.6)
    out = stratified_lift(r, flag, side, blocks, blocks)
    assert out["lift"] == pytest.approx(0.0, abs=1e-12)
    assert out["single_side"] == 0


def test_stratified_lift_sign_agree():
    r, flag, side, blocks = _strata(lambda f: 0.2 * f, lambda f: -0.2 * f, 0.5, 0.5)
    out = stratified_lift(r, flag, side, blocks, blocks)
    assert out["lift_long"] == pytest.approx(0.2) and out["lift_short"] == pytest.approx(-0.2)
    assert out["sign_agree"] == 0


def test_sort_lifts_by_lower_bound():
    rows = [{"name": n, "lo_a": v} for n, v in zip("abcd", (0.1, None, -0.3, 0.2))]
    assert [x["lo_a"] for x in sort_lifts(rows)] == [0.2, 0.1, -0.3, None]
