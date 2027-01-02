"""水平の水準の状態機械 (計画 3.3)。

式は SUP (価格が水準の上) の向きで書き、RES は価格の符号を反転して同じ式を通す。
足 k の判定は足 0..k だけを読む。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from fx_monitor.research import params as P
from fx_monitor.research.context import ResearchContext
from fx_monitor.structure.candles import confirm_kind
from fx_monitor.structure.level_sets import ORIGIN, Level, level_key, levels_asof

State = Literal["INTACT", "BROKEN", "RETESTING", "CONFIRMED", "FAILED", "EXPIRED"]
_TERMINAL = ("CONFIRMED", "FAILED", "EXPIRED")


@dataclass
class LevelObject:
    level: Level
    key: str
    gen: int
    created_k: int
    tol: float
    side: Literal["SUP", "RES"]
    state: State = "INTACT"
    last_touch_k: int | None = None
    touch_events: int = 0
    b1_k: int | None = None
    t3_done: bool = False
    break_k: int | None = None
    first_retest_k: int | None = None
    last_retest_k: int | None = None
    retest_events: int = 0

    @property
    def object_id(self) -> str:
        return f"{self.key}#g{self.gen}"


@dataclass(frozen=True)
class ObjEvent:
    kind: str
    side: Literal["LONG", "SHORT"]
    stop: float  # チャート上の価格
    attrs: tuple[tuple[str, object], ...]


def new_object(level: Level, gen: int, k: int, c_k: float, atr_k: float,
               pip: float) -> LevelObject:
    tol = max(P.TOL_MIN_PIPS * pip, P.TOL_ATR * float(atr_k))
    side = "SUP" if c_k >= level.price else "RES"
    return LevelObject(level, level_key(level), gen, k, tol, side)


def is_terminal(obj: LevelObject) -> bool:
    return obj.state in _TERMINAL


def classify_bar(obj: LevelObject, o: float, h: float, l: float, c: float,
                 atr_k: float) -> tuple[bool, bool]:
    """(タッチ足か, ブレイク足か)。"""
    if obj.side == "SUP":
        s, low = 1.0, l
    else:
        s, low = -1.0, -h
    price = s * obj.level.price
    oo, cc = s * o, s * c
    thr = max(P.THR_ATR * atr_k, obj.tol)
    break_bar = cc < price - thr
    touch_bar = (abs(low - price) <= obj.tol and min(oo, cc) >= price - obj.tol
                 and not break_bar)
    return bool(touch_bar), bool(break_bar)


def _event(obj: LevelObject, kind: str, side: str, stop: float, k: int, o, h, l, c,
           confirm: str | None = None) -> ObjEvent:
    body50 = None
    if kind in ("B2_BREAK", "T2_BREAK_CONFIRM", "T1_BREAK_RETEST"):
        b = obj.break_k
        rng = float(h[b]) - float(l[b])
        body50 = int(rng > 0 and abs(float(c[b]) - float(o[b])) >= 0.5 * rng)
    attrs = {
        "t_family": obj.level.family,
        "t_level_type": obj.level.level_type,
        "t_origin": ORIGIN[obj.level.family],
        "t_source": obj.level.source,
        "t_obj_gen": obj.gen,
        "t_obj_age_bars": k - obj.created_k,
        "t_touch_events": obj.touch_events,
        "t_touches3": int(obj.touch_events >= 3),
        "t_confirm_kind": confirm,
        "t_break_body50": body50,
        "t_retest_events": obj.retest_events if kind == "T1_BREAK_RETEST" else None,
    }
    return ObjEvent(kind, side, float(stop), tuple(sorted(attrs.items())))


def step_object(obj: LevelObject, o, h, l, c, atr, k: int, pip: float) -> list[ObjEvent]:
    if k <= obj.created_k or obj.state in _TERMINAL:
        return []
    a = float(atr[k])
    if not a > 0:  # NaN もここで落ちる
        return []
    sup = obj.side == "SUP"
    s = 1.0 if sup else -1.0
    up, down = ("UP", "DOWN") if sup else ("DOWN", "UP")
    long_, short_ = ("LONG", "SHORT") if sup else ("SHORT", "LONG")

    def low(i: int) -> float:
        return float(l[i]) if sup else -float(h[i])

    def high(i: int) -> float:
        return float(h[i]) if sup else -float(l[i])

    price = s * obj.level.price
    cc = s * float(c[k])
    buf = P.STOP_BUF_ATR * a
    touch_bar, break_bar = classify_bar(obj, float(o[k]), float(h[k]), float(l[k]),
                                        float(c[k]), a)
    events: list[ObjEvent] = []

    if obj.state == "INTACT":
        if break_bar:
            obj.state = "BROKEN"
            obj.break_k = k
            stop = s * (max(price, high(k)) + buf)
            events.append(_event(obj, "B2_BREAK", short_, stop, k, o, h, l, c))
            return events
        if touch_bar:
            if obj.last_touch_k is None or k - obj.last_touch_k > P.TOUCH_GAP_BARS:
                obj.touch_events += 1
                obj.b1_k = k
                obj.t3_done = False
                stop = s * (min(price, low(k)) - buf)
                events.append(_event(obj, "B1_TOUCH", long_, stop, k, o, h, l, c))
            obj.last_touch_k = k
        if obj.b1_k is not None and not obj.t3_done and k - obj.b1_k <= P.REJECT_WAIT_BARS:
            ck = confirm_kind(o, h, l, c, k, a, up, pip)
            if ck != "NONE":
                obj.t3_done = True
                stop = s * (min(price, min(low(i) for i in range(obj.b1_k, k + 1))) - buf)
                events.append(_event(obj, "T3_REJECTION", long_, stop, k, o, h, l, c, ck))
        return events

    # BROKEN / RETESTING (k > break_k)
    thr = max(P.THR_ATR * a, obj.tol)
    b = obj.break_k
    if cc > price + P.FAIL_ATR * a:
        obj.state = "FAILED"
        return events
    if obj.state == "BROKEN" and k == b + 1 and cc < s * float(c[b]) and cc < price - thr:
        stop = s * (max(price, high(b), high(k)) + buf)
        events.append(_event(obj, "T2_BREAK_CONFIRM", short_, stop, k, o, h, l, c))
    if high(k) >= price - obj.tol:
        if obj.last_retest_k is None or k - obj.last_retest_k > P.TOUCH_GAP_BARS:
            obj.retest_events += 1
        obj.last_retest_k = k
        if obj.state == "BROKEN":
            obj.state = "RETESTING"
            obj.first_retest_k = k
    first = obj.first_retest_k
    if (obj.retest_events > P.MAX_RETEST_EVENTS
            or (first is None and k - b > P.RETEST_WAIT_BARS)
            or (first is not None and k - first > P.CONFIRM_WAIT_BARS)):
        obj.state = "EXPIRED"
        return events
    if obj.state == "RETESTING" and cc < price:
        ck = confirm_kind(o, h, l, c, k, a, down, pip)
        if ck != "NONE":
            obj.state = "CONFIRMED"
            stop = s * (max(price, max(high(i) for i in range(first, k + 1))) + buf)
            events.append(_event(obj, "T1_BREAK_RETEST", short_, stop, k, o, h, l, c, ck))
    return events


_RANK = {f: n for n, f in enumerate(P.FAMILY_RANK)}


class LevelBook:
    """1 つの時間足の水準の対象を、足を 1 本ずつ進めながら持つ。"""

    def __init__(self, ctx: ResearchContext, tf: str) -> None:
        self.ctx = ctx
        self.tf = tf
        data = ctx.store.tfs[tf]
        self._o = data.bars.o.tolist()
        self._h = data.bars.h.tolist()
        self._l = data.bars.l.tolist()
        self._c = data.bars.c.tolist()
        self._atr = data.atr.tolist()
        self.objects: dict[str, LevelObject] = {}

    def step(self, k: int) -> list[tuple[LevelObject, ObjEvent]]:
        a = self._atr[k]
        if not a > 0:
            return []
        cache_key = ("levels", self.tf, k)
        ls = self.ctx.cache.get(cache_key)
        cached = ls is not None
        if not cached:
            ls = levels_asof(self.ctx.store, self.tf, k)
        now = {level_key(lv): lv for lv in ls.levels}
        pip = self.ctx.pip
        c_k = self._c[k]

        for key in [key for key in self.objects if key not in now]:
            del self.objects[key]
        events: list[tuple[LevelObject, ObjEvent]] = []
        for key, obj in list(self.objects.items()):
            for ev in step_object(obj, self._o, self._h, self._l, self._c, self._atr, k, pip):
                events.append((obj, ev))
            if obj.state in _TERMINAL:
                self.objects[key] = new_object(now[key], obj.gen + 1, k, c_k, a, pip)
        for key, lv in now.items():
            if key not in self.objects:
                self.objects[key] = new_object(lv, 0, k, c_k, a, pip)

        # 因子の計算が同じ足で使うので、イベントがあった足の水準だけ残す
        if events and not cached:
            self.ctx.cache[cache_key] = ls
        events.sort(key=lambda x: (_RANK[x[0].level.family], x[0].object_id))
        return events
