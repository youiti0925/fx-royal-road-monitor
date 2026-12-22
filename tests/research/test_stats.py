import math

import numpy as np

from fx_monitor.research import stats as S


def test_wilson():
    lo, hi = S.wilson_ci(60, 100)
    assert abs(lo - 0.502) < 0.001 and abs(hi - 0.691) < 0.001
    assert all(math.isnan(x) for x in S.wilson_ci(0, 0))


def test_breakeven():
    assert S.breakeven_win_rate(1.0, 1.0) == 0.5
    assert abs(S.breakeven_win_rate(2.0, 1.0) - 1 / 3) < 1e-12
    assert abs(S.breakeven_win_rate(0.5, 1.0) - 2 / 3) < 1e-12
    assert abs(S.breakeven_win_rate(0.9, 1.05) - 0.5385) < 1e-4


def test_drawdown_streak_pf():
    assert S.max_drawdown_r([1, -1, -1, 1, -1]) == 2.0
    assert S.longest_losing_streak([1, -1, -1, 0, 1]) == 3
    assert S.longest_losing_streak([-1, 1, -1, -1]) == 2
    assert S.profit_factor([2, -1, 1, -1]) == 1.5
    assert S.profit_factor([1, 2]) is None


def test_bh_fdr():
    assert S.bh_fdr([0.001, 0.04, 0.5], 0.10) == [True, True, False]
    assert S.bh_fdr([0.04, None, 0.9], 0.10) == [True, None, False]
    assert S.bh_fdr([0.06, 0.07], 0.10) == [True, True]
    assert S.bh_fdr([0.2, 0.3], 0.10) == [False, False]


def test_bootstrap_constant():
    blocks = np.repeat(np.arange(8), 10)
    lo, hi, b = S.block_bootstrap_mean_ci(np.full(80, 0.3), blocks)
    assert abs(lo - 0.3) < 1e-12 and abs(hi - 0.3) < 1e-12 and b == 8
    lo, hi, b = S.block_bootstrap_mean_ci(np.full(10, 0.3), np.zeros(10))
    assert math.isnan(lo) and math.isnan(hi) and b == 1


def test_bootstrap_ci_contains_mean_and_deterministic():
    values = np.random.default_rng(0).normal(0.1, 1.0, 800)
    blocks = np.repeat(np.arange(8), 100)
    first = S.block_bootstrap_mean_ci(values, blocks)
    assert first[0] < values.mean() < first[1]
    assert first == S.block_bootstrap_mean_ci(values, blocks)


def test_bootstrap_diff_known():
    values = np.tile([1.0, -1.0], 100)
    group = np.tile([1, 0], 100)
    blocks = np.repeat(np.arange(10), 20)
    diff, lo, hi, p, b = S.block_bootstrap_diff(values, group, blocks)
    assert (diff, lo, hi, b) == (2.0, 2.0, 2.0, 10)
    assert p == 2 / (5000 + 1)
    values = np.random.default_rng(0).normal(0.0, 1.0, 4000)
    group = np.tile([1, 0], 2000)
    blocks = np.repeat(np.arange(20), 200)
    assert S.block_bootstrap_diff(values, group, blocks)[3] > 0.05


def test_bootstrap_slope_known():
    x = np.tile(np.arange(6.0), 40)
    blocks = np.repeat(np.arange(8), 30)
    slope, lo, hi, _p, _b = S.block_bootstrap_slope(x, 0.1 * x, blocks)
    for v in (slope, lo, hi):
        assert abs(v - 0.1) < 1e-9


def _cell(n):
    r = np.array([1, -1, 1, 1, -1] * 30, dtype=float)[:n]
    t = np.arange(n)
    return S.cell_stats(r, r * 10, t, t % 8, t % 40, weeks_in_split=8.0)


def test_cell_stats_flags_and_values():
    c = _cell(150)
    assert c.n == 150 and c.flag == "OK"
    assert c.win_rate == 0.6 and c.breakeven == 0.5
    assert abs(c.exp_r - 0.2) < 1e-12
    assert _cell(50).flag == "REF"
    small = _cell(29)
    assert small.flag == "INSUFFICIENT"
    assert small.win_rate is None and small.exp_r is None and small.breakeven is None
