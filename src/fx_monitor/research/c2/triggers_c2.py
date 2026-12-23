"""プロファイル対応のトリガ探し (CYCLE2_PLAN 1.7)。段階 1 は水準のトリガだけ。

_bar_triggers_c2 は research.triggers._bar_triggers の写しで、違いは期限 (timeout_t) だけ。
"""

from __future__ import annotations

from fx_monitor.market.bars import TF_SECONDS
from fx_monitor.research import params as P
from fx_monitor.research.c2.profiles import Profile
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.costs import round_trip_cost_pips
from fx_monitor.research.level_objects import LevelBook
from fx_monitor.research.triggers import KINDS, Trigger
from fx_monitor.structure.level_sets import ORIGIN

LEVEL_KINDS: tuple[str, ...] = KINDS
_RANK = {f: n for n, f in enumerate(P.FAMILY_RANK)}


def _bar_triggers_c2(ctx: ResearchContext, profile: Profile, tf: str, k: int,
                     found) -> list[Trigger]:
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
                timeout_t=t_close + profile.timeout_bars[tf] * TF_SECONDS[tf],
                dup_of=None if n == 0 else rep_id,
                attrs=tuple(sorted(attrs.items()))))
    out.sort(key=lambda t: (t.source != "REAL", KINDS.index(t.kind), t.side, _RANK[t.family],
                            t.object_id))
    return out


def level_triggers(ctx: ResearchContext, profile: Profile, tf: str) -> list[Trigger]:
    base = ctx.store.tfs[profile.base_tf].bars
    # 土台の最後の足の終値の時点で、まだ終わっていない上位足は読まない
    last = ctx.store.asof_index(tf, int(base.t_close[-1]))
    if last is None:
        return []
    book = LevelBook(ctx, tf)
    out: list[Trigger] = []
    for k in range(last + 1):
        found = book.step(k)
        if found:
            out.extend(_bar_triggers_c2(ctx, profile, tf, k, found))
    return out


def find_triggers_c2(ctx: ResearchContext, profile: Profile, tf: str) -> list[Trigger]:
    return level_triggers(ctx, profile, tf)
