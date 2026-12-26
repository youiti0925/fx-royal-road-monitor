from __future__ import annotations

import math

import numpy as np

from fx_monitor.market.bars import BarArray
from fx_monitor.research.context import build_context
from fx_monitor.research.factors import compute_factors
from fx_monitor.structure.asof import build_store, truncate_inputs
from tests.helpers.realdata import small_ctx, small_real
from tests.helpers.synth import make_h1_from_m5, make_m5


def test_factors_truncation_invariant():
    m5, h1 = small_real()
    full = small_ctx()
    rng = np.random.default_rng(0)
    for i in rng.choice(np.arange(1500, 4000), size=25, replace=False).tolist():
        cut = build_context(build_store(*truncate_inputs(m5, h1, i)))
        k15 = full.store.asof_index("M15", int(m5.t_close[i]))
        for tf, k in (("M5", i), ("M15", k15)):
            if k is None:
                continue
            for side in ("LONG", "SHORT"):
                assert compute_factors(full, tf, k, side) == compute_factors(cut, tf, k, side), (
                    i, tf, side)


def test_factors_no_nan_and_known_types():
    ctx = small_ctx()
    rng = np.random.default_rng(1)
    for k in rng.choice(np.arange(0, 4000), size=200, replace=False).tolist():
        row = compute_factors(ctx, "M5", k, "SHORT")
        for col, v in row.items():
            assert v is None or type(v) in (int, float, str), col
            if type(v) is float:
                assert math.isfinite(v), col
            if col.startswith("f_"):
                assert v in (0, 1, None), col


def test_factors_future_swap():
    a, b = make_m5(3000, 0), make_m5(3000, 1)
    assert np.array_equal(a.t, b.t)
    cols = [np.concatenate([getattr(a, n)[:2001], getattr(b, n)[2001:]]) for n in "ohlc"]
    mixed = BarArray("M5", a.t, a.t_close, *cols, a.n_src)
    assert not np.array_equal(a.c, mixed.c)
    rows = []
    for m5 in (a, mixed):
        ctx = build_context(build_store(m5, make_h1_from_m5(m5)))
        rows.append([compute_factors(ctx, "M5", 2000, s) for s in ("LONG", "SHORT")])
    assert rows[0] == rows[1]
