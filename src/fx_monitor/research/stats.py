"""件数・ぶれ幅・検定の計算 (計画 4.3)。numpy と math だけ。乱数は固定 seed。"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, Sequence

import numpy as np

MIN_CELL: int = 30
REF_CELL: int = 100
FDR_Q: float = 0.10
N_BOOT: int = 5000
BOOT_SEED: int = 20261222
MIN_VALID_DRAWS: int = 1000
_NAN = float("nan")


def wilson_ci(wins: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return _NAN, _NAN
    p = wins / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return center - half, center + half


def breakeven_win_rate(avg_win_r: float | None, avg_loss_r: float | None) -> float | None:
    if avg_win_r is None or avg_loss_r is None or not (avg_win_r > 0 and avg_loss_r > 0):
        return None
    return avg_loss_r / (avg_win_r + avg_loss_r)


def profit_factor(r: Sequence[float]) -> float | None:
    gain = sum(float(x) for x in r if x > 0)
    loss = -sum(float(x) for x in r if x < 0)
    return None if loss <= 0 else gain / loss


def max_drawdown_r(r: Sequence[float]) -> float:
    total = peak = worst = 0.0
    for x in r:
        total += float(x)
        peak = max(peak, total)
        worst = max(worst, peak - total)
    return worst


def longest_losing_streak(r: Sequence[float]) -> int:
    best = run = 0
    for x in r:
        run = run + 1 if x <= 0 else 0
        best = max(best, run)
    return best


def _block_index(blocks: np.ndarray) -> tuple[np.ndarray, int]:
    uniq, inv = np.unique(np.asarray(blocks), return_inverse=True)
    return inv.reshape(-1), len(uniq)


def _draws(n_blocks: int, n_boot: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, n_blocks, size=(n_boot, n_blocks))


def block_bootstrap_mean_ci(values: np.ndarray, blocks: np.ndarray, *, n_boot: int = N_BOOT,
                            seed: int = BOOT_SEED,
                            alpha: float = 0.05) -> tuple[float, float, int]:
    values = np.asarray(values, dtype=np.float64)
    inv, b = _block_index(blocks)
    if b < 2:
        return _NAN, _NAN, b
    sums = np.bincount(inv, weights=values, minlength=b)
    counts = np.bincount(inv, minlength=b).astype(np.float64)
    idx = _draws(b, n_boot, seed)
    stat = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    lo, hi = np.quantile(stat, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi), b


def _summary(stat: np.ndarray, alpha: float) -> tuple[float, float, float]:
    m = len(stat)
    lo, hi = np.quantile(stat, [alpha / 2, 1 - alpha / 2])
    below = (1 + int(np.sum(stat <= 0))) / (m + 1)
    above = (1 + int(np.sum(stat >= 0))) / (m + 1)
    return float(lo), float(hi), float(min(1.0, 2 * min(below, above)))


def block_bootstrap_diff(values: np.ndarray, group: np.ndarray, blocks: np.ndarray, *,
                         n_boot: int = N_BOOT, seed: int = BOOT_SEED,
                         alpha: float = 0.05) -> tuple[float, float, float, float, int]:
    values = np.asarray(values, dtype=np.float64)
    group = np.asarray(group)
    inv, b = _block_index(blocks)
    one = group == 1
    if b < 2 or not one.any() or one.all():
        return _NAN, _NAN, _NAN, _NAN, b
    parts = []
    for mask in (one, ~one):
        parts.append((np.bincount(inv[mask], weights=values[mask], minlength=b),
                      np.bincount(inv[mask], minlength=b).astype(np.float64)))
    idx = _draws(b, n_boot, seed)
    s1, n1 = parts[0][0][idx].sum(axis=1), parts[0][1][idx].sum(axis=1)
    s0, n0 = parts[1][0][idx].sum(axis=1), parts[1][1][idx].sum(axis=1)
    ok = (n1 > 0) & (n0 > 0)
    if int(ok.sum()) < MIN_VALID_DRAWS:
        return _NAN, _NAN, _NAN, _NAN, b
    stat = s1[ok] / n1[ok] - s0[ok] / n0[ok]
    diff = float(values[one].mean() - values[~one].mean())
    lo, hi, p = _summary(stat, alpha)
    return diff, lo, hi, p, b


def block_bootstrap_slope(x: np.ndarray, y: np.ndarray, blocks: np.ndarray, *,
                          n_boot: int = N_BOOT, seed: int = BOOT_SEED,
                          alpha: float = 0.05) -> tuple[float, float, float, float, int]:
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    inv, b = _block_index(blocks)
    if b < 2 or len(x) == 0 or np.all(x == x[0]):
        return _NAN, _NAN, _NAN, _NAN, b
    sums = [np.bincount(inv, weights=w, minlength=b) for w in (np.ones_like(x), x, y, x * y, x * x)]
    idx = _draws(b, n_boot, seed)
    n, sx, sy, sxy, sxx = (s[idx].sum(axis=1) for s in sums)
    den = n * sxx - sx * sx
    ok = den > 1e-9
    if int(ok.sum()) < MIN_VALID_DRAWS:
        return _NAN, _NAN, _NAN, _NAN, b
    stat = (n[ok] * sxy[ok] - sx[ok] * sy[ok]) / den[ok]
    dx = x - x.mean()
    slope = float(np.sum(dx * (y - y.mean())) / np.sum(dx * dx))
    lo, hi, p = _summary(stat, alpha)
    return slope, lo, hi, p, b


def bh_fdr(p: Sequence[float | None], q: float = FDR_Q) -> list[bool | None]:
    known = sorted((float(v), i) for i, v in enumerate(p) if v is not None)
    m = len(known)
    cut = 0
    for rank, (v, _i) in enumerate(known, start=1):
        if v <= q * rank / m + 1e-15:
            cut = rank
    out: list[bool | None] = [None if v is None else False for v in p]
    for _v, i in known[:cut]:
        out[i] = True
    return out


@dataclass(frozen=True)
class CellStats:
    n: int
    wins: int | None
    losses: int | None
    zeros: int | None
    win_rate: float | None
    win_lo: float | None
    win_hi: float | None
    avg_win_r: float | None
    avg_loss_r: float | None
    breakeven: float | None
    exp_r: float | None
    exp_r_lo_w: float | None
    exp_r_hi_w: float | None
    n_weeks: int
    exp_r_lo_d: float | None
    exp_r_hi_d: float | None
    n_days: int
    exp_pips: float | None
    pf: float | None
    max_dd_r: float | None
    max_losing_streak: int | None
    trades_per_week: float | None
    flag: Literal["OK", "REF", "INSUFFICIENT"]


def _num(v: float) -> float | None:
    return float(v) if math.isfinite(v) else None


def cell_stats(r: np.ndarray, pips: np.ndarray, t: np.ndarray, week: np.ndarray, day: np.ndarray,
               *, weeks_in_split: float) -> CellStats:
    seq = np.argsort(np.asarray(t), kind="stable")
    r = np.asarray(r, dtype=np.float64)[seq]
    pips = np.asarray(pips, dtype=np.float64)[seq]
    week = np.asarray(week)[seq]
    day = np.asarray(day)[seq]
    n = len(r)
    n_weeks = len(np.unique(week))
    n_days = len(np.unique(day))
    if n < MIN_CELL:
        return CellStats(n, None, None, None, None, None, None, None, None, None, None, None,
                         None, n_weeks, None, None, n_days, None, None, None, None, None,
                         "INSUFFICIENT")
    wins = int(np.sum(r > 0))
    losses = int(np.sum(r < 0))
    win_lo, win_hi = wilson_ci(wins, n)
    avg_win = float(r[r > 0].mean()) if wins else None
    avg_loss = float(-r[r < 0].mean()) if losses else None
    lo_w, hi_w, _ = block_bootstrap_mean_ci(r, week)
    lo_d, hi_d, _ = block_bootstrap_mean_ci(r, day)
    return CellStats(
        n, wins, losses, n - wins - losses, wins / n, win_lo, win_hi, avg_win, avg_loss,
        breakeven_win_rate(avg_win, avg_loss), float(r.mean()), _num(lo_w), _num(hi_w), n_weeks,
        _num(lo_d), _num(hi_d), n_days, float(pips.mean()), profit_factor(r), max_drawdown_r(r),
        longest_losing_streak(r), n / weeks_in_split if weeks_in_split else None,
        "REF" if n < REF_CELL else "OK")
