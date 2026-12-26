"""偏りの警告 (CYCLE2_PLAN 3.6)。1 つの区画が合計の半分を超えたら知らせる。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np

from fx_monitor.research.c2.stats_c2 import CONC_SHARE


@dataclass(frozen=True)
class ConcWarning:
    axis: str  # "block_a" | "block_b" | "session"
    bucket: str
    share: float
    kind: str  # "PNL" | "COUNT"


def concentration(r: np.ndarray, axes: Mapping[str, np.ndarray], *,
                  threshold: float = CONC_SHARE) -> list[ConcWarning]:
    r = np.asarray(r, dtype=np.float64)
    n = len(r)
    if n == 0:
        return []
    total = abs(float(r.sum()))
    out: list[ConcWarning] = []
    for axis, labels in axes.items():
        uniq, inv = np.unique(np.asarray(labels).astype(str), return_inverse=True)
        inv = inv.reshape(-1)
        sums = np.bincount(inv, weights=r, minlength=len(uniq))
        counts = np.bincount(inv, minlength=len(uniq))
        for bucket, s, c in zip(uniq.tolist(), sums.tolist(), counts.tolist()):
            if total > 1e-12 and abs(s) / total > threshold:
                out.append(ConcWarning(axis, bucket, abs(s) / total, "PNL"))
            if c / n > threshold:
                out.append(ConcWarning(axis, bucket, c / n, "COUNT"))
    return out
