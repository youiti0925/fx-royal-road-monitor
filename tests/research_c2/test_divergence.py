"""RSI ダイバージェンス (CYCLE2_PLAN 2.7)。"""

import numpy as np

from fx_monitor.research.c2.divergence import div_from
from fx_monitor.structure.waves import WavePivot

_RSI = np.array([70.0, 60.0, 30.0, 40.0])


def _p(i, price, kind):
    return WavePivot(i, i, price, kind, (i, None, None), 0, False)


# 確定が新しい順
_BEAR = [_p(1, 1.11, "H"), _p(0, 1.10, "H")]
_BULL = [_p(3, 1.09, "L"), _p(2, 1.10, "L")]


def test_bearish():
    assert div_from(_BEAR, [], _RSI) == "SHORT"


def test_bullish():
    assert div_from([], _BULL, _RSI) == "LONG"


def test_both_neutral_none():
    assert div_from(_BEAR, _BULL, _RSI) == "BOTH"
    assert div_from(_BEAR[::-1], _BULL[::-1], _RSI) == "NEUTRAL"
    assert div_from(_BEAR[:1], _BULL[:1], _RSI) is None
    assert div_from(_BEAR, [], np.array([np.nan, 60.0])) is None
