"""水準因子 (追補 2.3.2 の縮小版)。本物とプラセボは同じ式で計算する。"""

from __future__ import annotations

import math
from typing import Literal, Sequence

from fx_monitor.structure.level_sets import FAMILIES, LEVEL_TAU, ORIGIN, Level

_PREFIXES = (("lv", "REAL"), ("lvp", "PLACEBO"))
_SUFFIXES = ("dist_atr", "type", "dist_behind_atr", "dist_ahead_atr", "near_behind", "near_ahead")


def level_factors(levels: Sequence[Level], c: float, a: float,
                  side: Literal["LONG", "SHORT"]) -> dict[str, int | float | str | None]:
    valid_atr = math.isfinite(a) and a > 0
    grouped: dict[tuple[str, str], list[Level]] = {}
    for lv in levels:
        grouped.setdefault((lv.source, lv.family), []).append(lv)

    out: dict[str, int | float | str | None] = {}
    for p, source in _PREFIXES:
        behind: set[str] = set()
        ahead: set[str] = set()
        any_known = False
        for fam in FAMILIES:
            cols = [f"{p}_{fam}_{s}" for s in _SUFFIXES]
            group = grouped.get((source, fam))
            if not group or not valid_atr:
                out.update(dict.fromkeys(cols))
                continue
            any_known = True
            nearest = min(group, key=lambda lv: (abs(c - lv.price), lv.price, lv.level_type))
            below = [lv for lv in group if lv.price <= c]
            above = [lv for lv in group if lv.price > c]
            lo = max(below, key=lambda lv: lv.price) if below else None
            hi = min(above, key=lambda lv: lv.price) if above else None
            back, front = (lo, hi) if side == "LONG" else (hi, lo)
            d_back = None if back is None else abs(c - back.price) / a
            d_front = None if front is None else abs(c - front.price) / a
            near_back = int(d_back is not None and d_back <= LEVEL_TAU)
            near_front = int(d_front is not None and d_front <= LEVEL_TAU)
            values = (abs(c - nearest.price) / a, nearest.level_type, d_back, d_front, near_back,
                      near_front)
            out.update(zip(cols, values))
            if near_back:
                behind.add(ORIGIN[fam])
            if near_front:
                ahead.add(ORIGIN[fam])
        out[f"{p}_any_behind_count"] = len(behind) if any_known else None
        out[f"{p}_any_ahead_count"] = len(ahead) if any_known else None
        out[f"f_{p}_confl"] = int(len(behind) >= 2) if any_known else None
    return out
