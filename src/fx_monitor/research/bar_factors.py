"""足の因子 (計画 2.8)。足 k の終値時点で分かる情報だけを使う。

入力が足りない時は value も direction も None (0 や不成立に置き換えない)。
"""

from __future__ import annotations

import math

import numpy as np

from fx_monitor.market import clock
from fx_monitor.market.events import calendar_status, event_s_block
from fx_monitor.research.context import ResearchContext, htf_index
from fx_monitor.research.costs import spread_pips
from fx_monitor.research.factor_registry import REGISTRY, FactorValue
from fx_monitor.research.owner_line import owner_line_state
from fx_monitor.structure.candles import is_engulf, is_pin
from fx_monitor.structure.waves import last_confirmed_pivots, wave_dow_state, wave_legs_asof

_GROUP_OF: dict[str, str] = {fd.name: fd.group for fd in REGISTRY if fd.scope == "BAR"}
_EV_WINDOW_S = 3600
_EV_HORIZON_S = 86400


def _ok(*xs) -> bool:
    return all(math.isfinite(x) for x in xs)


def _at(arr: np.ndarray, j: int | None) -> float:
    if j is None or j < 0:
        return math.nan
    return float(arr[j])


def _two(long_: bool, short: bool) -> str:
    if long_ == short:
        return "NEUTRAL"
    return "LONG" if long_ else "SHORT"


def _cmp(a: float, b: float) -> str | None:
    return _two(a > b, a < b) if _ok(a, b) else None


def _flag(cond: bool | None) -> str | None:
    if cond is None:
        return None
    return "BOTH" if cond else "NEUTRAL"


def _ma_po(ind, j: int | None) -> str | None:
    if j is None or j - 5 < 0:
        return None
    s20, s75, e200 = _at(ind.sma20, j), _at(ind.sma75, j), _at(ind.ema200, j)
    p20, p75 = _at(ind.sma20, j - 5), _at(ind.sma75, j - 5)
    if not _ok(s20, s75, e200, p20, p75):
        return None
    return _two(s20 > s75 > e200 and s20 > p20 and s75 > p75,
                s20 < s75 < e200 and s20 < p20 and s75 < p75)


def _slope(ind, j: int | None) -> str | None:
    if j is None or j - 5 < 0:
        return None
    return _cmp(_at(ind.sma20, j), _at(ind.sma20, j - 5))


def _dow(data, j: int | None, level: int) -> str | None:
    if j is None or data.waves is None:
        return None
    state = wave_dow_state(data.waves, data.bars, j, level)[0]
    return {"UP": "LONG", "DOWN": "SHORT", "MIXED": "NEUTRAL", "UNKNOWN": None}[state]


def _break(data, j: int | None, close: float) -> str | None:
    if j is None or data.waves is None:
        return None
    hs = last_confirmed_pivots(data.waves, j, 1, "H", 1)
    ls = last_confirmed_pivots(data.waves, j, 1, "L", 1)
    if not hs or not ls:
        return None
    return _two(close > hs[0].price, close < ls[0].price)


def bar_factors(ctx: ResearchContext, tf: str, k: int) -> dict[str, FactorValue]:
    key = ("bar", tf, k)
    cached = ctx.cache.get(key)
    if cached is not None:
        return cached
    out: dict[str, FactorValue] = {}

    def put(name: str, direction, value=None) -> None:
        out[name] = FactorValue(value, direction, _GROUP_OF[name])

    data = ctx.store.tfs[tf]
    bars = data.bars
    ind = ctx.ind[tf]
    o, h, l, c = bars.o, bars.h, bars.l, bars.c
    close = float(c[k])
    a = float(data.atr[k])
    pip = ctx.pip
    asof_t = int(bars.t_close[k])
    jh = {x: htf_index(ctx, tf, k, x) for x in ("H1", "H4", "D1")}

    # ---------- TREND ----------
    put("ma_side_x", _cmp(close, _at(ind.sma75, k)))
    put("ma_slope_x", _slope(ind, k))
    put("ma_po_x", _ma_po(ind, k))
    put("ema200_side_x", _cmp(close, _at(ind.ema200, k)))
    for x in ("H1", "H4", "D1"):
        put(f"ma_side_{x.lower()}", _cmp(close, _at(ctx.ind[x].sma75, jh[x])))
        put(f"ma_slope_{x.lower()}", _slope(ctx.ind[x], jh[x]))
    for x in ("H1", "H4"):
        put(f"ma_po_{x.lower()}", _ma_po(ctx.ind[x], jh[x]))
    sides = [out[f"ma_side_{x}"].direction for x in ("h1", "h4", "d1")]
    put("htf_ma_all", None if None in sides else
        _two(all(s == "LONG" for s in sides), all(s == "SHORT" for s in sides)))

    # ---------- MEAN_REVERSION ----------
    lo, up = _at(ind.bb_lo, k), _at(ind.bb_up, k)
    put("bb_rev", _two(l[k] <= lo and close > lo, h[k] >= up and close < up)
        if _ok(lo, up) else None)
    rsi = _at(ind.rsi14, k)
    put("rsi_extreme", _two(rsi <= 30, rsi >= 70) if _ok(rsi) else None)
    mid = _at(ind.sma20, k)
    z = (close - mid) / a if _ok(mid, a) and a > 0 else None
    put("ma_dev", None if z is None else _two(z <= -1.5, z >= 1.5), z)

    # ---------- MOMENTUM ----------
    rsi_v = rsi if _ok(rsi) else None
    put("rsi_side", _cmp(rsi, 50.0), rsi_v)
    put("rsi14", None, rsi_v)
    macd, signal = _at(ind.macd, k), _at(ind.macd_signal, k)
    put("macd_zero", _cmp(macd, 0.0))
    put("macd_sig", _cmp(macd, signal))
    hist = [_at(ind.macd_hist, k - n) for n in range(4)]  # hist[0] が足 k
    put("macd_hist3", _two(hist[0] > hist[1] > hist[2] > hist[3],
                           hist[0] < hist[1] < hist[2] < hist[3]) if _ok(*hist) else None)
    put("bar_body", _two(close - o[k] >= 1.0 * a, o[k] - close >= 1.0 * a) if _ok(a) else None)

    # ---------- PATTERN ----------
    put("bar_pin", _two(is_pin(o, h, l, c, k, "UP", pip), is_pin(o, h, l, c, k, "DOWN", pip)))
    put("bar_engulf", None if k < 1 else
        _two(is_engulf(o, h, l, c, k, "UP"), is_engulf(o, h, l, c, k, "DOWN")))

    # ---------- STRUCTURE (波) ----------
    h1 = ctx.store.tfs["H1"]
    for level, s in enumerate(("s", "m", "l")):
        put(f"wave_dow_x_{s}", _dow(data, k, level))
    put("wave_dow_h1_m", _dow(h1, jh["H1"], 1))
    put("wave_dow_h1_l", _dow(h1, jh["H1"], 2))
    put("wave_break_x_m", _break(data, k, close))
    put("wave_break_h1_m", _break(h1, jh["H1"], close))
    legs = [] if data.waves is None else wave_legs_asof(data.waves, k, 1)
    leg_dir = None
    if legs and legs[-1].impulse is not None:
        leg_dir = ("LONG" if legs[-1].up else "SHORT") if legs[-1].impulse else "NEUTRAL"
    put("wave_leg_x_m", leg_dir)

    # ---------- STRUCTURE (owner の線) ----------
    otl_key = ("owner_line", tf, k)
    if otl_key not in ctx.cache:
        ctx.cache[otl_key] = owner_line_state(bars, k, pip)
    s = ctx.cache[otl_key]
    res = None if s is None else s.res
    sup = None if s is None else s.sup
    cross = slope = side = exists = None
    if s is not None:
        prev = float(c[k - 1])
        cross = _two(res is not None and close > res.price_last and prev <= res.price_prev,
                     sup is not None and close < sup.price_last and prev >= sup.price_prev)
        slopes = [x.slope_pip_per_bar for x in (res, sup) if x is not None]
        slope = _two(bool(slopes) and all(x > 0 for x in slopes),
                     bool(slopes) and all(x < 0 for x in slopes))
        side = _two(res is not None and close > res.price_last,
                    sup is not None and close < sup.price_last)
        exists = {(False, False): "NONE", (True, False): "HIGH", (False, True): "LOW",
                  (True, True): "BOTH"}[(res is not None, sup is not None)]
    put("otl_cross", cross)
    put("otl_slope", slope)
    put("otl_side", side)
    put("otl_exists", None, exists)
    for name, line in (("res", res), ("sup", sup)):
        dist = (close - line.price_last) / a if line is not None and _ok(a) and a > 0 else None
        put(f"otl_{name}_dist_atr", None, dist)
        put(f"otl_{name}_slope", None, None if line is None else line.slope_pip_per_bar)

    # ---------- VOLATILITY ----------
    rank = _vol_rank(bars.t, data.atr, k)
    put("vol_rank", None, rank)
    regime = None
    if rank is not None:
        regime = ("LOW" if rank < 0.20 else "MID" if rank <= 0.80
                  else "HIGH" if rank <= 0.95 else "EXTREME")
    put("vol_regime", None, regime)
    put("vol_mid", _flag(None if regime is None else regime in ("MID", "HIGH")))
    events = ctx.usable_events()
    spread = spread_pips(asof_t, ctx.cost, events)
    put("atr_ge_5x_spread", _flag(a / pip >= 5 * spread if _ok(a) else None))
    shock = None
    j = jh["H1"]
    if j is not None and j >= 2 and _ok(float(h1.atr[j])):
        width = float(h1.bars.h[j - 2 : j + 1].max() - h1.bars.l[j - 2 : j + 1].min())
        shock = width < 3 * float(h1.atr[j])
    put("shock_clear", _flag(shock))
    rv = None
    if k - 95 >= 0:
        den = float(np.mean(ind.tr[k - 95 : k + 1]))
        if den > 0:
            rv = float(np.mean(ind.tr[k - 11 : k + 1])) / den
    put("vol_contracting", _flag(None if rv is None else rv < 0.7))
    put("rv_ratio", None, rv)
    squeeze = None
    if k - 299 >= 0:
        window = ind.bb_width[k - 299 : k + 1]
        if np.isfinite(window).all():
            squeeze = bool(window[-1] <= np.percentile(window, 20))
    put("squeeze", _flag(squeeze))
    er = _at(ind.er20, k)
    put("tr_trend", _flag(er >= 0.30 if _ok(er) else None))
    put("er20", None, er if _ok(er) else None)

    # ---------- TIME ----------
    session = clock.session_label(asof_t)
    fix = clock.fix_window(asof_t)
    rollover = clock.is_rollover(asof_t)
    put("time_liquid", _flag(session in ("LONDON", "NY", "OVERLAP") and not rollover
                             and fix == "NONE"))
    put("session", None, session)
    put("fix_window", None, fix)
    put("hour_utc", None, (asof_t // 3600) % 24)
    put("dow_ny", None, clock.local_dt(asof_t, clock.NY).weekday())
    put("month_end", _flag(clock.is_month_end(asof_t)))
    put("rollover", _flag(rollover))
    put("week_open6h", _flag(clock.week_open_hours(asof_t, 6)))
    put("week_close6h", _flag(clock.week_close_hours(asof_t, 6)))
    put("thin_day", _flag(clock.fixed_thin_day(asof_t)))

    # ---------- FUNDAMENTAL ----------
    status = calendar_status(ctx.events, asof_t)
    put("calendar_status", None, status)
    clear60 = s_clear = post_clear = tier_near = to_next = since = None
    if status == "KNOWN":
        major = [e for e in events if e.tier in ("S", "A")]
        near = [e for e in events if abs(e.ts_utc - asof_t) <= _EV_WINDOW_S]
        clear60 = not any(e.tier in ("S", "A") or e.impact == "HIGH" for e in near)
        s_clear = not event_s_block(asof_t, events)
        post_clear = not any(0 <= asof_t - e.ts_utc < _EV_WINDOW_S for e in major)
        tiers = {e.tier for e in near}
        tier_near = next((t for t in ("S", "A", "B") if t in tiers), "NONE")
        ahead = [e.ts_utc - asof_t for e in major if 0 <= e.ts_utc - asof_t <= _EV_HORIZON_S]
        behind = [asof_t - e.ts_utc for e in major if 0 <= asof_t - e.ts_utc <= _EV_HORIZON_S]
        to_next = min(ahead) / 60 if ahead else None
        since = min(behind) / 60 if behind else None
    put("ev_clear60", _flag(clear60))
    put("ev_s_clear", _flag(s_clear))
    put("ev_post_clear", _flag(post_clear))
    put("ev_tier_near", None, tier_near)
    put("ev_min_to_next", None, to_next)
    put("ev_min_since", None, since)
    put("spread_model", None, spread)

    ctx.cache[key] = out
    return out


def _vol_rank(t: np.ndarray, atr: np.ndarray, k: int) -> float | None:
    """同じ始値時刻の過去の足 (新しい方から最大 20 本) のうち atr[k] 以下の割合。"""
    a = float(atr[k])
    if not math.isfinite(a):
        return None
    targets = t[k] - 86400 * np.arange(1, 41)
    idx = np.searchsorted(t, targets)
    found: list[float] = []
    for i, target in zip(idx.tolist(), targets.tolist()):
        if i < k and t[i] == target and math.isfinite(atr[i]):
            found.append(float(atr[i]))
            if len(found) == 20:
                break
    if len(found) < 10:
        return None
    return sum(x <= a for x in found) / len(found)
