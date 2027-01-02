"""One row per trade: things known at entry, then diagnostic post_ columns (known only afterwards)."""
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from data import NY, PIP, load_events, resample

H = pd.Timedelta(hours=1)
LOOKBACK = pd.Timedelta(days=60)
EVENTS_FROM = pd.Timestamp("2024-03-01")
LONDON = ZoneInfo("Europe/London")


def pct(history: np.ndarray, x: float, min_n: int = 20) -> float:
    history = history[np.isfinite(history)]
    return float((history <= x).mean() * 100) if len(history) >= min_n and np.isfinite(x) else np.nan


def trend(close: pd.Series) -> dict:
    """SMA20 slope over the last 3 bars, close vs SMA20/75, state = +1/-1 when both agree else 0."""
    if len(close) < 23:
        return {"sma20_slope": np.nan, "vs_sma20": np.nan, "vs_sma75": np.nan, "trend": np.nan}
    s20, s20p = close.iloc[-20:].mean(), close.iloc[-23:-3].mean()
    c = close.iloc[-1]
    slope = (s20 - s20p) / PIP
    state = 1 if (c > s20 and slope > 0) else -1 if (c < s20 and slope < 0) else 0
    s75 = close.iloc[-75:].mean() if len(close) >= 75 else np.nan
    return {"sma20_slope": slope, "vs_sma20": (c - s20) / PIP, "vs_sma75": (c - s75) / PIP, "trend": state}


class FeatureBuilder:
    def __init__(self, ctx):
        self.ctx, self.mkt = ctx, ctx.mkt
        h1 = ctx.h1
        pc = h1.bc.shift()
        tr = pd.concat([h1.bh - h1.bl, (h1.bh - pc).abs(), (h1.bl - pc).abs()], axis=1).max(axis=1)
        self.atr = tr.rolling(14).mean() / PIP
        self.h4 = resample(self.mkt.m1, "4h")
        m1 = self.mkt.m1
        self.spread = (m1.ao - m1.bo) / PIP
        hourly = self.spread.groupby([m1.index.hour, m1.index.normalize()]).median()
        self.hour_spread = {h: g.droplevel(0) for h, g in hourly.groupby(level=0)}
        self.events = load_events()
        wk = (self.mkt.day - pd.to_timedelta(self.mkt.day.weekday, unit="D"))
        g = m1.groupby(wk)
        first, lastc = g.bo.first(), g.bc.last()
        consecutive = first.index.to_series().diff() == pd.Timedelta(days=7)
        self.week_gap = ((first - lastc.shift()) / PIP).where(consecutive)
        self.asia_w = (ctx.asia.hi - ctx.asia.lo).where(ctx.asia.bars >= 5) / PIP

    def known(self, t) -> dict:
        ctx, mkt = self.ctx, self.mkt
        h1, i, side = ctx.h1, t.i_entry, t.side
        bar = h1.loc[t.signal_bar]
        day = mkt.day[i]
        date = t.entry_time.normalize()
        f = {"hour": t.entry_time.hour, "weekday": day.weekday(), "month": t.entry_time.month,
             "side_name": "long" if side > 0 else "short"}

        sp = self.spread.iat[i]
        hs = self.hour_spread[t.entry_time.hour]
        hist = hs[(hs.index < date) & (hs.index >= date - LOOKBACK)]
        med = hist.median() if len(hist) >= 20 else np.nan
        f |= {"spread_pips": sp, "spread_ratio": sp / med if med and med > 0 else np.nan}

        atr = self.atr.at[t.signal_bar]
        a = self.atr[(self.atr.index < t.signal_bar) & (self.atr.index >= t.signal_bar - LOOKBACK)]
        f |= {"atr14_pips": atr, "atr14_pctile": pct(a.values, atr, 300)}

        prange = ctx.prev.prange.get(day, np.nan) / PIP
        r = (ctx.d1.h - ctx.d1.l) / PIP
        f |= {"prev_range_pips": prange,
              "prev_range_pctile": pct(r[(r.index < day) & (r.index >= day - LOOKBACK)].values, prange)}
        aw = self.asia_w.get(date, np.nan)
        w = self.asia_w
        f |= {"asia_width_pips": aw,
              "asia_width_pctile": pct(w[(w.index < date) & (w.index >= date - LOOKBACK)].values, aw)}

        # the level being broken: brk = direction of the excursion beyond it
        brk = side if t.method == "ORB" else -side
        extreme = bar.bh if brk > 0 else bar.bl
        f["pierce_pips"] = brk * (extreme - t.level) / PIP
        f["close_back_inside_pips"] = -brk * (bar.bc - t.level) / PIP  # negative = closed beyond
        rng = bar.bh - bar.bl
        up, lowr = bar.bh - max(bar.bo, bar.bc), min(bar.bo, bar.bc) - bar.bl
        z = rng if rng > 0 else np.nan
        f |= {"sig_range_pips": rng / PIP, "sig_body_frac": abs(bar.bc - bar.bo) / z,
              "sig_upper_wick_frac": up / z, "sig_lower_wick_frac": lowr / z,
              "sig_rejection_wick_frac": (lowr if side > 0 else up) / z,
              "sig_body_with_trade": int(np.sign(bar.bc - bar.bo) * side)}

        tgt = side * (t.target - t.entry) / PIP
        f |= {"stop_pips": t.risk_pips, "stop_atr": t.risk_pips / atr, "target_pips": tgt, "rr": tgt / t.risk_pips}

        close_t = t.signal_close
        h4c = self.h4.bc[self.h4.index <= close_t - 4 * H]
        d1c = ctx.d1.c[ctx.d1.index < day]
        for name, series in (("h4", h4c), ("d1", d1c)):
            tr = trend(series.iloc[-75:])
            f |= {f"{name}_{k}": v for k, v in tr.items()}
            f[f"{name}_trade_align"] = tr["trend"] * side  # +1 with, -1 against, 0 flat
            f[f"{name}_vs_sma75_align"] = np.sign(tr["vs_sma75"]) * side

        step = 50 * PIP
        for name, px in (("entry", t.entry), ("level", t.level)):
            f[f"round50_dist_{name}_pips"] = abs(px - round(px / step) * step) / PIP

        before = h1[(h1.day == day) & (h1.index < t.signal_bar)]
        if t.method == "ORB":
            before = before[before.index.hour >= 7]
        upper = t.level == (ctx.asia.hi.get(date) if t.method == "ORB" else ctx.prev.ph.get(day))
        f["level_touches_before"] = int((before.bh >= t.level).sum() if upper else (before.bl <= t.level).sum())

        lon_open = (date + 8 * H).tz_localize(LONDON).tz_convert("UTC").tz_localize(None)
        f["min_since_london_open"] = (t.entry_time - lon_open).total_seconds() / 60

        c = mkt.bc[max(0, i - 31):i]
        ts = mkt.ts[max(0, i - 31):i]
        c = c[ts >= np.datetime64(t.entry_time - pd.Timedelta(minutes=31))]
        f["rv30_pips"] = float(np.sqrt(np.sum(np.diff(c) ** 2)) / PIP) if len(c) >= 20 else np.nan

        if t.entry_time < EVENTS_FROM:
            f["event"] = "unknown"
        else:
            e = self.events
            end_of_day = (day + 17 * H).tz_localize(NY).tz_convert("UTC").tz_localize(None)
            near = ((e >= t.entry_time - 2 * H) & (e <= t.entry_time + 2 * H)).any()
            later = ((e > t.entry_time + 2 * H) & (e < end_of_day)).any()
            f["event"] = "within_2h" if near else "later_today" if later else "none"

        pdir = ctx.prev.pdir.get(day, np.nan)
        f |= {"prev_day_dir": pdir, "prev_day_dir_align": pdir * side,
              "week_gap_pips": self.week_gap.get(day - pd.Timedelta(days=day.weekday()), np.nan)}
        return f

    def post(self, t) -> dict:
        """MAE/MFE on the exit-side quote.  Stop bar: its favourable extreme is not credited."""
        mkt, i, k, side = self.mkt, t.i_entry, t.i_exit, t.side
        lo, hi = (mkt.bl, mkt.bh) if side > 0 else (mkt.al, mkt.ah)
        op = mkt.bo if side > 0 else mkt.ao
        adv = side * ((lo if side > 0 else hi)[i:k + 1] - t.entry) / PIP
        fav = side * ((hi if side > 0 else lo)[i:k + 1] - t.entry) / PIP
        exit_move = side * (t.exit_price - t.entry) / PIP
        if t.exit_reason in ("stop", "lock"):
            adv[-1], fav[-1] = exit_move, side * (op[k] - t.entry) / PIP
        elif t.exit_reason == "target":
            fav[-1] = exit_move
        elif t.exit_reason == "time":
            adv[-1] = fav[-1] = exit_move
        mae, mfe = max(0.0, -adv.min()), max(0.0, fav.max())

        def mins(x):
            return float((mkt.ts[i + x] - mkt.ts[i]) / np.timedelta64(1, "m"))
        return {"post_mae_pips": mae, "post_mfe_pips": mfe, "post_mae_R": mae / t.risk_pips,
                "post_mfe_R": mfe / t.risk_pips, "post_min_to_mae": mins(int(adv.argmin())),
                "post_min_to_mfe": mins(int(fav.argmax())), "post_min_in_trade": mins(k - i),
                "post_exit_reason": t.exit_reason, "post_exit_time": t.exit_time,
                "post_exit_price": t.exit_price, "post_pips": t.pips, "post_R": t.R,
                "post_result": "win" if t.pips > 0 else "loss"}

    def table(self, trades: pd.DataFrame) -> pd.DataFrame:
        rows = []
        for t in trades.itertuples(index=False):
            ident = {k: getattr(t, k) for k in ("method", "day", "signal_bar", "entry_time", "side",
                                                 "level", "entry", "stop", "target")}
            rows.append(ident | self.known(t) | self.post(t))
        return pd.DataFrame(rows)
