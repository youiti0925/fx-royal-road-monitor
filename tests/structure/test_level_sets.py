from __future__ import annotations

from collections import Counter

import numpy as np

from fx_monitor.market import clock
from fx_monitor.structure.asof import build_store, truncate_inputs
from fx_monitor.structure.level_sets import (
    LEVEL_TAU,
    fib_prices,
    levels_asof,
    placebo_rng,
)
from tests.helpers.realdata import small_ctx, small_real
from tests.helpers.synth import flat_bars, make_h1_from_m5

PIP = 1e-4


def _store():
    return small_ctx().store


def _sample(n, seed=0, lo=1500, tf="M5"):
    size = len(_store().tfs[tf].bars)
    rng = np.random.default_rng(seed)
    return rng.choice(np.arange(lo, size), size=n, replace=False).tolist()


def _of(ls, family, source):
    return [lv for lv in ls.levels if lv.family == family and lv.source == source]


def _flat_store(closes, start_t=1_790_726_400):
    m5 = flat_bars(closes, start_t=start_t)
    return build_store(m5, make_h1_from_m5(m5))


def test_round_levels_hand():
    store = _flat_store([1.10120] * 100)
    real = _of(levels_asof(store, "M5", 99), "ROUND", "REAL")
    got = sorted((lv.price, lv.level_type) for lv in real)
    assert got == [(1.09, "round_00"), (1.095, "round_50"), (1.1, "round_00"),
                   (1.105, "round_50"), (1.11, "round_00"), (1.115, "round_50")]


def test_round_placebo_weekly():
    store = _store()
    bars = store.tfs["M5"].bars
    week = np.array([clock.trading_week_start(int(t)) for t in bars.t_close.tolist()])
    weeks = sorted(set(week.tolist()))
    first = np.flatnonzero(week == weeks[1])
    second = np.flatnonzero(week == weeks[2])

    def offsets(k):
        out = set()
        for lv in _of(levels_asof(store, "M5", int(k)), "ROUND", "PLACEBO"):
            pips = lv.price / PIP
            out.add(round(pips - 50 * np.floor(pips / 50), 6))
            assert lv.valid_from_t == week[k]
        assert len(out) == 1
        return out.pop()

    a, b = offsets(first[10]), offsets(first[-10])
    other = offsets(second[10])
    assert a == b
    assert a != other
    assert 8.0 <= a <= 42.0 and 8.0 <= other <= 42.0


def test_day_placebo_shared_shift():
    store = _store()
    for k in _sample(20):
        ls = levels_asof(store, "M5", k)
        asof_t = int(store.tfs["M5"].bars.t_close[k])
        d = store.asof_index("D1", asof_t)
        d1 = store.tfs["D1"].bars
        real = {}
        shifts = []
        for fam in ("PDHL", "PP_TRAD", "PP_FIB", "PP_CAM"):
            real = {lv.level_type: lv.price for lv in _of(ls, fam, "REAL")}
            fake = _of(ls, fam, "PLACEBO")
            assert len(fake) == len(real) > 0
            shifts += [lv.price - real[lv.level_type[3:]] for lv in fake]
        assert max(shifts) - min(shifts) < 1e-12
        span = float(d1.h[d] - d1.l[d])
        assert 0.15 * span - 1e-12 <= abs(shifts[0]) <= 1.0 * span + 1e-12


def test_prev_day_levels_from_completed_d1_only():
    store = _store()
    d1 = store.tfs["D1"].bars
    for k in _sample(50, seed=1):
        asof_t = int(store.tfs["M5"].bars.t_close[k])
        d = store.asof_index("D1", asof_t)
        real = {lv.level_type: lv.price for lv in _of(levels_asof(store, "M5", k), "PDHL", "REAL")}
        assert real == {"prev_day_high": d1.h[d], "prev_day_low": d1.l[d]}
        assert d1.t_close[d] <= asof_t


def test_pp_fib_dup_not_emitted():
    ls = levels_asof(_store(), "M5", 3000)
    types = {lv.level_type for lv in ls.levels}
    assert not types & {"pp_fib_R3", "pp_fib_S3", "pb_pp_fib_R3", "pb_pp_fib_S3"}
    assert len(_of(ls, "PP_FIB", "REAL")) == 4


def test_swing_levels_confirmed_only():
    store = _store()
    seen = 0
    for k in _sample(50, seed=2):
        ls = levels_asof(store, "M5", k)
        asof_t = int(store.tfs["M5"].bars.t_close[k])
        for lv in ls.levels:
            if lv.family not in ("SW_LTF", "SW_HTF") or lv.source != "REAL":
                continue
            seen += 1
            assert lv.valid_from_t <= asof_t
            tf, t, kind = lv.anchor_key.split(":")
            data = store.tfs[tf]
            i = int(np.searchsorted(data.bars.t, int(t)))
            pivot = next(p for p in data.waves.pivots if p.i == i and p.kind == kind)
            if not pivot.from_close:
                assert lv.price == (data.bars.h[i] if kind == "H" else data.bars.l[i])
    assert seen > 0


def test_fib_levels_hand():
    up = fib_prices(1.1000, 1.1100)
    for key, value in (("fibr_618", 1.10382), ("fibr_236", 1.10764), ("fibe_1618", 1.11618),
                       ("fibe_1272", 1.11272)):
        assert abs(up[key] - value) < 1e-12, key
    down = fib_prices(1.1100, 1.1000)
    assert abs(down["fibr_618"] - 1.10618) < 1e-12
    assert abs(down["fibe_1618"] - 1.09382) < 1e-12


def test_fib_placebo_separation_or_none():
    store = _store()
    data = store.tfs["M5"]
    counts = Counter()
    for k in _sample(200, seed=3):
        ls = levels_asof(store, "M5", k)
        counts[ls.fibr_separable] += 1
        real = _of(ls, "FIBR", "REAL")
        fake = _of(ls, "FIBR", "PLACEBO")
        if ls.fibr_separable == 1:
            assert len(real) == len(fake) == 5
            # ATR は脚が確定した足の値 (valid_from_t = その足の終値時刻)
            j = int(np.searchsorted(data.bars.t_close, real[0].valid_from_t))
            a = float(data.atr[j])
            for f in fake:
                assert all(abs(f.price - r.price) >= 2 * LEVEL_TAU * a - 1e-12 for r in real)
        else:
            assert not real and not fake
    print("FIBR separable 1/0/None:", counts[1], counts[0], counts[None])


def test_levels_asof_no_future():
    store = _store()
    for tf in ("M5", "M15"):
        lo = 1500 if tf == "M5" else 500
        for k in _sample(200, seed=4, lo=lo, tf=tf):
            asof_t = int(store.tfs[tf].bars.t_close[k])
            assert all(lv.valid_from_t <= asof_t for lv in levels_asof(store, tf, k).levels)


def test_placebo_deterministic():
    store = _store()
    assert levels_asof(store, "M5", 2222) == levels_asof(store, "M5", 2222)
    assert placebo_rng("DAY", "123", 0).uniform() == placebo_rng("DAY", "123", 0).uniform()


def test_levels_truncation_invariant():
    m5, h1 = small_real()
    full = _store()
    rng = np.random.default_rng(0)
    for i in rng.choice(np.arange(1500, 4000), size=25, replace=False).tolist():
        cut = build_store(*truncate_inputs(m5, h1, i))
        assert levels_asof(full, "M5", i) == levels_asof(cut, "M5", i), i
        k = full.asof_index("M15", int(m5.t_close[i]))
        assert levels_asof(full, "M15", k) == levels_asof(cut, "M15", k), i
