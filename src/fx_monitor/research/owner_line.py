"""owner の線引き規則を、既存の関数をそのまま呼んで因子にする [C1-25]。

引数は corpus/entry_validator.py の F15 と同じ。読むのは直近 60 本の窓だけ。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

from fx_monitor.live.atr import atr
from fx_monitor.live.candle import Candle
from fx_monitor.live.pivots_v2 import detect_multi_scale_pivots
from fx_monitor.live.structure_detector import detect_extreme_anchored_trendline
from fx_monitor.market.bars import BarArray

OWNER_WINDOW: int = 60


@dataclass(frozen=True)
class OwnerLine:
    kind: Literal["HIGH", "LOW"]
    slope_pip_per_bar: float
    price_last: float
    price_prev: float
    start_index: int
    end_index: int
    n_touches: int


@dataclass(frozen=True)
class OwnerLineState:
    res: OwnerLine | None
    sup: OwnerLine | None


def owner_line_state(bars: BarArray, k: int, pip: float) -> OwnerLineState | None:
    if k < OWNER_WINDOW - 1:
        return None
    a = k - (OWNER_WINDOW - 1)
    window = [
        Candle(t=datetime.fromtimestamp(int(bars.t[i]), timezone.utc), o=float(bars.o[i]),
               h=float(bars.h[i]), l=float(bars.l[i]), c=float(bars.c[i]))
        for i in range(a, k + 1)
    ]
    atr_w = atr(window, period=14)
    pivots = detect_multi_scale_pivots(window, atr_m5=atr_w)
    found: dict[str, OwnerLine | None] = {}
    for kind in ("HIGH", "LOW"):
        top = detect_extreme_anchored_trendline(
            pivots, kind=kind,
            min_duration_bars=20,
            min_additional_touches=1.5,
            tolerance_pip=max(0.5, atr_w / pip * 0.6),
            top_k=1,
            direction_aware=True,
            swing_weight=1.0,
            micro_weight=0.7,
        )
        if top is None:
            found[kind] = None
            continue
        step = top.slope_pip_per_bar * pip
        found[kind] = OwnerLine(
            kind=kind,
            slope_pip_per_bar=float(top.slope_pip_per_bar),
            price_last=float(top.intercept_price + step * (OWNER_WINDOW - 1)),
            price_prev=float(top.intercept_price + step * (OWNER_WINDOW - 2)),
            start_index=int(top.start_index),
            end_index=int(top.end_index),
            n_touches=int(top.touch_count),
        )
    return OwnerLineState(res=found["HIGH"], sup=found["LOW"])
