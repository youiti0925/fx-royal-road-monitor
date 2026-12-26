"""旧アプリの 4 指標の多数決 (CYCLE2_PLAN 2.7)。基準トリガで、採用候補にはしない。

式は旧アプリ (src/fx/indicators.py) と同じ。pandas の ewm(adjust=False) を numpy で再現する。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from fx_monitor.market.bars import TF_SECONDS
from fx_monitor.research.c2 import params_c2 as P2
from fx_monitor.research.c2.line_machine import last_bar
from fx_monitor.research.c2.profiles import Profile
from fx_monitor.research.context import ResearchContext
from fx_monitor.research.costs import round_trip_cost_pips
from fx_monitor.research.triggers import Trigger
from fx_monitor.structure.indicators_series import sma

_FIRST_K = 50


@dataclass(frozen=True)
class VoteSeries:
    buy: np.ndarray  # int 0..4
    sell: np.ndarray
    action: np.ndarray  # int8: +1 BUY、-1 SELL、0 HOLD


def ewm_mean(x: np.ndarray, alpha: float, min_periods: int) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    out = np.full(len(x), np.nan)
    values = x.tolist()
    y = None
    count = 0
    for i, v in enumerate(values):
        if v == v:  # NaN でない
            y = v if y is None else (1.0 - alpha) * y + alpha * v
            count += 1
        if y is not None and count >= min_periods:
            out[i] = y
    return out


def legacy_indicators(c: np.ndarray) -> dict[str, np.ndarray]:
    c = np.asarray(c, dtype=np.float64)
    n = len(c)
    delta = np.full(n, np.nan)
    delta[1:] = np.diff(c)
    gain = np.where(np.isnan(delta), np.nan, np.maximum(delta, 0.0))
    loss = np.where(np.isnan(delta), np.nan, np.maximum(-delta, 0.0))
    ag = ewm_mean(gain, 1 / 14, 14)
    al = ewm_mean(loss, 1 / 14, 14)
    with np.errstate(invalid="ignore", divide="ignore"):
        rsi = 100.0 - 100.0 / (1.0 + ag / np.where(al == 0, np.nan, al))

    def ema(span: int) -> np.ndarray:
        return ewm_mean(c, 2 / (span + 1), span)

    macd = ema(12) - ema(26)
    signal = ewm_mean(macd, 2 / 10, 9)
    sma20 = sma(c, 20)
    sd = np.full(n, np.nan)
    if n >= 20:
        sd[19:] = sliding_window_view(c, 20).std(axis=1, ddof=1)
    lower, upper = sma20 - 2.0 * sd, sma20 + 2.0 * sd
    width = upper - lower
    with np.errstate(invalid="ignore", divide="ignore"):
        bb_pos = np.where(np.isnan(width), np.nan,
                          np.where(width > 0, (c - lower) / width, 0.5))
    return {"rsi": rsi, "macd": macd, "signal": signal, "hist": macd - signal, "sma20": sma20,
            "sma50": sma(c, 50), "bb_pos": bb_pos}


def vote_from(ind: dict[str, np.ndarray]) -> VoteSeries:
    """NaN との比較は成立しない (票にならない)。"""
    rsi, macd, sig, hist = ind["rsi"], ind["macd"], ind["signal"], ind["hist"]
    s20, s50, pos = ind["sma20"], ind["sma50"], ind["bb_pos"]
    with np.errstate(invalid="ignore"):
        buy = ((rsi < P2.LV_RSI_LO).astype(int) + ((hist > 0) & (macd > sig)).astype(int)
               + (s20 > s50).astype(int) + (pos < P2.LV_BB_LO).astype(int))
        sell = ((rsi > P2.LV_RSI_HI).astype(int) + ((hist < 0) & (macd < sig)).astype(int)
                + (s20 < s50).astype(int) + (pos > P2.LV_BB_HI).astype(int))
    action = np.zeros(len(buy), dtype=np.int8)
    action[(buy >= P2.LV_MIN_VOTES) & (buy > sell)] = 1
    action[(sell >= P2.LV_MIN_VOTES) & (sell > buy)] = -1
    return VoteSeries(buy, sell, action)


def vote_series(c: np.ndarray) -> VoteSeries:
    return vote_from(legacy_indicators(c))


def onsets(action: np.ndarray) -> list[tuple[int, str]]:
    """多数決が立ち上がった足と向き。"""
    a = np.asarray(action).tolist()
    return [(k, "LONG" if a[k] > 0 else "SHORT")
            for k in range(1, len(a)) if a[k] != 0 and a[k] != a[k - 1]]


def get_votes(ctx: ResearchContext, tf: str) -> tuple[VoteSeries, np.ndarray]:
    """(票、指標が全部そろっている足)。ctx.cache に置く。"""
    key = ("c2", "vote", tf)
    if key not in ctx.cache:
        ind = legacy_indicators(ctx.store.tfs[tf].bars.c)
        ctx.cache[key] = vote_from(ind)
        ctx.cache[("c2", "vote_known", tf)] = np.logical_and.reduce(
            [np.isfinite(v) for v in ind.values()])
    return ctx.cache[key], ctx.cache[("c2", "vote_known", tf)]


def legacy_triggers(ctx: ResearchContext, profile: Profile, tf: str) -> list[Trigger]:
    vs, _ = get_votes(ctx, tf)
    data = ctx.store.tfs[tf]
    pip = ctx.pip
    last = last_bar(ctx, profile, tf)
    out: list[Trigger] = []
    for k, side in onsets(vs.action):
        if k < _FIRST_K or k > last or not data.atr[k] > 0:
            continue
        t_close = int(data.bars.t_close[k])
        c = float(data.bars.c[k])
        atr = float(data.atr[k])
        sign = 1.0 if side == "LONG" else -1.0
        stop = c - sign * P2.LV_STOP_ATR * atr
        dist = abs(c - stop) / pip
        cost5 = 5 * round_trip_cost_pips(ctx.cost, t_close, ctx.usable_events(), stop_exit=True)
        attrs = {"lv_buy": int(vs.buy[k]), "lv_sell": int(vs.sell[k]), "t_cluster_n": 1,
                 "t_stop_dist_pips": dist, "t_stop_dist_atr": abs(c - stop) / atr,
                 "t_stop_ge_5x_cost": int(dist >= cost5)}
        object_id = f"LV|{tf}"
        out.append(Trigger(
            id=f"LEGACY_VOTE-{tf}-{t_close}-{side[0]}-{object_id}", kind="LEGACY_VOTE", tf=tf,
            k=k, t_close_k=t_close, side=side, source="REAL", object_id=object_id,
            family="LEGACY", level_type="vote", origin="LEGACY", level_price=c, stop=stop,
            atr_pips=atr / pip,
            timeout_t=t_close + profile.timeout_bars[tf] * TF_SECONDS[tf], dup_of=None,
            attrs=tuple(sorted(attrs.items()))))
    return out
