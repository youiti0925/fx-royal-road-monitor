"""Skeleton = confirmed pivots of fx_monitor.structure.waves at one level, plus wrappers."""
from dataclasses import dataclass

import numpy as np

import w2data  # noqa: F401  (sys.path)
from fx_monitor.market.bars import BarArray
from fx_monitor.structure import waves

LEVELS = (0, 1, 2)  # 1.5 / 3 / 6 ATR


@dataclass(frozen=True)
class Pivot:  # confirmed only
    i: int
    ts: int
    price: float
    kind: str
    level: int
    conf_i: int


@dataclass(frozen=True)
class Skeleton:
    pair: str
    tf: str
    asof_i: int
    level: int
    pivots: tuple
    tip: tuple | None  # provisional; never used as a pattern part
    atr: float


def compute(b):
    n = len(b)
    ba = BarArray(b.tf, b.t, b.t + w2data.TF_SEC[b.tf], b.o, b.h, b.l, b.c, b.n_src)
    return waves.compute_waves(ba, b.pip, waves.C1_WAVE_PARAMS) if n else None


def pivot_seq(ws, level):
    """All confirmed pivots of a level in confirmation order (each is usable from conf_i on)."""
    return [Pivot(p.i, p.t, p.price, p.kind, level, p.conf[level]) for p in ws.by_level[level]]


def asof(ws, b, t, level):
    piv = tuple(p for p in pivot_seq(ws, level) if p.conf_i <= t)
    tip = waves.provisional_tip(ws, t, level)
    return Skeleton(b.pair, b.tf, t, level, piv, None if tip is None else (tip.i, tip.price, tip.kind),
                    float(ws.atr_w[t]))
