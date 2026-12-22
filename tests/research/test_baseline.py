import dataclasses
from functools import lru_cache

import numpy as np

from fx_monitor.market import clock
from fx_monitor.research.baseline import (BarOutcomeTable, all_bars_stats, bar_outcome_table,
                                          baseline_stats, matched_candidates, random_trigger)
from fx_monitor.research.costs import COST_AUTO
from fx_monitor.research.exits import exit_by_id
from fx_monitor.research.sim import CLOSED, simulate
from fx_monitor.research.triggers import find_triggers
from tests.helpers.realdata import small_ctx


def _split(t: int) -> str:
    return "A" if t < int(small_ctx().store.tfs["M5"].bars.t_close[2500]) else "B"


@lru_cache(maxsize=None)
def _table():
    return bar_outcome_table(small_ctx(), "M5", "X_P10_10")


@lru_cache(maxsize=None)
def _real():
    return tuple(t for t in find_triggers(small_ctx(), "M5")
                 if t.source == "REAL" and t.kind == "B1_TOUCH")


def _real_r():
    m5 = small_ctx().store.tfs["M5"].bars
    spec = exit_by_id("X_P10_10")
    out = {}
    for t in _real():
        res = simulate(m5, t, spec, COST_AUTO, 1e-4)
        if res.outcome in CLOSED:
            out[t.id] = res.r
    return out


def test_bar_outcome_table_matches_simulate():
    ctx = small_ctx()
    tbl = _table()
    m5 = ctx.store.tfs["M5"].bars
    spec = exit_by_id("X_P10_10")
    rng = np.random.default_rng(0)
    for k, j in zip(rng.integers(0, len(m5), 200).tolist(), rng.integers(0, 2, 200).tolist()):
        trig = random_trigger(ctx, "M5", k, ("LONG", "SHORT")[j])
        res = simulate(m5, trig, spec, COST_AUTO, 1e-4)
        assert bool(tbl.ok[k, j]) == (res.outcome in CLOSED)
        if tbl.ok[k, j]:
            assert tbl.r[k, j] == res.r and tbl.pips[k, j] == res.pips
        else:
            assert np.isnan(tbl.r[k, j]) and np.isnan(tbl.pips[k, j])


def test_candidates_respect_rules():
    ctx = small_ctx()
    tbl = _table()
    t_close = ctx.store.tfs["M5"].bars.t_close
    cands = matched_candidates(ctx, "M5", _real(), tbl, _split)
    reps = [t for t in _real() if t.dup_of is None]
    assert set(cands) == {t.id for t in reps}
    bars = sorted({t.k for t in _real()})
    total = 0
    for t in reps:
        for k in cands[t.id].tolist():
            x = int(t_close[k])
            assert clock.session_label(x) == clock.session_label(t.t_close_k)
            assert (clock.local_dt(x, clock.LONDON).hour
                    == clock.local_dt(t.t_close_k, clock.LONDON).hour)
            assert abs(x - t.t_close_k) <= 28 * 86400
            assert _split(x) == _split(t.t_close_k)
            assert min(abs(k - b) for b in bars) > 3
            assert tbl.ok[k, 0 if t.side == "LONG" else 1]
            total += 1
    assert total > 0


def test_baseline_deterministic():
    ctx = small_ctx()
    args = (ctx, "M5", "B1_TOUCH", _real(), _real_r(), _table(), _split)
    a = baseline_stats(*args, n_seeds=20)
    b = baseline_stats(*args, n_seeds=20)
    assert a == b
    assert a.n_matched > 0 and a.n_matched + a.n_unmatched == a.n_real
    assert a.exp_r_lo <= a.exp_r_mean <= a.exp_r_hi


def _const_table(value: float) -> BarOutcomeTable:
    n = len(small_ctx().store.tfs["M5"].bars)
    r = np.full((n, 2), value)
    return BarOutcomeTable("M5", "X_P10_10", "x1", r, r * 10, np.ones((n, 2), dtype=bool))


def test_p_value_formula():
    ctx = small_ctx()
    for base, real, p in ((-1.0, 1.0, 1 / 201), (1.0, -1.0, 1.0)):
        real_r = {t.id: real for t in _real() if t.dup_of is None}
        out = baseline_stats(ctx, "M5", "B1_TOUCH", _real(), real_r, _const_table(base), _split)
        assert out.n_seeds == 200 and out.n_matched > 0
        assert out.p_real_ge == p
        assert out.diff_exp_r == real - base


def test_unmatched_counted():
    ctx = small_ctx()
    reps = [t for t in _real() if t.dup_of is None and t.k > 200][:20]
    lone = dataclasses.replace(reps[0], id="lone", k=0,
                               t_close_k=reps[0].t_close_k + 400 * 86400)
    real = reps + [lone]
    real_r = {t.id: 1.0 for t in real}
    out = baseline_stats(ctx, "M5", "B1_TOUCH", real, real_r, _const_table(-1.0), _split,
                         n_seeds=5)
    assert (out.n_real, out.n_matched, out.n_unmatched) == (21, 20, 1)


def test_all_bars_stats():
    tbl = _const_table(1.0)
    mask = np.zeros(len(tbl.r), dtype=bool)
    assert all_bars_stats(tbl, mask)["n"] == 0
    mask[:10] = True
    assert all_bars_stats(tbl, mask) == {"n": 20, "win_rate": 1.0, "exp_r": 1.0, "exp_pips": 10.0}
