"""第 2 周の因子 1 行 (CYCLE2_PLAN 2.8)。行は絞り込まない。足 k の終値までだけを読む。"""

from __future__ import annotations

import math

from fx_monitor.market.event_coverage import EMPTY_CALENDAR, event_factors
from fx_monitor.research.c2 import params_c2 as P2
from fx_monitor.research.c2.channels import best_channel, channels_cached
from fx_monitor.research.c2.divergence import div_at
from fx_monitor.research.c2.legacy_vote import get_votes
from fx_monitor.research.c2.line_machine import get_line_book
from fx_monitor.research.c2.patterns_c2 import PN_TYPES, get_pattern_book
from fx_monitor.research.c2.profiles import Profile
from fx_monitor.research.c2.registry_c2 import c2_columns
from fx_monitor.research.context import ResearchContext, htf_index
from fx_monitor.research.factors import align, compute_factors

_BAR_COLUMNS = tuple(c2_columns(("BAR",)))


def _clean(v):
    if v is None or isinstance(v, str):
        return v
    if isinstance(v, float):
        return float(v) if math.isfinite(v) else None
    return int(v)


def _cmp(a: float, b: float) -> str | None:
    if not (math.isfinite(a) and math.isfinite(b)):
        return None
    return "LONG" if a > b else "SHORT" if a < b else "NEUTRAL"


def _w1(ctx: ResearchContext, profile: Profile, tf: str, k: int,
        close: float) -> tuple[str | None, str | None]:
    """(終値と SMA20 の上下, SMA20 の傾き)。W1 を使わない設定は None。"""
    if "W1" not in profile.htf_tfs:
        return None, None
    j = htf_index(ctx, tf, k, "W1")
    if j is None:
        return None, None
    sma20 = ctx.ind["W1"].sma20
    slope = _cmp(float(sma20[j]), float(sma20[j - 5])) if j >= 5 else None
    return _cmp(close, float(sma20[j])), slope


def _line_distances(lines, j: int, c: float, a: float, side: str):
    """(背中側の距離, 進行方向の距離, 背中側の最も近い線)。"""
    def nearest(group):
        return min(group, key=lambda ln: (abs(c - ln.price_at(j)), ln.price_at(j), ln.line_id),
                   default=None)

    below = nearest([ln for ln in lines if ln.price_at(j) <= c])
    above = nearest([ln for ln in lines if ln.price_at(j) > c])
    back, front = (below, above) if side == "LONG" else (above, below)
    d_back = None if back is None else abs(c - back.price_at(j)) / a
    d_front = None if front is None else abs(c - front.price_at(j)) / a
    return d_back, d_front, back


def _near(d: float | None, any_line: bool) -> int | None:
    return int(d is not None and d <= P2.LINE_TAU) if any_line else None


def compute_factors_c2(ctx: ResearchContext, profile: Profile, tf: str, k: int,
                       side: str) -> dict[str, object]:
    row: dict[str, object] = dict(compute_factors(ctx, tf, k, side))
    data = ctx.store.tfs[tf]
    c = float(data.bars.c[k])
    a = float(data.atr[k])
    valid_atr = math.isfinite(a) and a > 0
    new: dict[str, object] = dict.fromkeys(_BAR_COLUMNS)

    # ファンダメンタル
    cal = ctx.cache.get(("c2", "calendar"), EMPTY_CALENDAR)
    new.update(event_factors(cal, int(data.bars.t_close[k])))

    # 上位足
    w_side, w_slope = _w1(ctx, profile, tf, k, c)
    new["f_ma_side_w1"], new["d_ma_side_w1"] = align(w_side, side), w_side
    new["f_ma_slope_w1"], new["d_ma_slope_w1"] = align(w_slope, side), w_slope
    votes = [new["f_ma_side_w1"] if x == "W1" else row[f"f_ma_side_{x.lower()}"]
             for x in profile.htf_tfs]
    known = [v for v in votes if v is not None]
    n = sum(1 for v in known if v == 1)
    new["c_htf2_n"], new["c_htf2_known"] = n, len(known)
    if len(known) == 3:
        new["f_htf2_all"], new["f_htf2_none"] = int(n == 3), int(n == 0)

    div = None if data.waves is None else div_at(data.waves, ctx.ind[tf].rsi14, k)
    new["f_rsi_div"], new["d_rsi_div"] = align(div, side), div

    # 斜め線
    book = get_line_book(ctx, profile, tf)
    real = [ln for ln in book.live[k] if ln.source == "REAL"]
    fake = [ln for ln in book.live[k] if ln.source == "PLACEBO"]
    new["x_ln_n_live"] = len(real)
    if valid_atr:
        for prefix, lines in (("ln", real), ("lnp", fake)):
            d_back, d_front, back = _line_distances(lines, k, c, a, side)
            new[f"{prefix}_dist_behind_atr"] = d_back
            new[f"{prefix}_dist_ahead_atr"] = d_front
            new[f"f_{prefix}_near_behind"] = _near(d_back, bool(lines))
            new[f"f_{prefix}_near_ahead"] = _near(d_front, bool(lines))
            if prefix == "ln" and back is not None and back.slope != 0:
                new["f_ln_slope_behind_with"] = int((back.slope > 0) == (side == "LONG"))

        htf = profile.htf_tfs[0]
        j = htf_index(ctx, tf, k, htf)
        if j is not None:
            high = get_line_book(ctx, profile, htf)
            lines = [ln for ln in high.live[j] if ln.source == "REAL"]
            d_back, _, _ = _line_distances(lines, j, c, a, side)
            new["lnh_dist_behind_atr"] = d_back
            new["f_lnh_near_behind"] = _near(d_back, bool(lines))

        # チャネル
        ch = best_channel(channels_cached(ctx, book, k), "REAL")
        new["f_ch_in"] = int(ch is not None)
        if ch is not None:
            new["x_ch_type"] = ch.ch_type
            new["x_ch_ratio"] = ch.ratio
            new["x_ch_width_atr"] = ch.width_k / a
            new["x_ch_pos"] = (c - ch.lower.price_at(k)) / ch.width_k
            total = ch.upper.slope + ch.lower.slope
            new["f_ch_slope_with"] = int(total > 0 if side == "LONG" else total < 0)

    # 型
    active = get_pattern_book(ctx, profile, tf).active[k]
    if active:
        obj = min(active, key=lambda p: (-p.conf_k, PN_TYPES.index(p.pn_type), p.pn_id))
        new["x_pn_active"], new["f_pn_with"] = obj.pn_type, int(obj.side == side)
    else:
        new["x_pn_active"] = "NONE"

    # 多数決
    vs, vote_known = get_votes(ctx, tf)
    new["x_lv_buy"], new["x_lv_sell"] = int(vs.buy[k]), int(vs.sell[k])
    if vote_known[k]:
        new["f_lv_with"] = int(int(vs.action[k]) == (1 if side == "LONG" else -1))

    new["c2_groups_tech"] = row["c_groups_tech"] + int(new["f_ln_near_behind"] == 1)
    new["c2_groups_placebo"] = row["c_groups_placebo"] + int(new["f_lnp_near_behind"] == 1)

    row.update({col: _clean(new[col]) for col in _BAR_COLUMNS})
    return row
