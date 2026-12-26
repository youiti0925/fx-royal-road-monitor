"""Royal-road grounds G1-G8 and entry variants G6/G7 for ORB signals.  Existing code is imported, never edited.
Everything is computed from the 1-minute frame handed in, so a truncated frame gives the prefix test.
Only data/ohlc/fxcm_m1 is read (through xlib's default paths)."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PDCA_OPEN_CONFIRM"] = "1"
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "research_pdca" / "code" / "xpair"), str(ROOT / "research_pdca" / "recog" / "code"),
                str(ROOT / "src")]

import numpy as np
import pandas as pd

import xlib
from xlib import data, features, methods, sim
import rec
from run import h1_frame
from fx_monitor.market.bars import BarArray
from fx_monitor.structure.waves import WaveParams, compute_waves, last_confirmed_pivots

rec.N_PLACEBO = 0  # real objects only; fakes never feed back into real objects
OUT = ROOT / "research_pdca" / "royal" / "out"
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
RULES = ["original", "frozen"]
SPANS = {"TRAIN": (pd.Timestamp("2022-01-01"), pd.Timestamp("2024-01-01")),
         "TEST": (pd.Timestamp("2024-01-01"), pd.Timestamp("2025-07-01")),
         "LATE": (pd.Timestamp("2025-07-01"), pd.Timestamp("2027-01-01"))}
H = pd.Timedelta(hours=1)
M15 = pd.Timedelta(minutes=15)
D = pd.Timedelta(days=1)
WAVE = WaveParams(use_gap_rule=False)


class Rec(rec.Recogniser):
    """Adds snapshots; the recognition itself is unchanged."""

    def run(self):
        self.levsnap, self.linesnap = {}, {}
        return super().run()

    def level_triggers(self, t):
        # levels alive going into bar t (the bar that may break them)
        self.levsnap[t] = [(v.c - v.hw, v.c + v.hw, v.c, v.src) for v in self.levels[0]
                           if not v.dead and v.brk is None and not (v.src == "respected" and t > v.expiry) and v.born < t]
        super().level_triggers(t)

    def line_step(self, t, sw):
        super().line_step(t, sw)
        alive = [x for x in self.lines[0] if x.brk is None]
        sel = []
        for d in (1, -1):  # same choice rule as line_eval: steepest first, LN_K per direction, distinct
            chosen = []
            for ln in sorted((x for x in alive if x.d == d), key=lambda x: -d * x.s / x.a):
                if len(chosen) < rec.LN_K and all(abs(self.lv(ln, t) - self.lv(q, t)) > .5 * ln.a for q in chosen):
                    chosen.append(ln)
            sel += chosen
        self.linesnap[t] = ([(ln.d, self.lv(ln, t)) for ln in sel], [ln.d for ln in self.lines[0] if ln.brk == t])


class Zig:
    def __init__(self, tf, t_open, t_close, o, h, l, c, pip):
        sec = lambda x: np.asarray(x, dtype="datetime64[s]").astype(np.int64)
        self.t_close = np.asarray(t_close, dtype="datetime64[ns]")
        self.bars = BarArray(tf, sec(t_open), sec(t_close), *(np.asarray(a, float) for a in (o, h, l, c)),
                             np.ones(len(c), np.int32))
        self.ws = compute_waves(self.bars, pip, WAVE)

    def dow(self, n):
        """State using the first n (completed) bars: +1, -1, 0 mixed, None unknown."""
        if n <= 0:
            return None
        hs = last_confirmed_pivots(self.ws, n - 1, 0, "H", 2, skip_warmup=False)
        ls = last_confirmed_pivots(self.ws, n - 1, 0, "L", 2, skip_warmup=False)
        if len(hs) < 2 or len(ls) < 2:
            return None
        h2, h1 = hs[0].price, hs[1].price  # newest first
        l2, l1 = ls[0].price, ls[1].price
        return 1 if (h2 > h1 and l2 > l1) else -1 if (h2 < h1 and l2 < l1) else 0


class Pair:
    def __init__(self, pair, m1=None):
        xlib.use_pair(pair)
        self.pair, self.pip = pair, xlib.pip_of(pair)
        self.mkt = mkt = sim.Market(m1)
        self.ctx = ctx = methods.Context(mkt)
        self.h1 = h1 = h1_frame(mkt.m1)
        self.rec = Rec(h1.bo.values, h1.bh.values, h1.bl.values, h1.bc.values, h1.atr.values,
                       pd.DatetimeIndex(h1.day), h1.seg.values, PAIRS.index(pair))
        self.rec.run()
        self.necks = [(o["bar"], o["side"]) for o in self.rec.out if o["group"] == 0 and o["trigger"] == "PATTERN_NECK"]
        h4 = data.resample(mkt.m1, "4h")
        self.h4z = Zig("H4", h4.index.values, (h4.index + 4 * H).values, h4.bo, h4.bh, h4.bl, h4.bc, self.pip)
        d1 = ctx.d1
        self.d1z = Zig("D1", d1.index.values, (d1.index + D).values, d1.o, d1.h, d1.l, d1.c, self.pip)
        c = h4.bc
        self.h4c, self.s20, self.s75 = c.values, c.rolling(20).mean().values, c.rolling(75).mean().values
        wk = h1.day - pd.to_timedelta(h1.day.dt.weekday, unit="D")
        g = h1.groupby(wk)
        self.week = pd.DataFrame({"h": g.bh.max(), "l": g.bl.min()})
        self.h1r = (ctx.h1.bh - ctx.h1.bl) / sim.PIP
        self.m15 = data.resample(mkt.m1, "15min")
        e = pd.read_csv(ROOT / "owner_inputs" / "history_events_long.csv")
        e = e[e.currency.isin([pair[:3], pair[3:]])]
        self.events = pd.DatetimeIndex(sorted(set(pd.to_datetime(e.ts_utc, utc=True).dt.tz_localize(None))))

    def signals(self, rule):
        """ORB signals; frozen = skip Monday, bar <= 10:00, break-bar range percentile >= 80 (undefined = take)."""
        xlib.use_pair(self.pair)
        if rule == "original":
            return methods.orb_signals(self.ctx)
        out = []
        r = self.h1r
        for s in methods.orb_signals(self.ctx, last_signal_hour=10, skip_monday=True):
            t = s["meta"]["signal_bar"]
            p = features.pct(r[(r.index >= t - 60 * D) & (r.index < t)].values, r.at[t])
            if p >= 80 or np.isnan(p):
                out.append(s)
        return out

    def grounds(self, s):
        T, side, t_bar, date = s["signal_close"], s["side"], s["meta"]["signal_bar"], s["meta"]["day"]
        h1, pip = self.h1, self.pip
        i = h1.index.get_loc(t_bar)
        a, c, edge = h1.atr.iat[i], h1.bc.iat[i], s["meta"]["level"]
        risk = side * (c - s["stop"])
        g = {}
        # G1: completed bars only (H4 closed by T; D1 labelled before the signal bar's trading day)
        n4 = int(np.searchsorted(self.h4z.t_close, np.datetime64(T, "ns"), "right"))
        nd = int(self.ctx.d1.index.searchsorted(h1.day.iat[i]))
        word = lambda st: "unknown" if st is None else "with" if st == side else "against" if st == -side else "mixed"
        g["G1_h4"], g["G1_d1"] = word(self.h4z.dow(n4)), word(self.d1z.dow(nd))
        g["G1_both"] = g["G1_h4"] if g["G1_h4"] == g["G1_d1"] and g["G1_h4"] in ("with", "against") else "mixed"
        # G2
        k = n4 - 1
        sg = lambda x: "unknown" if not np.isfinite(x) else "with" if side * x > 0 else "against"
        g["G2_sma20"] = sg(self.h4c[k] - self.s20[k]) if k >= 0 else "unknown"
        g["G2_sma75"] = sg(self.h4c[k] - self.s75[k]) if k >= 0 else "unknown"
        g["G2_slope"] = sg(self.s20[k] - self.s20[k - 3]) if k >= 3 else "unknown"
        parts = {g["G2_sma20"], g["G2_sma75"], g["G2_slope"]}
        g["G2"] = "with" if parts == {"with"} else "against" if parts == {"against"} else "mixed"
        # G3
        levels = self.rec.levsnap.get(i, [])
        watched = [(lo, hi, ctr) for lo, hi, ctr, src in levels if src == "respected"]
        prev = []
        if date in self.ctx.prev.index:
            prev += [self.ctx.prev.at[date, "ph"], self.ctx.prev.at[date, "pl"]]
        day = h1.day.iat[i]
        monday = day - pd.Timedelta(days=day.weekday())
        if monday - 7 * D in self.week.index:
            prev += [self.week.at[monday - 7 * D, "h"], self.week.at[monday - 7 * D, "l"]]
        watched_all = watched + [(x, x, x) for x in prev if np.isfinite(x)]
        g["G3_broke"] = "yes" if any(abs(ctr - edge) <= .5 * a and (c > hi if side > 0 else c < lo)
                                     for lo, hi, ctr in watched_all) else "no"

        def room(objs):
            d = [max(0.0, side * ((lo if side > 0 else hi) - c)) for lo, hi, _ in objs
                 if (hi >= c if side > 0 else lo <= c)]
            return "blocked" if d and min(d) < risk else "room"
        g["G3_room"] = room(watched)
        g["G3_room_all"] = room([(lo, hi, ctr) for lo, hi, ctr, _ in levels] + [(x, x, x) for x in prev if np.isfinite(x)])
        # G4
        lines, broke = self.rec.linesnap.get(i, ([], []))
        sup = any(d == side and side * (c - v) > 0 and abs(c - v) <= 3 * a for d, v in lines)
        opp = any(d == -side and -side * (c - v) > 0 and abs(c - v) <= 3 * a for d, v in lines)
        g["G4_line"] = "both" if sup and opp else "supports" if sup else "opposes" if opp else "none"
        g["G4_broke"] = "yes" if -side in broke else "no"
        # G5: most recent neckline break within the last 48 H1 bars (signal bar included)
        near = [(b, sd) for b, sd in self.necks if i - 48 < b <= i]
        g["G5"] = "none" if not near else ("with" if max(near)[1] == side else "against")
        # G8
        step = 50 * pip
        q = c / step
        nxt = (np.ceil(q - 1e-7) if side > 0 else np.floor(q + 1e-7)) * step
        g["G8_round"] = "blocked" if abs(nxt - c) <= 10 * pip + 1e-9 else "clear"
        if T < features.EVENTS_FROM:
            g["G8_event"] = "unknown"
        else:
            g["G8_event"] = "yes" if ((self.events > T) & (self.events <= T + 4 * H)).any() else "no"
        g["G8"] = "blocked" if g["G8_round"] == "blocked" or g["G8_event"] == "yes" else "clear"
        flags = [g["G1_both"] == "with", g["G2"] == "with", g["G3_broke"] == "yes", g["G3_room"] == "room",
                 g["G4_line"] == "supports", g["G5"] == "with", g["G8"] == "clear"]
        g["G9"] = int(sum(flags))
        return g

    def retest(self, s):
        """G6: within 6 H1 bars, a bar reaching edge +/- 0.25 ATR that closes outside the range again."""
        side, edge = s["side"], s["meta"]["level"]
        h1 = self.h1
        i = h1.index.get_loc(s["meta"]["signal_bar"])
        a = h1.atr.iat[i]
        for j in range(i + 1, min(i + 7, len(h1))):
            touched = h1.bl.iat[j] <= edge + .25 * a if side > 0 else h1.bh.iat[j] >= edge - .25 * a
            if touched and side * (h1.bc.iat[j] - edge) > 1e-9:
                return {"signal_close": h1.index[j] + H, "side": side, "stop": s["stop"], "target_r": 1.0,
                        "deadline": s["deadline"], "meta": s["meta"]}
        return None

    def m15_confirm(self, s):
        """G7: M15 3-bar swing low formed after the H1 close, higher than the previous 3-bar swing low, then a
        close above the previous M15 bar's high (mirror for shorts), the confirming close within 2 hours."""
        side, T = s["side"], s["signal_close"]
        m = self.m15
        i = self.h1.index.get_loc(s["meta"]["signal_bar"])
        a = self.h1.atr.iat[i]
        x = m.bl.values if side > 0 else -m.bh.values  # mirrored "low"
        hi = m.bh.values if side > 0 else -m.bl.values
        cl = m.bc.values if side > 0 else -m.bc.values
        first = int(m.index.searchsorted(T))
        end = int(m.index.searchsorted(T + 2 * H - M15, "right"))  # bars closing by T+2h
        fractal = lambda p: x[p] < x[p - 1] and x[p] <= x[p + 1]
        swing = None
        for k in range(first + 1, end):
            p = k - 1  # a swing low at p is known at the close of k = p+1
            if p >= first and fractal(p):
                q = next((q for q in range(p - 2, max(p - 200, 0), -1) if fractal(q)), None)
                if q is not None and x[p] > x[q]:
                    swing = p
            if swing is None:
                continue
            if x[k] < x[swing]:
                swing = None
                continue
            if cl[k] > hi[k - 1]:
                mid = s["stop"]
                c = m.bc.values[k]
                sw = side * x[swing]
                stop = side * max(side * sw, side * mid)  # nearer of swing and midpoint
                if side * (c - stop) < .5 * a:
                    stop = c - side * .5 * a
                return {"signal_close": m.index[k] + M15, "side": side, "stop": stop, "target_r": 1.0,
                        "deadline": s["deadline"], "meta": s["meta"]}
        return None
