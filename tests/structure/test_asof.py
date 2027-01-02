from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from fx_monitor.market.bars import load_ohlc_csv
from fx_monitor.structure.asof import ALL_TFS, WAVE_TFS, build_store, truncate_inputs

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def inputs():
    return (
        load_ohlc_csv(ROOT / "data/ohlc/yf_eurusd_m5_60d_20261222.csv", "M5"),
        load_ohlc_csv(ROOT / "data/ohlc/yf_eurusd_h1_730d_20261222.csv", "H1"),
    )


@pytest.fixture(scope="module")
def store(inputs):
    return build_store(*inputs)


def test_build_store_real(store):
    assert set(store.tfs) == set(ALL_TFS)
    for tf, data in store.tfs.items():
        assert (data.waves is not None) == (tf in WAVE_TFS)
        assert len(data.atr) == len(data.bars)


def test_asof_index_none_before_first_close(store, inputs):
    _, h1 = inputs
    assert store.asof_index("D1", h1.t[0]) is None


def test_store_truncation_invariant(store, inputs):
    m5, h1 = inputs
    rng = np.random.default_rng(0)
    for i in rng.integers(1500, 6000, 20).tolist():
        cut = build_store(*truncate_inputs(m5, h1, i))
        asof = m5.t_close[i]
        for tf in ALL_TFS:
            k = store.asof_index(tf, asof)
            assert cut.asof_index(tf, asof) == k
            n = 0 if k is None else k + 1
            for f in ("t", "t_close", "o", "h", "l", "c", "n_src"):
                a, b = getattr(store.tfs[tf].bars, f)[:n], getattr(cut.tfs[tf].bars, f)[:n]
                assert np.array_equal(a, b), (tf, f, i)
            assert np.array_equal(store.tfs[tf].atr[:n], cut.tfs[tf].atr[:n], equal_nan=True)
