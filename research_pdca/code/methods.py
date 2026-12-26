"""SWEEP and ORB.  Signals from H1 bars of the 1-minute BID data.

Every countermeasure is a keyword option; the defaults are the unchanged baseline.
  sweep_signals: pierce_pips (baseline 1.2; R1-S2 = 7.0), min_risk_pips (baseline 0; R1-S1 = 12.0)
                 pdir_filter (baseline None; R2-S1 = "with", R2-S2 = "with_or_noon")
                 trend_filter (baseline None; R3-S1 = "against_d1_sma20"), last_bar_hour (baseline 15; R3-S2 = 14)
  orb_signals:   lock (baseline None; R3-O1 = (0.75, 0.25): after +0.75R the stop moves to entry +0.25R),
                 stop_mode (baseline "mid"; R1-O1 = "far"), last_signal_hour (baseline 11; R1-O2 = 10),
                 skip_monday (baseline False; R2-O1 = True), target_r (baseline 1.0; R2-O2 = 1.5)
"""
import numpy as np
import pandas as pd

from data import PIP, resample, trading_day
from sim import Market

H = pd.Timedelta(hours=1)
MIN_DAY_MINUTES = 720  # verifier fix: stub days are not reference days


class Context:
    def __init__(self, mkt: Market):
        self.mkt = mkt
        self.h1 = resample(mkt.m1, "1h")
        self.h1["day"] = trading_day(self.h1.index)
        g = mkt.m1.groupby(mkt.day)
        d = pd.DataFrame({"o": g.bo.first(), "h": g.bh.max(), "l": g.bl.min(), "c": g.bc.last(), "n_min": g.size()})
        # A day with under MIN_DAY_MINUTES of quotes (holiday stub, or the remains of a missing week such as
        # 2025-06-27 with 86 minutes) is not a "previous day": its high/low/close are never used as reference.
        # Only PAST days are filtered this way; the current day's own minute count is never consulted (no look-ahead).
        d = d[d.index.weekday < 5]
        valid = d.n_min >= MIN_DAY_MINUTES
        self.d1 = dd = d[valid]
        lab = dd.index.to_series()
        ok = lab.diff() <= pd.Timedelta(days=4)  # consecutive reference days (no missing week between them)
        ref = pd.DataFrame({"ph": dd.h, "pl": dd.l, "pc": dd.c, "prange": dd.h - dd.l,
                            "pdir": np.sign(dd.c.diff()).where(ok), "plabel": lab})
        # for every day (valid or not): the last valid day strictly before it
        plabel = lab.reindex(d.index).shift().ffill()
        prev = ref.reindex(plabel.values).set_axis(d.index)
        fresh = (d.index.to_series() - plabel) <= pd.Timedelta(days=4)  # no stale reference across a hole
        self.prev = prev.drop(columns="plabel").where(fresh)
        a = self.h1[self.h1.index.hour <= 6]
        ag = a.groupby(a.index.normalize())
        self.asia = pd.DataFrame({"hi": ag.bh.max(), "lo": ag.bl.min(), "bars": ag.size()})


def d1_sma20_slope(ctx: Context, day) -> float:
    """SMA20 of valid daily bid closes strictly before `day`, minus the same 3 days earlier; NaN under 23 closes."""
    closes = ctx.d1.c[ctx.d1.index < day].values
    if len(closes) < 23:
        return np.nan
    return closes[-20:].mean() - closes[-23:-3].mean()


def sweep_signals(ctx: Context, pierce_pips: float = 1.2, min_risk_pips: float = 0.0, pdir_filter: str | None = None,
                  trend_filter: str | None = None, last_bar_hour: int = 15):
    if trend_filter not in (None, "against_d1_sma20"):
        raise ValueError(trend_filter)
    if pdir_filter not in (None, "with", "with_or_noon"):
        raise ValueError(pdir_filter)
    h1 = ctx.h1
    win = h1[(h1.index.hour >= 7) & (h1.index.hour <= last_bar_hour)]
    out = []
    for day, bars in win.groupby("day"):
        if day not in ctx.prev.index or not np.isfinite(ctx.prev.at[day, "ph"]):
            continue
        ph, pl = ctx.prev.at[day, "ph"], ctx.prev.at[day, "pl"]
        for side, level in ((-1, ph), (1, pl)):
            if side < 0:
                m = (bars.bh >= level + pierce_pips * PIP - 1e-9) & (bars.bc < level - 1e-9)
            else:
                m = (bars.bl <= level - pierce_pips * PIP + 1e-9) & (bars.bc > level + 1e-9)
            if not m.any():
                continue
            t = m.idxmax()
            if pdir_filter is not None:  # decided on the FIRST failed break: a rejected one uses up the level
                pdir = ctx.prev.at[day, "pdir"]
                if not (pdir == 1 or pdir == -1):  # 0 or undefined: no trade
                    continue
                if side != pdir and (pdir_filter == "with" or t.hour < 12):
                    continue
            if trend_filter is not None:  # same: the first failed break decides; unknown slope (NaN) -> taken
                slope = d1_sma20_slope(ctx, day)
                if np.isfinite(slope) and not side * slope < 0:  # short needs slope > 0, long slope < 0
                    continue
            b = bars.loc[t]
            stop = b.bh + 2 * PIP if side < 0 else b.bl - 2 * PIP
            out.append({"signal_close": t + H, "side": side, "stop": stop, "target": (ph + pl) / 2,
                        "min_rr": 0.5, "min_risk_pips": min_risk_pips, "timeout_h": 24, "deadline": t + 26 * H,
                        "meta": {"method": "SWEEP", "signal_bar": t, "day": day, "level": level}})
    return sorted(out, key=lambda s: s["signal_close"])


def orb_signals(ctx: Context, stop_mode: str = "mid", last_signal_hour: int = 11, skip_monday: bool = False,
                target_r: float = 1.0, lock: tuple | None = None):
    if stop_mode not in ("mid", "far"):
        raise ValueError(stop_mode)
    h1 = ctx.h1
    win = h1[(h1.index.hour >= 7) & (h1.index.hour <= last_signal_hour)]
    out = []
    for date, bars in win.groupby(win.index.normalize()):
        if date not in ctx.asia.index or date not in ctx.prev.index or ctx.asia.at[date, "bars"] < 5:
            continue
        if skip_monday and date.weekday() == 0:  # UTC calendar date of the signal bar
            continue
        hi, lo = ctx.asia.at[date, "hi"], ctx.asia.at[date, "lo"]
        brk = bars[(bars.bc > hi + 1e-9) | (bars.bc < lo - 1e-9)]
        if not len(brk):
            continue
        t, b = brk.index[0], brk.iloc[0]
        side = 1 if b.bc > hi else -1
        if ctx.prev.at[date, "pdir"] != side:  # first break decides; NaN or 0 direction -> no trade
            continue
        out.append({"signal_close": t + H, "side": side, "stop": (hi + lo) / 2 if stop_mode == "mid" else (lo if side > 0 else hi), "target_r": target_r,
                    **({"lock": lock} if lock else {}),
                    "deadline": date + 16 * H,
                    "meta": {"method": "ORB", "signal_bar": t, "day": date, "level": hi if side > 0 else lo}})
    return out


METHODS = {"SWEEP": sweep_signals, "ORB": orb_signals}
