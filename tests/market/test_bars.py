from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest

from fx_monitor.market import clock
from fx_monitor.market.bars import (
    check_bars,
    completed_upto,
    load_ohlc_csv,
    quality_summary,
    resample,
)
from fx_monitor.structure.asof import truncate_inputs
from tests.helpers.synth import bars_from_ohlc

ROOT = Path(__file__).resolve().parents[2]
M5_CSV = ROOT / "data/ohlc/yf_eurusd_m5_60d_20261222.csv"
H1_CSV = ROOT / "data/ohlc/yf_eurusd_h1_730d_20261222.csv"
FIELDS = ("t", "t_close", "o", "h", "l", "c", "n_src")


@pytest.fixture(scope="module")
def m5():
    return load_ohlc_csv(M5_CSV, "M5")


@pytest.fixture(scope="module")
def h1():
    return load_ohlc_csv(H1_CSV, "H1")


def test_load_m5_csv_real(m5):
    assert len(m5) == 16948
    assert m5.t[0] == 1790722800
    assert m5.t[-1] == 1797954300
    assert (m5.t_close - m5.t == 300).all()
    assert (m5.n_src == 1).all()


def test_load_h1_csv_real(h1):
    assert len(h1) == 17256
    assert h1.t[0] == int(datetime.fromisoformat("2024-03-06T00:00:00+00:00").timestamp())
    assert (h1.t_close - h1.t == 3600).all()


def test_check_bars_rejects():
    good = bars_from_ohlc([(1.0, 1.2, 0.9, 1.1)] * 3)
    check_bars(good)

    def bad(**kw):
        with pytest.raises(ValueError):
            check_bars(replace(good, **kw))

    bad(t=np.array([good.t[0], good.t[0], good.t[2]]))
    bad(t=good.t[::-1].copy())
    bad(h=np.array([1.2, 1.05, 1.2]))
    bad(c=np.array([1.1, np.nan, 1.1]))
    with pytest.raises(ValueError):
        check_bars(good.slice(0, 0))


def test_slice_is_copy():
    bars = bars_from_ohlc([(1.0, 1.2, 0.9, 1.1)] * 4)
    cut = bars.slice(1, 3)
    for f in FIELDS:
        getattr(cut, f)[0] = 0
    assert bars.t[1] != 0 and bars.o[1] == 1.0 and bars.h[1] == 1.2 and bars.n_src[1] == 1


def test_resample_m15_hand():
    pip = 1e-4
    rows = [(1.1, 1.1 + k * pip, 1.1 - k * pip, 1.1 + (k - 1) * pip * 0.5) for k in range(1, 7)]
    m5 = bars_from_ohlc(rows)
    out = resample(m5, "M15")
    assert len(out) == 2
    base = m5.t[0]
    assert list(out.t) == [base, base + 900]
    assert list(out.t_close) == [base + 900, base + 1800]
    assert out.o[0] == m5.o[0]
    assert out.h[0] == max(m5.h[:3])
    assert out.l[0] == min(m5.l[:3])
    assert out.c[0] == m5.c[2]
    assert out.h[1] == m5.h[5]
    assert list(out.n_src) == [3, 3]
    with pytest.raises(ValueError):
        resample(out, "H1")


def test_resample_drops_thin_bucket():
    # 足の開始は +0, +300, +600, +900 (単独), +1800, +2100
    bars = bars_from_ohlc([(1.0, 1.2, 0.9, 1.1)] * 6, gaps_after={3: 600})
    out = resample(bars, "M15")
    assert list(out.t - bars.t[0]) == [0, 1800]


def test_resample_d1_real_h1(h1):
    d1 = resample(h1, "D1")
    assert (np.diff(d1.t_close) > 0).all()
    for t, e, n in zip(d1.t.tolist(), d1.t_close.tolist(), d1.n_src.tolist()):
        start = clock.local_dt(t, clock.NY)
        assert start.hour == 17
        assert clock.local_dt(e, clock.NY).hour == 17
        assert start.weekday() not in (4, 5)
        assert n >= 12


def test_completed_upto_never_returns_unfinished(m5, h1):
    rng = np.random.default_rng(0)
    htfs = [resample(m5, "M15"), resample(h1, "H4"), resample(h1, "D1")]
    for k in rng.integers(0, len(m5), 500):
        asof = m5.t_close[k]
        for htf in htfs:
            n = completed_upto(htf, asof)
            assert n == 0 or htf.t_close[n - 1] <= asof
            assert n == len(htf) or htf.t_close[n] > asof


def test_resample_truncation_invariant(m5, h1):
    rng = np.random.default_rng(0)
    full = {tf: resample(m5 if tf == "M15" else h1, tf) for tf in ("M15", "H4", "D1", "W1")}
    for i in rng.integers(0, len(m5), 200):
        m5_cut, h1_cut = truncate_inputs(m5, h1, int(i))
        asof = m5.t_close[i]
        for tf, whole in full.items():
            cut = resample(m5_cut if tf == "M15" else h1_cut, tf)
            n = completed_upto(whole, asof)
            assert completed_upto(cut, asof) == n
            for f in FIELDS:
                assert np.array_equal(getattr(cut, f)[:n], getattr(whole, f)[:n]), (tf, f, i)


def test_quality_summary_real_m5(m5):
    q = quality_summary(m5, 1e-4)
    assert 0.10 < q["share_h_eq_l"] < 0.12
    assert 0.60 < q["share_wickless"] < 0.63
    assert 1.1 < q["tick_pips_median"] < 1.3
    assert q["n_gaps_gt_30min"] == 12
