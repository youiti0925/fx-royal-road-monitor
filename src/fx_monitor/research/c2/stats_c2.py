"""第 2 周の統計 (CYCLE2_PLAN 1.5)。2 種類のブロックの区間、MDE、向きで層に分けた差。"""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist
from typing import Mapping, Sequence

import numpy as np

from fx_monitor.research import stats

MIN_CELL: int = 30
REF_CELL: int = 100
FDR_Q: float = 0.10
N_BOOT: int = 5000
BOOT_SEED: int = 20261223  # 第 2 周の seed
POWER: float = 0.80
BASELINE_SEEDS: int = 2000
POOL_MIN_MEDIAN: int = 20
MAX_CANDIDATES: int = 3
CONC_SHARE: float = 0.50
_Z95 = 1.959964
_SIDES = ("LONG", "SHORT")


def _num(v: float | None) -> float | None:
    return float(v) if v is not None and math.isfinite(v) else None


@dataclass(frozen=True)
class Cell2:
    n: int
    wins: int | None
    win_rate: float | None
    win_lo: float | None
    win_hi: float | None
    breakeven: float | None
    exp_r: float | None
    lo_a: float | None
    hi_a: float | None
    n_blocks_a: int | None
    lo_b: float | None
    hi_b: float | None
    n_blocks_b: int | None
    exp_pips: float | None
    flag: str  # "OK" | "REF" | "INSUFFICIENT"


def cell2(r: np.ndarray, pips: np.ndarray, blocks_a: np.ndarray, blocks_b: np.ndarray, *,
          n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> Cell2:
    r = np.asarray(r, dtype=np.float64)
    n = len(r)
    if n < MIN_CELL:
        return Cell2(n, *([None] * 13), "INSUFFICIENT")
    wins = int(np.sum(r > 0))
    win_lo, win_hi = stats.wilson_ci(wins, n)
    avg_win = float(r[r > 0].mean()) if wins else None
    avg_loss = float(-r[r < 0].mean()) if np.any(r < 0) else None
    lo_a, hi_a, na = stats.block_bootstrap_mean_ci(r, blocks_a, n_boot=n_boot, seed=seed)
    lo_b, hi_b, nb = stats.block_bootstrap_mean_ci(r, blocks_b, n_boot=n_boot, seed=seed + 1)
    return Cell2(n, wins, wins / n, win_lo, win_hi,
                 stats.breakeven_win_rate(avg_win, avg_loss), float(r.mean()), _num(lo_a),
                 _num(hi_a), na, _num(lo_b), _num(hi_b), nb, float(np.mean(pips)),
                 "REF" if n < REF_CELL else "OK")


def diff2(values: np.ndarray, group: np.ndarray, blocks_a: np.ndarray, blocks_b: np.ndarray, *,
          n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict:
    values = np.asarray(values, dtype=np.float64)
    group = np.asarray(group)
    one, zero = group == 1, group == 0
    use = one | zero
    n1, n0 = int(one.sum()), int(zero.sum())
    out: dict = dict.fromkeys(("diff", "lo_a", "hi_a", "p_a", "lo_b", "hi_b", "p_b"))
    out.update(n1=n1, n0=n0)
    if n1 and n0:
        out["diff"] = float(values[one].mean() - values[zero].mean())
    if n1 < MIN_CELL or n0 < MIN_CELL:
        return out
    for tag, blocks, s in (("a", blocks_a, seed), ("b", blocks_b, seed + 1)):
        _d, lo, hi, p, _b = stats.block_bootstrap_diff(
            values[use], group[use], np.asarray(blocks)[use], n_boot=n_boot, seed=s)
        out[f"lo_{tag}"], out[f"hi_{tag}"], out[f"p_{tag}"] = _num(lo), _num(hi), _num(p)
    return out


def gate_both(lo_a: float | None, lo_b: float | None) -> bool:
    return lo_a is not None and lo_b is not None and lo_a > 0 and lo_b > 0


def norm_ppf(p: float) -> float:
    return NormalDist().inv_cdf(p)


def se_from_interval(lo: float | None, hi: float | None) -> float | None:
    if lo is None or hi is None:
        return None
    return (hi - lo) / (2 * _Z95)


def mde(se: float, alpha: float, power: float = POWER) -> float:
    return (norm_ppf(1 - alpha / 2) + norm_ppf(power)) * se


def family_mde(intervals: Sequence[tuple[float | None, float | None]], *,
               q: float = FDR_Q) -> dict | None:
    ses = [se for se in (se_from_interval(lo, hi) for lo, hi in intervals) if se is not None]
    m = len(ses)
    if m == 0:
        return None
    alpha = q / m
    values = [mde(se, alpha) for se in ses]
    return {"m": m, "alpha": alpha, "mde_min": float(min(values)),
            "mde_median": float(np.median(values))}


def _lift_interval(r: np.ndarray, flag: np.ndarray, side: np.ndarray, blocks: np.ndarray,
                   sides: Sequence[str], n_boot: int,
                   seed: int) -> tuple[float | None, float | None, float | None]:
    """ブロックを復元抽出して、層に分けた差を計算し直す。"""
    uniq, inv = np.unique(np.asarray(blocks), return_inverse=True)
    inv = inv.reshape(-1)
    b = len(uniq)
    if b < 2:
        return None, None, None
    idx = np.random.default_rng(seed).integers(0, b, size=(n_boot, b))
    total = np.zeros(n_boot)
    weight = np.zeros(n_boot)
    ok = np.ones(n_boot, dtype=bool)
    for s in sides:
        means, n_side = [], 0.0
        for f in (1, 0):
            m = (side == s) & (flag == f)
            sums = np.bincount(inv[m], weights=r[m], minlength=b)[idx].sum(axis=1)
            counts = np.bincount(inv[m], minlength=b).astype(np.float64)[idx].sum(axis=1)
            ok &= counts > 0
            means.append(sums / np.maximum(counts, 1.0))
            n_side = n_side + counts
        total += n_side * (means[0] - means[1])
        weight += n_side
    if int(ok.sum()) < stats.MIN_VALID_DRAWS:
        return None, None, None
    lo, hi, p = stats._summary(total[ok] / weight[ok], 0.05)
    return lo, hi, p


def stratified_lift(r: np.ndarray, flag: np.ndarray, side: np.ndarray, blocks_a: np.ndarray,
                    blocks_b: np.ndarray, *, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict:
    """向きで層に分けた「成立 - 不成立」。flag が 1 でも 0 でもない行は数えない。"""
    r = np.asarray(r, dtype=np.float64)
    flag = np.asarray(flag)
    side = np.asarray(side)
    lifts: dict[str, float | None] = {}
    n_side: dict[str, int] = {}
    for s in _SIDES:
        one = r[(side == s) & (flag == 1)]
        zero = r[(side == s) & (flag == 0)]
        n_side[s] = len(one) + len(zero)
        enough = len(one) >= MIN_CELL and len(zero) >= MIN_CELL
        lifts[s] = float(one.mean() - zero.mean()) if enough else None
    used = [s for s in _SIDES if lifts[s] is not None]
    out: dict = dict.fromkeys(("lift", "lo_a", "hi_a", "p_a", "lo_b", "hi_b", "sign_agree",
                               "single_side"))
    out.update(lift_long=lifts["LONG"], lift_short=lifts["SHORT"], n_long=n_side["LONG"],
               n_short=n_side["SHORT"])
    if not used:
        return out
    total = sum(n_side[s] for s in used)
    out["lift"] = float(sum(n_side[s] * lifts[s] for s in used) / total)
    out["single_side"] = int(len(used) == 1)
    if len(used) == 2:
        out["sign_agree"] = int(np.sign(lifts["LONG"]) == np.sign(lifts["SHORT"]))
    out["lo_a"], out["hi_a"], out["p_a"] = _lift_interval(r, flag, side, blocks_a, used, n_boot,
                                                          seed)
    out["lo_b"], out["hi_b"], _p = _lift_interval(r, flag, side, blocks_b, used, n_boot, seed + 1)
    return out


def sort_lifts(rows: Sequence[Mapping]) -> list[Mapping]:
    """区間 (ブロック A) の下限の降順。None は最後。同点は name の昇順。"""
    return sorted(rows, key=lambda x: (x.get("lo_a") is None,
                                       -(x.get("lo_a") or 0.0), str(x.get("name", ""))))
