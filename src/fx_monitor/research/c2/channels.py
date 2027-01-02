"""チャネルと収束 (CYCLE2_PLAN 2.5)。足 k までだけを読む。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np

from fx_monitor.market.bars import BarArray
from fx_monitor.research.c2 import params_c2 as P2
from fx_monitor.research.c2.lines import Line, tol_c


@dataclass(frozen=True)
class Channel:
    upper: Line
    lower: Line
    source: str
    a: int
    n_ov: int
    width_a: float
    width_k: float
    ratio: float
    ch_type: str  # "CONVERGING" | "PARALLEL" | "DIVERGING"
    containment: float
    to_apex: float | None


def channels_at(lines: Sequence[Line], bars: BarArray, atr: np.ndarray, k: int,
                pip: float) -> list[Channel]:
    a_k = float(atr[k])
    if not a_k > 0:
        return []
    tol = tol_c(a_k, pip)
    c_k = float(bars.c[k])
    out: list[Channel] = []
    for source in ("REAL", "PLACEBO"):
        ups = [x for x in lines if x.source == source and x.kind == "HIGH"]
        lows = [x for x in lines if x.source == source and x.kind == "LOW"]
        for up in ups:
            for low in lows:
                a = max(up.i0, low.i0)
                n_ov = k - a + 1
                if n_ov < P2.CH_MIN_OVERLAP:
                    continue
                width_a = up.price_at(a) - low.price_at(a)
                width_k = up.price_at(k) - low.price_at(k)
                if not (width_a > 0 and width_k > 0):
                    continue
                j = np.arange(a, k + 1)
                c = bars.c[a:k + 1]
                inside = (low.price_at(j) - tol <= c) & (c <= up.price_at(j) + tol)
                containment = float(np.mean(inside))
                if containment < P2.CH_CONTAINMENT:
                    continue
                ratio = width_k / width_a
                to_apex = None
                if ratio < P2.CH_CONV_RATIO:
                    ch_type = "CONVERGING"
                    d = low.slope - up.slope
                    if not (width_k >= 1.0 * a_k and d > 0):
                        continue
                    to_apex = width_k / d
                    if not (0 < to_apex <= P2.CH_APEX_MAX_MULT * n_ov):
                        continue
                    if not low.price_at(k) <= c_k <= up.price_at(k):
                        continue
                elif ratio > P2.CH_DIV_RATIO:
                    ch_type = "DIVERGING"
                else:
                    ch_type = "PARALLEL"
                out.append(Channel(up, low, source, a, n_ov, width_a, width_k, ratio, ch_type,
                                   containment, to_apex))
    out.sort(key=lambda x: (-x.containment, -x.n_ov, x.upper.line_id, x.lower.line_id))
    return out


def best_channel(chs: Sequence[Channel], source: str) -> Channel | None:
    return next((x for x in chs if x.source == source), None)


def channels_cached(ctx, book, k: int) -> list[Channel]:
    """LineBook の足 k のチャネル (ctx.cache に置く)。"""
    key = ("c2", "channels", book.tf, k)
    out = ctx.cache.get(key)
    if out is None:
        out = ctx.cache[key] = channels_at(book.live[k], book.data.bars, book.data.atr, k, ctx.pip)
    return out
