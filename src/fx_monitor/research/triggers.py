"""トリガ (計画 3.4)。行は消さない。重複は dup_of を付けるだけ。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from fx_monitor.market.bars import TF_SECONDS
from fx_monitor.research import params as P
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.costs import round_trip_cost_pips
from fx_monitor.research.level_objects import LevelBook
from fx_monitor.structure.level_sets import ORIGIN

TriggerKind = Literal["B1_TOUCH", "T3_REJECTION", "B2_BREAK", "T2_BREAK_CONFIRM",
                      "T1_BREAK_RETEST"]
KINDS: tuple[str, ...] = ("B1_TOUCH", "T3_REJECTION", "B2_BREAK", "T2_BREAK_CONFIRM",
                          "T1_BREAK_RETEST")


@dataclass(frozen=True)
class Trigger:
    id: str
    kind: str
    tf: str
    k: int
    t_close_k: int
    side: Literal["LONG", "SHORT"]
    source: Literal["REAL", "PLACEBO", "RANDOM"]
    object_id: str
    family: str
    level_type: str
    origin: str
    level_price: float
    stop: float
    atr_pips: float
    timeout_t: int
    dup_of: str | None
    attrs: tuple[tuple[str, object], ...]


_RANK = {f: n for n, f in enumerate(P.FAMILY_RANK)}


def _bar_triggers(ctx: ResearchContext, tf: str, k: int, found) -> list[Trigger]:
    """足 k のイベントをトリガにし、同じ足の重複に印を付けて並べる。"""
    data = ctx.store.tfs[tf]
    t_close = int(data.bars.t_close[k])
    c = float(data.bars.c[k])
    atr = float(data.atr[k])
    pip = ctx.pip
    cost5 = 5 * round_trip_cost_pips(ctx.cost, t_close, ctx.usable_events(), stop_exit=True)

    groups: dict[tuple[str, str, str], list] = {}
    for obj, ev in found:
        groups.setdefault((obj.level.source, ev.kind, ev.side), []).append((obj, ev))

    out: list[Trigger] = []
    for (source, kind, side), members in groups.items():
        members.sort(key=lambda x: (_RANK[x[0].level.family], x[0].object_id))
        origins = len({ORIGIN[obj.level.family] for obj, _ in members})
        rep_id = f"{kind}-{tf}-{t_close}-{side[0]}-{members[0][0].object_id}"
        for n, (obj, ev) in enumerate(members):
            dist = abs(c - ev.stop) / pip
            attrs = dict(ev.attrs)
            attrs.update({
                "t_cluster_n": len(members),
                "t_cluster_origins": origins,
                "t_stop_dist_pips": dist,
                "t_stop_dist_atr": abs(c - ev.stop) / atr,
                "t_stop_ge_5x_cost": int(dist >= cost5),
            })
            lv = obj.level
            out.append(Trigger(
                id=f"{kind}-{tf}-{t_close}-{side[0]}-{obj.object_id}",
                kind=kind, tf=tf, k=k, t_close_k=t_close, side=side, source=source,
                object_id=obj.object_id, family=lv.family, level_type=lv.level_type,
                origin=ORIGIN[lv.family], level_price=float(lv.price), stop=ev.stop,
                atr_pips=atr / pip,
                timeout_t=t_close + P.TIMEOUT_BARS[tf] * TF_SECONDS[tf],
                dup_of=None if n == 0 else rep_id,
                attrs=tuple(sorted(attrs.items()))))
    out.sort(key=lambda t: (t.source != "REAL", KINDS.index(t.kind), t.side, _RANK[t.family],
                            t.object_id))
    return out


def find_triggers(ctx: ResearchContext, tf: str, *, k_from: int = 0,
                  k_to: int | None = None) -> list[Trigger]:
    # 最後の M5 足の終値の時点で、まだ終わっていない上位足は読まない
    last = ctx.store.asof_index(tf, int(ctx.store.tfs["M5"].bars.t_close[-1]))
    if last is None:
        return []
    end = last if k_to is None else min(k_to, last)
    book = LevelBook(ctx, tf)
    out: list[Trigger] = []
    for k in range(end + 1):
        found = book.step(k)
        if found and k >= k_from:
            out.extend(_bar_triggers(ctx, tf, k, found))
    return out
