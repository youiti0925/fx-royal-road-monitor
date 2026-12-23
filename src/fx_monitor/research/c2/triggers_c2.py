"""プロファイル対応のトリガ探し (CYCLE2_PLAN 1.7・2.9)。水準・斜め線・型・多数決。

_bar_triggers_c2 は research.triggers._bar_triggers の写しで、違いは期限 (timeout_t) だけ。
"""

from __future__ import annotations

from fx_monitor.market.bars import TF_SECONDS
from fx_monitor.research import params as P
from fx_monitor.research.c2 import params_c2 as P2
from fx_monitor.research.c2.channels import channels_cached
from fx_monitor.research.c2.legacy_vote import get_votes, legacy_triggers
from fx_monitor.research.c2.line_machine import get_line_book
from fx_monitor.research.c2.patterns_c2 import get_pattern_book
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


def _make(ctx: ResearchContext, profile: Profile, tf: str, k: int, *, kind: str, side: str,
          source: str, object_id: str, family: str, level_type: str, origin: str,
          level_price: float, stop: float, attrs: dict, cluster_n: int,
          dup_of: str | None) -> Trigger:
    """斜め線・型のトリガを作る。損切り幅の属性は水準のトリガと同じ式。"""
    data = ctx.store.tfs[tf]
    t_close = int(data.bars.t_close[k])
    c = float(data.bars.c[k])
    atr = float(data.atr[k])
    dist = abs(c - stop) / ctx.pip
    cost5 = 5 * round_trip_cost_pips(ctx.cost, t_close, ctx.usable_events(), stop_exit=True)
    attrs = {**attrs, "t_cluster_n": cluster_n, "t_stop_dist_pips": dist,
             "t_stop_dist_atr": abs(c - stop) / atr, "t_stop_ge_5x_cost": int(dist >= cost5)}
    return Trigger(
        id=f"{kind}-{tf}-{t_close}-{side[0]}-{object_id}", kind=kind, tf=tf, k=k,
        t_close_k=t_close, side=side, source=source, object_id=object_id, family=family,
        level_type=level_type, origin=origin, level_price=float(level_price), stop=float(stop),
        atr_pips=atr / ctx.pip,
        timeout_t=t_close + profile.timeout_bars[tf] * TF_SECONDS[tf], dup_of=dup_of,
        attrs=tuple(sorted(attrs.items())))


def _grouped(ctx: ResearchContext, profile: Profile, tf: str, k: int,
             members: list[dict]) -> list[Trigger]:
    """並び済みの members の先頭を代表にし、他に dup_of を付ける。"""
    out: list[Trigger] = []
    for m in members:
        rep = out[0].id if out else None
        out.append(_make(ctx, profile, tf, k, cluster_n=len(members), dup_of=rep, **m))
    return out


def _line_member(kind: str, ev, family: str, level_type: str, attrs: dict) -> dict:
    return {"kind": kind, "side": ev.side, "source": ev.line.source, "object_id": ev.lo_id,
            "family": family, "level_type": level_type, "origin": "LINE",
            "level_price": ev.price_k, "stop": ev.stop, "attrs": attrs}


def _converging_attrs(ctx: ResearchContext, book, k: int, ev) -> dict | None:
    """LB2_BREAK の線が足 k-1 の収束の上か下の線なら、その属性。"""
    if k < 1:
        return None
    for ch in channels_cached(ctx, book, k - 1):
        if ch.ch_type != "CONVERGING" or ch.source != ev.line.source:
            continue
        is_upper = ch.upper.line_id == ev.line.line_id
        if not (is_upper or ch.lower.line_id == ev.line.line_id):
            continue
        atr = float(book.data.atr[k - 1])
        return {"cv_ratio": ch.ratio, "cv_width_atr": ch.width_k / atr,
                "cv_to_apex": ch.to_apex, "cv_n_ov": ch.n_ov,
                "cv_break_up": int(is_upper and ev.side == "LONG"),
                "cv_slope_sum_atr": (ch.upper.slope + ch.lower.slope) / atr}
    return None


def line_triggers(ctx: ResearchContext, profile: Profile, tf: str) -> list[Trigger]:
    """LINE_KINDS と CV_BREAK。"""
    book = get_line_book(ctx, profile, tf)
    out: list[Trigger] = []
    for k, events in enumerate(book.events):
        if not events:
            continue
        groups: dict[tuple[str, str, str], list] = {}
        cv: dict[tuple[str, str], list] = {}
        order = sorted(events, key=lambda e: (P2.LINE_GENS.index(e.line.gen), e.lo_id))
        for ev in order:
            groups.setdefault((ev.line.source, ev.kind, ev.side), []).append(ev)
            if ev.kind == "LB2_BREAK":
                extra = _converging_attrs(ctx, book, k, ev)
                if extra is not None:
                    cv.setdefault((ev.line.source, ev.side), []).append((ev, extra))
        for (_, kind, _), members in groups.items():
            out.extend(_grouped(ctx, profile, tf, k, [
                _line_member(kind, ev, "TL_" + ev.line.gen, dict(ev.attrs)["t_level_type"],
                             dict(ev.attrs)) for ev in members]))
        for members in cv.values():
            out.extend(_grouped(ctx, profile, tf, k, [
                _line_member("CV_BREAK", ev, "CH", "converging", {**dict(ev.attrs), **extra})
                for ev, extra in members]))
    return out


def pattern_triggers(ctx: ResearchContext, profile: Profile, tf: str) -> list[Trigger]:
    """PN_BREAK。"""
    book = get_pattern_book(ctx, profile, tf)
    out: list[Trigger] = []
    for k, events in enumerate(book.events):
        groups: dict[str, list] = {}
        for ev in events:  # PN_TYPES の順に並んでいる
            groups.setdefault(ev.obj.side, []).append(ev)
        for side, members in groups.items():
            out.extend(_grouped(ctx, profile, tf, k, [
                {"kind": "PN_BREAK", "side": side, "source": "REAL", "object_id": e.obj.pn_id,
                 "family": "PAT", "level_type": e.obj.pn_type.lower(), "origin": "PATTERN",
                 "level_price": e.obj.neckline, "stop": e.stop, "attrs": dict(e.attrs)}
                for e in members]))
    return out


def prepare_books(ctx: ResearchContext, profile: Profile) -> None:
    for tf in profile.trigger_tfs:
        get_line_book(ctx, profile, tf)
        get_pattern_book(ctx, profile, tf)
        get_votes(ctx, tf)
    get_line_book(ctx, profile, profile.htf_tfs[0])


def find_triggers_c2(ctx: ResearchContext, profile: Profile, tf: str) -> list[Trigger]:
    out = (level_triggers(ctx, profile, tf) + line_triggers(ctx, profile, tf)
           + pattern_triggers(ctx, profile, tf) + legacy_triggers(ctx, profile, tf))
    out.sort(key=lambda t: (t.k, t.source != "REAL", P2.ALL_KINDS.index(t.kind), t.side, t.id))
    return out
