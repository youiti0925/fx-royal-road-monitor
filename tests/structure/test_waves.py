from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from fx_monitor.live.atr import atr as live_atr
from fx_monitor.live.candle import Candle
from fx_monitor.market.bars import BarArray, load_legacy_m5_json, load_ohlc_csv
from fx_monitor.structure.waves import (
    C1_WAVE_PARAMS,
    WaveParams,
    compute_waves,
    gap_flags,
    provisional_tip,
    wave_json,
    wave_legs_asof,
    wave_pivots_asof,
    wilder_atr14,
)
from tests.helpers.synth import bars_from_ohlc, flat_bars, make_m5
from tests.structure.fixtures.wave_reference import hierarchical, wilder_atr

ROOT = Path(__file__).resolve().parents[2]
PIP = 1e-4


@pytest.fixture(scope="module")
def real_m5():
    return load_ohlc_csv(ROOT / "data/ohlc/yf_eurusd_m5_60d_20261222.csv", "M5")


@pytest.fixture(scope="module")
def real_h1():
    return load_ohlc_csv(ROOT / "data/ohlc/yf_eurusd_h1_730d_20261222.csv", "H1")


def _events(ws, level):
    return [(p.conf[level], p.i, p.kind, p.price) for p in ws.by_level[level]]


def test_wave_known_answer():
    bars = flat_bars(
        [1.1000, 1.1005, 1.1010, 1.1015, 1.1020, 1.1014, 1.1008, 1.1014, 1.1020, 1.1030, 1.1024]
    )
    params = WaveParams(ks=(1.0, 2.0, 4.0), use_floor=False, warmup_bars=0)
    ws = compute_waves(bars, PIP, params, atr_override=np.full(11, 4.5e-4))
    assert _events(ws, 0) == [
        (1, 0, "L", 1.1000),
        (5, 4, "H", 1.1020),
        (7, 6, "L", 1.1008),
        (10, 9, "H", 1.1030),
    ]
    assert _events(ws, 1) == [(5, 0, "L", 1.1000), (6, 4, "H", 1.1020), (8, 6, "L", 1.1008)]
    assert _events(ws, 2) == [(6, 0, "L", 1.1000)]
    assert ws.dir[:, 10].tolist() == [-1, 1, 1]
    assert ws.tip_i[0, 10] == 10
    assert ws.tip_i[1, 10] == 9
    seen = wave_pivots_asof(ws, 5, 1)
    assert [p.i for p in seen] == [0]
    assert seen[0].conf == (1, 5, None)


def test_wave_truncation_invariant(real_m5, real_h1):
    rng = np.random.default_rng(0)
    cases = [(make_m5(3000, seed), 30) for seed in (0, 1, 2)]
    cases += [(real_m5.slice(0, 6000), 40), (real_h1.slice(0, 4000), 20)]
    total = 0
    for bars, k in cases:
        full = compute_waves(bars, PIP, C1_WAVE_PARAMS)
        for i in rng.choice(np.arange(400, len(bars) - 1), size=k, replace=False).tolist():
            cut = compute_waves(bars.slice(0, i + 1), PIP, C1_WAVE_PARAMS)
            assert wave_json(full, i) == wave_json(cut, i), i
            total += 1
    assert total == 150


def test_wave_no_repaint(real_m5):
    for bars in (make_m5(3000, 0), real_m5.slice(0, 6000)):
        ws = compute_waves(bars, PIP, C1_WAVE_PARAMS)
        for j in range(3):

            def seen(a):
                return {(p.i, p.kind, p.price, p.conf[j]) for p in wave_pivots_asof(ws, a, j)}

            prev = seen(399)
            for a in range(400, len(bars)):
                cur = seen(a)
                assert prev <= cur
                assert all(e[3] == a for e in cur - prev)
                prev = cur
            assert prev


def test_wave_asof_masks_future_conf(real_m5):
    bars = real_m5.slice(0, 6000)
    ws = compute_waves(bars, PIP, C1_WAVE_PARAMS)
    rng = np.random.default_rng(0)

    def walk(x, asof):
        if isinstance(x, dict):
            for key, val in x.items():
                if key in ("conf", "confirmed_at"):
                    vals = val if isinstance(val, list) else [val]
                    assert all(v is None or v <= asof for v in vals)
                walk(val, asof)
        elif isinstance(x, list):
            for val in x:
                walk(val, asof)

    for asof in rng.integers(100, len(bars), 200).tolist():
        for j in range(3):
            for p in wave_pivots_asof(ws, asof, j):
                assert all(c is None or c <= asof for c in p.conf)
            assert all(g.confirmed_at <= asof for g in wave_legs_asof(ws, asof, j))
        walk(json.loads(wave_json(ws, asof)), asof)


def test_wave_future_swap():
    a = make_m5(2000, 0)
    b = make_m5(2000, 9)
    cut = 1200
    delta = a.c[cut] - b.c[cut]
    cols = {}
    for name in ("o", "h", "l", "c"):
        col = getattr(a, name).copy()
        col[cut + 1 :] = getattr(b, name)[cut + 1 :] + delta
        cols[name] = col
    mixed = BarArray("M5", a.t, a.t_close, n_src=a.n_src, **cols)
    ws_a = compute_waves(a, PIP, C1_WAVE_PARAMS)
    ws_m = compute_waves(mixed, PIP, C1_WAVE_PARAMS)
    assert wave_json(ws_a, cut) == wave_json(ws_m, cut)
    assert wave_json(ws_a, 1999) != wave_json(ws_m, 1999)


def _all_series(real_m5, real_h1):
    for bars in [make_m5(3000, s) for s in range(5)] + [real_m5, real_h1]:
        yield compute_waves(bars, PIP, C1_WAVE_PARAMS)


def test_wave_alternation(real_m5, real_h1):
    for ws in _all_series(real_m5, real_h1):
        for j in range(3):
            kinds = [p.kind for p in ws.by_level[j]]
            assert all(x != y for x, y in zip(kinds, kinds[1:])), (ws.tf, j)
            assert (np.diff(ws.conf_by_level[j]) >= 0).all()


def test_wave_nesting(real_m5, real_h1):
    for ws in _all_series(real_m5, real_h1):
        for p in ws.pivots:
            for j in (1, 2):
                if p.conf[j] is not None:
                    assert p.conf[j - 1] is not None and p.conf[j - 1] <= p.conf[j]


def test_wave_confirmed_at_not_before_pivot(real_m5, real_h1):
    for ws in _all_series(real_m5, real_h1):
        assert ws.pivots
        assert all(p.conf[0] >= p.i for p in ws.pivots)


def test_wave_tie_first_bar():
    rows = [
        (1.1000, 1.1000, 1.1000, 1.1000),
        (1.1000, 1.1006, 1.1000, 1.1006),
        (1.1006, 1.1012, 1.1006, 1.1011),  # 最初の高値
        (1.1011, 1.1012, 1.1009, 1.1010),
        (1.1010, 1.1012, 1.1009, 1.1010),
        (1.1010, 1.1010, 1.1000, 1.1001),
    ]
    params = WaveParams(ks=(1.0, 2.0, 4.0), use_floor=False, warmup_bars=0)
    ws = compute_waves(bars_from_ohlc(rows), PIP, params, atr_override=np.full(6, 5e-4))
    highs = [p for p in ws.pivots if p.kind == "H"]
    assert [(p.i, p.price, p.retest_count) for p in highs] == [(2, 1.1012, 2)]


def test_wave_gap_bar_never_confirms():
    rows = [
        (1.1000, 1.1000, 1.1000, 1.1000),
        (1.1000, 1.1010, 1.1000, 1.1010),
        (1.1010, 1.1020, 1.1010, 1.1020),
        (1.0980, 1.0982, 1.0970, 1.0975),  # 40 分の空白の直後 (ギャップ足)
        (1.0975, 1.0976, 1.0972, 1.0974),
        (1.0974, 1.0995, 1.0974, 1.0994),
    ]
    bars = bars_from_ohlc(rows, gaps_after={2: 2400})
    params = WaveParams(ks=(1.0, 2.0, 4.0), use_floor=False, warmup_bars=0)
    ws = compute_waves(bars, PIP, params, atr_override=np.full(6, 5e-4))
    assert gap_flags(bars).tolist() == [True, False, False, True, False, False]
    for p in ws.pivots:
        assert 3 not in p.conf
    assert _events(ws, 0)[1] == (4, 2, "H", 1.1020)
    leg = [g for g in ws.legs[0] if g.i0 == 2]
    assert len(leg) == 1 and leg[0].i1 == 3 and leg[0].spans_gap is True
    assert ws.legs[0][0].spans_gap is False


def test_wave_floor():
    bars = make_m5(2000, 0)
    ws = compute_waves(
        bars, PIP, WaveParams(tick_pips=1.2), atr_override=np.full(len(bars), 1e-9)
    )
    assert len(ws.legs[0]) > 10
    assert all(abs(g.p1 - g.p0) >= 3.0e-4 - 1e-12 for g in ws.legs[0])


def test_wave_same_bar_close_candidate():
    rows = [
        (1.1070, 1.1070, 1.1070, 1.1070),
        (1.1070, 1.1070, 1.1060, 1.1060),  # 下降中にする
        (1.1050, 1.1050, 1.1000, 1.1010),  # 足 t = 2
        (1.1009, 1.1009, 1.1006, 1.1007),
        (1.1007, 1.1007, 1.1002, 1.1003),
    ]
    bars = bars_from_ohlc(rows)
    atr = np.full(5, 5e-4)
    kw = dict(ks=(1.0, 2.0, 4.0), use_floor=False, warmup_bars=0)
    t = 2
    ws = compute_waves(bars, PIP, WaveParams(**kw), atr_override=atr)
    assert ws.dir[0, t - 1] == -1
    assert (t, t, "L", 1.1000) in _events(ws, 0)
    assert ws.tip_i[0, t] == t
    assert provisional_tip(ws, t, 0).price == 1.1010
    high = [p for p in ws.pivots if p.i == t and p.kind == "H"]
    assert [(p.price, p.from_close) for p in high] == [(1.1010, True)]

    ext = compute_waves(bars, PIP, WaveParams(same_bar_cand="EXTREME", **kw), atr_override=atr)
    high = [p for p in ext.pivots if p.i == t and p.kind == "H"]
    assert [(p.price, p.from_close) for p in high] == [(1.1050, False)]


@pytest.mark.parametrize("which", ["legacy", "m5"])
def test_wave_matches_study_reference(which, real_m5):
    if which == "legacy":
        bars = load_legacy_m5_json(ROOT / "data/ohlc/experiment_7day.json")
    else:
        bars = real_m5.slice(0, 5000)
    assert bars.n_src.min() > 0
    atr = wilder_atr(bars.h, bars.l, bars.c)
    params = WaveParams(
        use_floor=False, use_gap_rule=False, same_bar_cand="EXTREME", warmup_bars=0
    )
    ws = compute_waves(bars, PIP, params, atr_override=atr)
    ref = hierarchical(bars.h, bars.l, bars.c, atr, ks=(1.5, 3.0, 6.0))
    kind = {1: "H", -1: "L"}
    for j in range(3):
        expected = [(t, i, kind[k], price) for t, i, k, price in ref[j]]
        ours = sorted(
            [(p.conf[j], p.i, p.kind, p.price) for p in ws.pivots if p.conf[j] is not None],
            key=lambda e: e[0],
        )
        assert expected
        assert ours == expected
        assert _events(ws, j) == expected


def test_wilder_atr_matches_live_atr():
    bars = make_m5(200, 0, weekend_gaps=False)
    out = wilder_atr14(bars, gap_flags(bars))
    candles = [
        Candle(t=int(t), o=o, h=h, l=l, c=c)
        for t, o, h, l, c in zip(bars.t, bars.o, bars.h, bars.l, bars.c)
    ]
    assert abs(out[-1] - live_atr(candles)) <= 1e-12
    assert np.isnan(out[:69]).all()
    assert not np.isnan(out[69])


def test_wilder_atr_gap_bar_uses_range_only():
    rows = [(1.1000, 1.1003, 1.0997, 1.1000)] * 80
    rows.append((1.1050, 1.1052, 1.1049, 1.1051))  # 前の終値から 50 pips
    bars = bars_from_ohlc(rows, gaps_after={79: 2 * 86400})
    gap = gap_flags(bars)
    assert gap[80]
    out = wilder_atr14(bars, gap)
    expected = (out[79] * 13 + (bars.h[80] - bars.l[80])) / 14
    assert out[80] == pytest.approx(expected, abs=1e-15)


def test_compute_waves_rejects_synthetic():
    bars = make_m5(100, 0)
    bars.n_src[50] = 0
    with pytest.raises(ValueError):
        compute_waves(bars, PIP)


def test_real_data_wave_counts_reported(real_m5):
    ws = compute_waves(real_m5, PIP, C1_WAVE_PARAMS)
    counts = [len(x) for x in ws.by_level]
    print("M5 wave pivots per level:", counts)
    assert counts[0] > counts[1] > counts[2] > 0
