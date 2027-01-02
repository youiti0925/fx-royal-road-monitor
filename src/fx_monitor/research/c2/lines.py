"""斜め線の対象とプラセボ (CYCLE2_PLAN 2.3)。

どの線も、created_k の足の終値までの情報だけで作る。実体抜けは因子で、線を捨てる条件にしない。
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Sequence

import numpy as np

from fx_monitor.market.bars import BarArray
from fx_monitor.research import params as P
from fx_monitor.research.c2 import params_c2 as P2
from fx_monitor.research.owner_line import OWNER_WINDOW, owner_line_state
from fx_monitor.structure.level_sets import placebo_rng
from fx_monitor.structure.waves import (
    WavePivot,
    WaveSeries,
    gap_flags,
    wave_pivots_asof,
    wilder_atr14,
)


@dataclass(frozen=True)
class Line:
    line_id: str
    gen: str  # "OWNER" | "P3"
    kind: str  # "HIGH" | "LOW"
    source: str  # "REAL" | "PLACEBO"
    tf: str
    i0: int
    i1: int
    i_ref: int
    p_ref: float
    slope: float  # 価格 / 足
    created_k: int
    n_touches: int
    body_viol: int

    def price_at(self, j: int) -> float:
        return self.p_ref + self.slope * (j - self.i_ref)


def tol_c(atr_k: float, pip: float) -> float:
    return max(P.TOL_MIN_PIPS * pip, P.TOL_ATR * float(atr_k))


def body_violations(kind: str, i0: int, k: int, price_at: Callable, o, c, tol: float) -> int:
    """(i0, k] で実体が線を tol より大きく超えた足の数。"""
    if k <= i0:
        return 0
    j = np.arange(i0 + 1, k + 1)
    oo = np.asarray(o, dtype=np.float64)[i0 + 1:k + 1]
    cc = np.asarray(c, dtype=np.float64)[i0 + 1:k + 1]
    line = price_at(j)
    if kind == "HIGH":
        return int(np.count_nonzero(np.maximum(oo, cc) > line + tol))
    return int(np.count_nonzero(np.minimum(oo, cc) < line - tol))


def owner_lines_at(bars: BarArray, tf: str, k: int, pip: float,
                   atr_k: float | None = None) -> list[Line]:
    """owner の検出器 (直近 60 本の窓) をそのまま呼ぶ。atr_k は足 k の時間足の ATR。"""
    s = owner_line_state(bars, k, pip)
    if s is None:
        return []
    if atr_k is None:
        atr_k = _atr_at(bars, k)
    a = k - (OWNER_WINDOW - 1)
    out: list[Line] = []
    for ol in (s.res, s.sup):
        if ol is None:
            continue
        i0, i1 = a + ol.start_index, a + ol.end_index
        line = Line(f"OWNER|{ol.kind}|{i0}|{i1}", "OWNER", ol.kind, "REAL", tf, i0, i1, k,
                    ol.price_last, ol.price_last - ol.price_prev, k, ol.n_touches, 0)
        out.append(_with_viol(line, bars, k, atr_k, pip))
    return out


def _atr_at(bars: BarArray, k: int) -> float:
    head = bars.slice(0, k + 1)
    return float(wilder_atr14(head, gap_flags(head))[k])


def _with_viol(line: Line, bars: BarArray, k: int, atr_k: float, pip: float) -> Line:
    n = body_violations(line.kind, line.i0, k, line.price_at, bars.o, bars.c, tol_c(atr_k, pip))
    return replace(line, body_viol=n)


def p3_candidates(piv: Sequence[WavePivot], tol: float) -> list[tuple[WavePivot, WavePivot, int]]:
    """同じ種類のピボット (i の昇順) から (端点 a, 端点 b, タッチ数) を並べて返す。"""
    cand: list[tuple[WavePivot, WavePivot, int]] = []
    for x, a in enumerate(piv):
        for b in piv[x + 1:]:
            if b.i - a.i < P2.P3_MIN_SEP:
                continue
            slope = (b.price - a.price) / (b.i - a.i)
            touches = sum(1 for p in piv if abs(p.price - (a.price + slope * (p.i - a.i))) <= tol)
            if touches >= P2.P3_MIN_TOUCHES:
                cand.append((a, b, touches))
    cand.sort(key=lambda t: (-t[2], -(t[1].i - t[0].i), t[0].i, t[1].i))
    return cand[:P2.P3_NEW_PER_UPDATE]


def p3_lines_at(ws: WaveSeries, bars: BarArray, atr: np.ndarray, tf: str, k: int,
                pip: float) -> list[Line]:
    """確定した波のピボットに当てた線。"""
    a_k = float(atr[k])
    if not a_k > 0:
        return []
    confirmed = wave_pivots_asof(ws, k, P2.P3_LEVEL)
    out: list[Line] = []
    for kind, pk in (("HIGH", "H"), ("LOW", "L")):
        piv = [p for p in confirmed if p.kind == pk and not p.warmup][-P2.P3_MAX_PIVOTS:]
        for a, b, touches in p3_candidates(piv, tol_c(a_k, pip)):
            line = Line(f"P3|{kind}|{a.i}|{b.i}", "P3", kind, "REAL", tf, a.i, b.i, a.i,
                        a.price, (b.price - a.price) / (b.i - a.i), k, touches, 0)
            out.append(_with_viol(line, bars, k, a_k, pip))
    return out


def placebo_twin(real: Line, slope_pool: Sequence[float], c_k: float, atr_k: float, o, c,
                 pip: float) -> Line:
    """傾きと価格の分布を本物にそろえた偽の線。引く順は 傾き、ずらす幅、向き。"""
    rng = placebo_rng("LINE", real.line_id, 0)
    if len(slope_pool) >= P2.PLACEBO_LINE_MIN_POOL:
        slope = slope_pool[int(rng.integers(len(slope_pool)))]
    else:
        slope = -real.slope
    mag = float(rng.uniform(*P2.PLACEBO_LINE_SHIFT_ATR))
    sign = 1.0 if rng.random() < 0.5 else -1.0
    k = real.created_k
    p_k = real.price_at(k) + sign * mag * float(atr_k)
    kind = "HIGH" if p_k > c_k else "LOW"
    twin = Line("P|" + real.line_id, real.gen, kind, "PLACEBO", real.tf, real.i0, real.i1, k,
                float(p_k), float(slope), k, 0, 0)
    n = body_violations(kind, twin.i0, k, twin.price_at, o, c, tol_c(atr_k, pip))
    return replace(twin, body_viol=n)
