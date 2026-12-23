"""型とネックラインの終値抜け (CYCLE2_PLAN 2.6)。"""

from types import SimpleNamespace

import numpy as np
import pytest

from fx_monitor.research.c2.patterns_c2 import PatternBook, detect_patterns
from fx_monitor.research.c2.profiles import P_H1, build_context_c2, build_store_c2
from fx_monitor.research.c2.triggers_c2 import pattern_triggers
from fx_monitor.structure.waves import WavePivot
from tests.helpers.c2 import small_h1_ctx
from tests.helpers.realdata import real_h1
from tests.helpers.synth import bars_from_ohlc

PIP = 0.0001
ATR = 10 * PIP


def _p(i, price, kind, conf=None):
    return WavePivot(i, i, price, kind, (i + 2 if conf is None else conf, None, None), 0, False)


def _detect(highs, lows, side="SHORT"):
    """天井系と底系は別々に判定する。谷どうしが底の型になる入力もあるので、片側だけを見る。"""
    hs = [_p(i, p, "H") for i, p in highs]
    ls = [_p(i, p, "L") for i, p in lows]
    return [x for x in detect_patterns(hs, ls, ATR, 60) if x.side == side]


def test_double_top_geometry():
    out = _detect([(10, 1.1050), (30, 1.1052)], [(20, 1.1000)])
    assert [(x.pn_type, x.side) for x in out] == [("DOUBLE_TOP", "SHORT")]
    assert out[0].neckline == 1.1000 and out[0].extreme == 1.1052
    assert out[0].pn_id == "DOUBLE_TOP|10|30"


def test_double_top_rejects_far_peaks():
    assert _detect([(10, 1.1050), (30, 1.1057)], [(20, 1.1000)]) == []


def test_triple_top_uses_lower_valley():
    out = _detect([(10, 1.1050), (30, 1.1051), (50, 1.1049)], [(20, 1.1010), (40, 1.1000)])
    assert [x.pn_type for x in out] == ["TRIPLE_TOP"] and out[0].neckline == 1.1000


def test_head_and_shoulders():
    lows = [(20, 1.1010), (40, 1.1015)]
    out = _detect([(10, 1.1050), (30, 1.1080), (50, 1.1052)], lows)
    assert [x.pn_type for x in out] == ["HS"] and out[0].neckline == 1.1010
    assert out[0].extreme == 1.1080
    out = _detect([(10, 1.1050), (30, 1.1054), (50, 1.1052)], lows)
    assert [x.pn_type for x in out] == ["TRIPLE_TOP"]


@pytest.mark.parametrize("highs,lows,pn_type", [
    ([(10, 1.1050), (30, 1.1052)], [(20, 1.1000)], "DOUBLE_BOTTOM"),
    ([(10, 1.1050), (30, 1.1051), (50, 1.1049)], [(20, 1.1010), (40, 1.1000)], "TRIPLE_BOTTOM"),
    ([(10, 1.1050), (30, 1.1080), (50, 1.1052)], [(20, 1.1010), (40, 1.1015)], "IHS"),
])
def test_bottoms_are_mirrors(highs, lows, pn_type):
    top = _detect(highs, lows)[0]
    out = _detect([(i, 2.2 - p) for i, p in lows], [(i, 2.2 - p) for i, p in highs],
                  "LONG")
    assert [(x.pn_type, x.side) for x in out] == [(pn_type, "LONG")]
    assert out[0].neckline == pytest.approx(2.2 - top.neckline)
    assert out[0].extreme == pytest.approx(2.2 - top.extreme)


# ---- 足を進める ----
_PIVOTS = (_p(10, 1.1050, "H", 12), _p(20, 1.1000, "L", 22), _p(30, 1.1052, "H", 35))


def _book(overrides, n=100):
    """終値は 1.1020。overrides = {足: (o, h, l, c)}。"""
    rows = [overrides.get(k, (1.1020, 1.1022, 1.1018, 1.1020)) for k in range(n)]
    bars = bars_from_ohlc(rows, tf="H1")
    waves = SimpleNamespace(
        by_level=(_PIVOTS, (), ()),
        conf_by_level=(np.array([p.conf[0] for p in _PIVOTS]), np.array([]), np.array([])))
    data = SimpleNamespace(bars=bars, atr=np.full(n, ATR), waves=waves)
    ctx = SimpleNamespace(store=SimpleNamespace(tfs={"H1": data}), pip=PIP,
                          ind={"H1": SimpleNamespace(rsi14=np.full(n, 50.0))})
    book = PatternBook(ctx, P_H1, "H1")
    for k in range(n):
        book.step(k)
    return book


def _events(book):
    return [e for bar in book.events for e in bar]


_UNDER = (1.1005, 1.1006, 1.0990, 1.0995)  # 終値がネックラインの下


def test_break_needs_close():
    wick = (1.1020, 1.1022, 1.0990, 1.1010)
    out = _events(_book({40: wick, 41: _UNDER}))
    assert [(e.k, e.obj.side) for e in out] == [(41, "SHORT")]
    attrs = dict(out[0].attrs)
    assert attrs["pn_late"] == 0 and attrs["pn_since_conf"] == 6
    assert attrs["pn_break_thr"] == 1
    assert out[0].stop == pytest.approx(1.1052 + 0.5 * ATR)


def test_one_trigger_per_pattern():
    assert len(_events(_book({40: _UNDER, 44: _UNDER}))) == 1


def test_failed_and_expired():
    above = (1.1020, 1.1070, 1.1018, 1.1063)
    assert _events(_book({38: above, 41: _UNDER})) == []
    assert _events(_book({35 + 49: _UNDER})) == []
    assert len(_events(_book({35 + 48: _UNDER}))) == 1


def test_late_flag():
    out = _events(_book({32: _UNDER, 40: _UNDER}))
    assert [(e.k, dict(e.attrs)["pn_late"]) for e in out] == [(40, 1)]


def test_no_lookahead_truncation():
    store = build_store_c2(P_H1, m5=None, h1=real_h1().slice(0, 2400))

    def key(rows):
        return {(t.id, t.stop, t.attrs) for t in rows if t.k <= 2399}

    short = key(pattern_triggers(build_context_c2(P_H1, store), P_H1, "H1"))
    assert short and short == key(pattern_triggers(small_h1_ctx(), P_H1, "H1"))
