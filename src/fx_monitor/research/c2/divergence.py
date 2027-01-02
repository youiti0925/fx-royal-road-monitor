"""両方向の RSI ダイバージェンス (CYCLE2_PLAN 2.7)。"""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np

from fx_monitor.research.c2 import params_c2 as P2
from fx_monitor.structure.waves import WavePivot, WaveSeries, last_confirmed_pivots


def _pair(ps: Sequence[WavePivot], rsi14: np.ndarray):
    """(新, 古, 新の RSI, 古の RSI)。2 つ無いか RSI が NaN なら None。"""
    if len(ps) < 2:
        return None
    new, old = ps[0], ps[1]
    rn, ro = float(rsi14[new.i]), float(rsi14[old.i])
    if not (math.isfinite(rn) and math.isfinite(ro)):
        return None
    return new, old, rn, ro


def div_from(hs: Sequence[WavePivot], ls: Sequence[WavePivot],
             rsi14: np.ndarray) -> str | None:
    """hs / ls は確定が新しい順に最大 2 個。"""
    top, bot = _pair(hs, rsi14), _pair(ls, rsi14)
    if top is None and bot is None:
        return None
    bear = top is not None and top[0].price > top[1].price and top[2] < top[3]
    bull = bot is not None and bot[0].price < bot[1].price and bot[2] > bot[3]
    if bear and bull:
        return "BOTH"
    return "SHORT" if bear else "LONG" if bull else "NEUTRAL"


def div_at(ws: WaveSeries, rsi14: np.ndarray, k: int) -> str | None:
    return div_from(last_confirmed_pivots(ws, k, P2.DIV_LEVEL, "H", 2),
                    last_confirmed_pivots(ws, k, P2.DIV_LEVEL, "L", 2), rsi14)
