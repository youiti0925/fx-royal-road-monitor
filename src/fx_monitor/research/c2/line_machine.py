"""線の状態機械 (CYCLE2_PLAN 2.4)。水準の step_object をそのまま呼ぶ [C2-17]。

足ごとに入れ物の Level の価格を「その足の線の価格」に差し替える。
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass

import numpy as np

from fx_monitor.research.c2 import params_c2 as P2
from fx_monitor.research.c2.lines import Line, owner_lines_at, p3_lines_at, placebo_twin
from fx_monitor.research.c2.profiles import Profile
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.level_objects import (
    LevelObject,
    is_terminal,
    new_object,
    step_object,
)
from fx_monitor.structure.level_sets import Level


@dataclass
class LineObject:
    line: Line
    obj: LevelObject  # 入れ物。obj.level.price は毎足書き換える
    gen: int  # 作り直しの回数

    @property
    def object_id(self) -> str:
        return f"{self.line.line_id}#g{self.gen}"


@dataclass(frozen=True)
class LineEvent:
    lo_id: str
    line: Line
    kind: str
    side: str
    stop: float
    price_k: float
    attrs: tuple[tuple[str, object], ...]


def carrier_level(line: Line, k: int, t_close_k: int) -> Level:
    side = "res" if line.kind == "HIGH" else "sup"
    return Level(price=line.price_at(k), level_type=f"tl_{line.gen.lower()}_{side}",
                 family="SW_HTF",  # 表を引くためだけの値。属性は step_line で書き換える
                 source=line.source, rep=0, valid_from_t=t_close_k, anchor_key=line.line_id)


def new_line_object(line: Line, gen: int, k: int, c_k: float, atr_k: float, pip: float,
                    t_close_k: int) -> LineObject:
    obj = new_object(carrier_level(line, k, t_close_k), gen, k, c_k, atr_k, pip)
    return LineObject(line, obj, gen)


def step_line(lo: LineObject, o, h, l, c, atr, k: int, pip: float) -> list[LineEvent]:
    line = lo.line
    price = line.price_at(k)
    lo.obj.level = dataclasses.replace(lo.obj.level, price=price)
    out: list[LineEvent] = []
    for ev in step_object(lo.obj, o, h, l, c, atr, k, pip):
        attrs = dict(ev.attrs)
        attrs.update({
            "t_family": "TL_" + line.gen,
            "t_level_type": lo.obj.level.level_type,
            "t_origin": "LINE",
            "ln_gen": line.gen,
            "ln_slope_atr": line.slope / float(atr[k]),
            "ln_slope_with": (None if line.slope == 0
                              else int((line.slope > 0) == (ev.side == "LONG"))),
            "ln_touches": line.n_touches,
            "ln_body_viol": line.body_viol,
            "ln_body_viol0": int(line.body_viol == 0),
            "ln_duration": line.i1 - line.i0,
            "ln_age_bars": k - line.i0,
            "ln_since_anchor": k - line.i1,
        })
        out.append(LineEvent(lo.object_id, line, "L" + ev.kind, ev.side, ev.stop, price,
                             tuple(sorted(attrs.items()))))
    return out


def line_expired(lo: LineObject, k: int) -> bool:
    line = lo.line
    ext = max(P2.LINE_EXT_MIN, min(P2.LINE_EXT_MAX, (line.i1 - line.i0) // 2))
    last = max(line.i1, line.created_k, lo.obj.last_touch_k or 0)
    return lo.obj.state == "INTACT" and k - last > ext


class LineBook:
    """1 つの時間足の線を、足を 0 から 1 本ずつ進めながら持つ。"""

    def __init__(self, ctx: ResearchContext, profile: Profile, tf: str) -> None:
        self.ctx = ctx
        self.profile = profile
        self.tf = tf
        data = ctx.store.tfs[tf]
        self.data = data
        self._o = data.bars.o.tolist()
        self._h = data.bars.h.tolist()
        self._l = data.bars.l.tolist()
        self._c = data.bars.c.tolist()
        self._atr = data.atr.tolist()
        self._t_close = data.bars.t_close.tolist()
        self.objects: dict[str, LineObject] = {}
        self.seen: set[str] = set()
        self.slope_pool: dict[str, list[float]] = {g: [] for g in P2.LINE_GENS}
        self.created: list[Line] = []  # 作った順の全部の線
        self.live: list[tuple[Line, ...]] = []
        self.events: list[list[LineEvent]] = []

    def _new_pivot(self, k: int) -> bool:
        ws = self.data.waves
        if ws is None:
            return False
        conf = ws.conf_by_level[P2.P3_LEVEL]
        return int(np.searchsorted(conf, k, side="right")) > int(
            np.searchsorted(conf, k - 1, side="right"))

    def _add(self, line: Line, k: int) -> None:
        self.created.append(line)
        self.objects[line.line_id] = new_line_object(
            line, 0, k, self._c[k], self._atr[k], self.ctx.pip, self._t_close[k])

    def step(self, k: int) -> list[LineEvent]:
        if k != len(self.live):
            raise ValueError("足は 0 から順に 1 本ずつ進めます")
        a = self._atr[k]
        if not a > 0:
            self.live.append(self.live[-1] if self.live else ())
            self.events.append([])
            return []
        pip = self.ctx.pip
        events: list[LineEvent] = []

        # 1. 既にある対象を進める
        for lo in self.objects.values():
            events.extend(step_line(lo, self._o, self._h, self._l, self._c, self._atr, k, pip))
        # 2. 終端は作り直すか消す。期限切れは消す
        for key, lo in list(self.objects.items()):
            if is_terminal(lo.obj):
                if lo.gen >= P2.LINE_MAX_GEN:
                    del self.objects[key]
                    continue
                lo = self.objects[key] = new_line_object(
                    lo.line, lo.gen + 1, k, self._c[k], a, pip, self._t_close[k])
            if line_expired(lo, k):
                del self.objects[key]
        # 3. 新しい線とそのプラセボ
        bars = self.data.bars
        found = owner_lines_at(bars, self.tf, k, pip, a)
        if self._new_pivot(k):
            found += p3_lines_at(self.data.waves, bars, self.data.atr, self.tf, k, pip)
        for line in found:
            if line.line_id in self.seen:
                continue
            self.seen.add(line.line_id)
            self._add(line, k)
            pool = self.slope_pool[line.gen]
            self._add(placebo_twin(line, pool, self._c[k], a, bars.o, bars.c, pip), k)
            pool.append(line.slope)  # プラセボを作った後に足す
        # 4. 上限
        groups: dict[tuple[str, str, str], list[Line]] = {}
        for lo in self.objects.values():
            ln = lo.line
            groups.setdefault((ln.source, ln.gen, ln.kind), []).append(ln)
        for members in groups.values():
            extra = len(members) - P2.LINE_MAX_LIVE
            if extra > 0:
                for ln in sorted(members, key=lambda x: (x.created_k, x.line_id))[:extra]:
                    del self.objects[ln.line_id]
        # 5. 記録
        self.live.append(tuple(lo.line for lo in self.objects.values()))
        events.sort(key=lambda e: (e.line.source != "REAL", P2.LINE_KINDS.index(e.kind), e.side,
                                   e.lo_id))
        self.events.append(events)
        return events


def last_bar(ctx: ResearchContext, profile: Profile, tf: str) -> int:
    """土台の最後の足の終値までに完成した、最後の足の番号。無ければ -1。"""
    base = ctx.store.tfs[profile.base_tf].bars
    last = ctx.store.asof_index(tf, int(base.t_close[-1]))
    return -1 if last is None else last


def get_line_book(ctx: ResearchContext, profile: Profile, tf: str) -> LineBook:
    """足 0 から最後まで 1 回だけ回して ctx.cache に置く。"""
    key = ("c2", "linebook", tf)
    book = ctx.cache.get(key)
    if book is None:
        book = LineBook(ctx, profile, tf)
        for k in range(last_bar(ctx, profile, tf) + 1):
            book.step(k)
        ctx.cache[key] = book
    return book
