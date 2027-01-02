from __future__ import annotations

from dataclasses import fields

import numpy as np

from fx_monitor.structure.indicators_series import (
    compute_indicators,
    ema,
    rsi_wilder,
    sma,
)
from fx_monitor.structure.waves import gap_flags
from tests.helpers.realdata import small_real
from tests.helpers.synth import flat_bars


def _ind(closes):
    bars = flat_bars(closes)
    return compute_indicators(bars, gap_flags(bars))


def test_sma_hand():
    out = sma(np.arange(1, 31, dtype=float), 20)
    assert out[19] == 10.5
    assert out[29] == 20.5
    assert np.isnan(out[18])


def test_ema_hand():
    out = ema(np.array([1, 2, 3, 4, 5, 6], dtype=float), 3, warm_mult=1)
    np.testing.assert_array_equal(out, [np.nan, np.nan, 2.0, 3.0, 4.0, 5.0])
    long = ema(np.full(1200, 5.0), 200)
    assert np.isnan(long[998])
    assert long[999] == 5.0


def test_bb_hand():
    ind = _ind([float(x) for x in range(1, 31)])
    assert ind.bb_mid[19] == 10.5
    assert abs((ind.bb_up[19] - ind.bb_mid[19]) - 2 * np.sqrt(33.25)) < 1e-12


def test_rsi_hand():
    c = [10.0]
    for i in range(39):
        c.append(c[-1] + (2.0 if i % 2 == 0 else -1.0))
    assert abs(rsi_wilder(np.array(c), 14, valid_from=14)[14] - (100 - 100 / (1 + 2))) < 1e-9
    up = rsi_wilder(np.arange(100, dtype=float))
    assert up[69] == 100.0
    assert np.isnan(up[68])


def test_macd_warmup():
    ind = _ind([1.25] * 200)
    assert np.isnan(ind.macd[128])
    assert ind.macd[129] == 0.0
    assert ind.macd_hist[129] == 0.0


def test_er20_hand():
    up = _ind([float(x) for x in range(1, 41)])
    assert up.er20[20] == 1.0
    assert np.isnan(up.er20[19])
    zig = _ind([10.0 + (i % 2) for i in range(40)])
    assert zig.er20[20] == 0.0


def test_indicators_truncation_exact():
    m5 = small_real()[0]
    cut = m5.slice(0, 2500)
    full = compute_indicators(m5, gap_flags(m5))
    part = compute_indicators(cut, gap_flags(cut))
    for f in fields(full):
        np.testing.assert_array_equal(getattr(full, f.name)[:2500], getattr(part, f.name),
                                      err_msg=f.name)
