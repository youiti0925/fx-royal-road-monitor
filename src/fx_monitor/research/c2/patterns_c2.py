"""ダブル・トリプル・三尊とネックラインの終値抜け (CYCLE2_PLAN 2.6)。

旧アプリ (src/fx/patterns.py) の条件を移植し、確定した波のピボットと時間足の ATR を使う。
底系は天井系の鏡写し (価格の符号を反転して同じ式を通す)。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np

from fx_monitor.research import params as P
from fx_monitor.research.c2 import params_c2 as P2
from fx_monitor.research.c2.divergence import div_at
from fx_monitor.research.c2.line_machine import last_bar
from fx_monitor.research.c2.lines import tol_c
from fx_monitor.research.c2.profiles import Profile
from fx_monitor.research.context import ResearchContext
from fx_monitor.structure.waves import WavePivot, wave_pivots_asof

PN_TYPES: tuple[str, ...] = ("HS", "IHS", "TRIPLE_TOP", "TRIPLE_BOTTOM", "DOUBLE_TOP",
                             "DOUBLE_BOTTOM")  # 優先順


@dataclass(frozen=True)
class PatternObject:
    pn_id: str
    pn_type: str
    side: str  # 天井系 "SHORT"、底系 "LONG"
    ext_i: tuple[int, ...]
    extreme: float
    neckline: float
    conf_k: int
    peak_diff_atr: float


@dataclass(frozen=True)
class PatternEvent:
    obj: PatternObject
    k: int
    stop: float
    attrs: tuple[tuple[str, object], ...]


def _one_side(peaks: Sequence[WavePivot], valleys: Sequence[WavePivot], atr_k: float,
              sign: float) -> tuple[str, list[WavePivot], float] | None:
    """天井系の式 (sign=+1)。底系は sign=-1。優先順で最初の 1 つ。"""
    def between(a: WavePivot, b: WavePivot) -> list[WavePivot]:
        return [v for v in valleys if a.i < v.i < b.i]

    if len(peaks) >= 3:
        h1, h2, h3 = peaks[-3:]
        vs = between(h1, h3)
        if len(vs) >= 2:
            p1, p2, p3 = (sign * h.price for h in (h1, h2, h3))
            neck = sign * min(sign * v.price for v in vs)
            if (p2 > max(p1, p3) + P2.PN_HEAD_MIN_ATR * atr_k
                    and abs(p1 - p3) <= P2.PN_TOL_TRIPLE_ATR * atr_k):
                return "HS", [h1, h2, h3], neck
            if max(p1, p2, p3) - min(p1, p2, p3) <= P2.PN_TOL_TRIPLE_ATR * atr_k:
                return "TRIPLE", [h1, h2, h3], neck
    if len(peaks) >= 2:
        h1, h2 = peaks[-2:]
        vs = between(h1, h2)
        if vs and abs(h1.price - h2.price) <= P2.PN_TOL_DOUBLE_ATR * atr_k:
            return "DOUBLE", [h1, h2], vs[-1].price
    return None


_NAMES = {(1.0, "HS"): "HS", (1.0, "TRIPLE"): "TRIPLE_TOP", (1.0, "DOUBLE"): "DOUBLE_TOP",
          (-1.0, "HS"): "IHS", (-1.0, "TRIPLE"): "TRIPLE_BOTTOM",
          (-1.0, "DOUBLE"): "DOUBLE_BOTTOM"}


def detect_patterns(highs: Sequence[WavePivot], lows: Sequence[WavePivot], atr_k: float,
                    conf_k: int) -> list[PatternObject]:
    """highs / lows は確定済みで i の昇順。天井系と底系は別々に、それぞれ最大 1 つ。"""
    out: list[PatternObject] = []
    for sign, side, peaks, valleys in ((1.0, "SHORT", highs, lows), (-1.0, "LONG", lows, highs)):
        hit = _one_side(peaks, valleys, atr_k, sign)
        if hit is None:
            continue
        shape, pts, neck = hit
        pn_type = _NAMES[(sign, shape)]
        prices = [p.price for p in pts]
        out.append(PatternObject(
            f"{pn_type}|{pts[0].i}|{pts[-1].i}", pn_type, side, tuple(p.i for p in pts),
            float(sign * max(sign * x for x in prices)), float(neck), conf_k,
            (max(prices) - min(prices)) / atr_k))
    return out


class PatternBook:
    """1 つの時間足の型を、足を 0 から 1 本ずつ進めながら持つ。"""

    def __init__(self, ctx: ResearchContext, profile: Profile, tf: str) -> None:
        self.ctx = ctx
        self.tf = tf
        data = ctx.store.tfs[tf]
        self.data = data
        self._c = data.bars.c.tolist()
        self._atr = data.atr.tolist()
        self.pending: dict[str, tuple[PatternObject, int]] = {}  # pn_id -> (型, late)
        self.seen: set[str] = set()
        self.active: list[tuple[PatternObject, ...]] = []
        self.events: list[list[PatternEvent]] = []

    def _detect(self, k: int, a: float) -> None:
        ws = self.data.waves
        if ws is None:
            return
        conf = ws.conf_by_level[P2.PN_LEVEL]
        if not (np.searchsorted(conf, k, side="right")
                > np.searchsorted(conf, k - 1, side="right")):
            return
        piv = [p for p in wave_pivots_asof(ws, k, P2.PN_LEVEL) if not p.warmup]
        highs = [p for p in piv if p.kind == "H"]
        lows = [p for p in piv if p.kind == "L"]
        for obj in detect_patterns(highs, lows, a, k):
            if obj.pn_id in self.seen:
                continue
            self.seen.add(obj.pn_id)
            s = 1.0 if obj.side == "SHORT" else -1.0
            late = any(s * self._c[j] < s * obj.neckline for j in range(obj.ext_i[-1] + 1, k))
            self.pending[obj.pn_id] = (obj, int(late))

    def _event(self, obj: PatternObject, late: int, k: int, a: float) -> PatternEvent:
        s = 1.0 if obj.side == "SHORT" else -1.0
        c = self._c[k]
        div = None
        if self.data.waves is not None:
            div = div_at(self.data.waves, self.ctx.ind[self.tf].rsi14, k)
        thr = max(P.THR_ATR * a, tol_c(a, self.ctx.pip))
        attrs = {
            "pn_type": obj.pn_type,
            "pn_late": late,
            "pn_height_atr": s * (obj.extreme - obj.neckline) / a,
            "pn_width_bars": obj.ext_i[-1] - obj.ext_i[0],
            "pn_peak_diff_atr": obj.peak_diff_atr,
            "pn_since_conf": k - obj.conf_k,
            "pn_rsi_div": None if div is None else int(div in (obj.side, "BOTH")),
            "pn_break_thr": int(s * c < s * obj.neckline - thr),
        }
        stop = obj.extreme + s * P.STOP_BUF_ATR * a
        return PatternEvent(obj, k, float(stop), tuple(sorted(attrs.items())))

    def step(self, k: int) -> list[PatternEvent]:
        if k != len(self.active):
            raise ValueError("足は 0 から順に 1 本ずつ進めます")
        a = self._atr[k]
        events: list[PatternEvent] = []
        if a > 0:
            self._detect(k, a)
            c = self._c[k]
            for pn_id, (obj, late) in list(self.pending.items()):
                s = 1.0 if obj.side == "SHORT" else -1.0
                if s * c > s * obj.extreme + P.FAIL_ATR * a:  # FAILED
                    del self.pending[pn_id]
                elif k - obj.conf_k > P2.PN_WAIT_BARS:  # EXPIRED
                    del self.pending[pn_id]
                elif s * c < s * obj.neckline:  # 終値で越えた。1 つの型で 1 回だけ
                    events.append(self._event(obj, late, k, a))
                    del self.pending[pn_id]
        events.sort(key=lambda e: (PN_TYPES.index(e.obj.pn_type), e.obj.pn_id))
        self.active.append(tuple(obj for obj, _ in self.pending.values()))
        self.events.append(events)
        return events


def get_pattern_book(ctx: ResearchContext, profile: Profile, tf: str) -> PatternBook:
    key = ("c2", "patternbook", tf)
    book = ctx.cache.get(key)
    if book is None:
        book = PatternBook(ctx, profile, tf)
        for k in range(last_bar(ctx, profile, tf) + 1):
            book.step(k)
        ctx.cache[key] = book
    return book
