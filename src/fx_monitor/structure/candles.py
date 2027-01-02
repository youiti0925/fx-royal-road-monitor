"""足の形 (設計 8.7.2。ヒゲの下限を追加 [C1-08])。o,h,l,c は配列、j は足の index。"""

from __future__ import annotations

import math
from typing import Literal

MIN_WICK_PIPS: float = 1.2  # 価格 1 刻み

CandleDirection = Literal["UP", "DOWN"]


def body_kind(o, h, l, c, j: int, atr_j: float, direction: CandleDirection, *,
              body_atr: float = 1.0) -> bool:
    a = float(atr_j)
    if math.isnan(a):
        return False
    body = float(c[j]) - float(o[j]) if direction == "UP" else float(o[j]) - float(c[j])
    return body >= body_atr * a


def is_pin(o, h, l, c, j: int, direction: CandleDirection, pip: float, *,
           min_wick_pips: float = MIN_WICK_PIPS) -> bool:
    oj, hj, lj, cj = float(o[j]), float(h[j]), float(l[j]), float(c[j])
    need = max(2 * abs(cj - oj), min_wick_pips * pip)
    if direction == "UP":
        return min(oj, cj) - lj >= need and cj >= lj + (2 / 3) * (hj - lj)
    return hj - max(oj, cj) >= need and cj <= hj - (2 / 3) * (hj - lj)


def is_engulf(o, h, l, c, j: int, direction: CandleDirection) -> bool:
    if j <= 0:
        return False
    oj, cj, op, cp = float(o[j]), float(c[j]), float(o[j - 1]), float(c[j - 1])
    if direction == "UP":
        return cj > oj and cp < op and cj >= op and oj <= cp
    return cj < oj and cp > op and cj <= op and oj >= cp


def confirm_kind(o, h, l, c, j: int, atr_j: float, direction: CandleDirection,
                 pip: float) -> Literal["BODY", "PIN", "ENGULF", "NONE"]:
    if body_kind(o, h, l, c, j, atr_j, direction):
        return "BODY"
    if is_pin(o, h, l, c, j, direction, pip):
        return "PIN"
    if is_engulf(o, h, l, c, j, direction):
        return "ENGULF"
    return "NONE"
