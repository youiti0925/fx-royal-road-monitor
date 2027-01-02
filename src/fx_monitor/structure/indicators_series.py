"""指標の系列 (設計 8.1.2)。すべて前から順に決まる計算で、切り詰めても同じ値になる。"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from fx_monitor.market.bars import BarArray

_MACD_VALID = 5 * 26 - 1


@dataclass(frozen=True)
class IndicatorSeries:
    sma20: np.ndarray
    sma75: np.ndarray
    ema200: np.ndarray
    bb_mid: np.ndarray
    bb_up: np.ndarray
    bb_lo: np.ndarray
    bb_width: np.ndarray
    rsi14: np.ndarray
    macd: np.ndarray
    macd_signal: np.ndarray
    macd_hist: np.ndarray
    er20: np.ndarray
    tr: np.ndarray


def _nan(n: int) -> np.ndarray:
    return np.full(n, np.nan)


def sma(x: np.ndarray, n: int) -> np.ndarray:
    """窓ごとに平均を取る (累積和の丸め誤差を持ち込まない)。"""
    x = np.asarray(x, dtype=np.float64)
    out = _nan(len(x))
    if len(x) >= n:
        out[n - 1 :] = sliding_window_view(x, n).mean(axis=1)
    return out


def ema(x: np.ndarray, n: int, *, warm_mult: int = 5) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    out = _nan(len(x))
    if len(x) < n:
        return out
    alpha = 2.0 / (n + 1)
    e = float(np.mean(x[:n]))
    out[n - 1] = e
    values = x.tolist()
    for j in range(n, len(values)):
        e = e + alpha * (values[j] - e)
        out[j] = e
    out[: warm_mult * n - 1] = np.nan
    return out


def rsi_wilder(c: np.ndarray, n: int = 14, *, valid_from: int = 70) -> np.ndarray:
    c = np.asarray(c, dtype=np.float64)
    out = _nan(len(c))
    if len(c) <= n:
        return out
    d = np.diff(c).tolist()  # d[i-1] = c[i] - c[i-1]
    gain = sum(max(x, 0.0) for x in d[:n]) / n
    loss = sum(max(-x, 0.0) for x in d[:n]) / n
    first = max(n, valid_from - 1)  # valid_from は足の通し番号 (1 始まり)。wilder_atr14 と同じ [C1-34]
    for i in range(n, len(c)):
        if i > n:
            x = d[i - 1]
            gain = (gain * (n - 1) + max(x, 0.0)) / n
            loss = (loss * (n - 1) + max(-x, 0.0)) / n
        if i >= first:
            out[i] = 100.0 if loss == 0 else 100.0 - 100.0 / (1.0 + gain / loss)
    return out


def true_range(bars: BarArray, gap: np.ndarray) -> np.ndarray:
    """wilder_atr14 と同じ TR (ギャップの足と最初の足は h-l)。"""
    tr = bars.h - bars.l
    if len(bars) > 1:
        pc = bars.c[:-1]
        full = np.maximum.reduce([tr[1:], np.abs(bars.h[1:] - pc), np.abs(bars.l[1:] - pc)])
        tr[1:] = np.where(gap[1:], tr[1:], full)
    return tr


def _er(c: np.ndarray, n: int = 20) -> np.ndarray:
    out = _nan(len(c))
    if len(c) > n:
        den = sliding_window_view(np.abs(np.diff(c)), n).sum(axis=1)
        num = np.abs(c[n:] - c[:-n])
        with np.errstate(invalid="ignore", divide="ignore"):
            out[n:] = np.where(den > 0, num / den, np.nan)
    return out


def compute_indicators(bars: BarArray, gap: np.ndarray) -> IndicatorSeries:
    c = bars.c
    n = len(c)
    mid = sma(c, 20)
    sd = _nan(n)
    if n >= 20:
        sd[19:] = sliding_window_view(c, 20).std(axis=1, ddof=0)
    up = mid + 2.0 * sd
    lo = mid - 2.0 * sd

    macd = ema(c, 12, warm_mult=1) - ema(c, 26, warm_mult=1)
    signal = _nan(n)
    if n > 25:
        signal[25:] = ema(macd[25:], 9, warm_mult=1)
    macd[:_MACD_VALID] = np.nan
    signal[:_MACD_VALID] = np.nan

    return IndicatorSeries(
        sma20=mid,
        sma75=sma(c, 75),
        ema200=ema(c, 200),
        bb_mid=mid,
        bb_up=up,
        bb_lo=lo,
        bb_width=(up - lo) / mid,
        rsi14=rsi_wilder(c, 14),
        macd=macd,
        macd_signal=signal,
        macd_hist=macd - signal,
        er20=_er(c, 20),
        tr=true_range(bars, gap),
    )
