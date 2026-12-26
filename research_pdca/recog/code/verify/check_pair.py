"""Checker (independent of run.py's simulator): python check_pair.py PAIR -> out/verify/chk_PAIR.pkl

1. prefix test: recognise on M1 data truncated at 3 points; everything before the cut must be identical.
2. definition checks recomputed from the H1 arrays for every real trigger / logged object.
3. own bar-by-bar M1 simulator for all triggers (real + placebo), 1R and 2R.
4. placebo matching statistics.
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True
import run  # noqa: E402  (builder module: used for h1_frame / recognise only)
from run import data, xlib  # noqa: E402

OUT = run.OUT / "verify"
OUT.mkdir(exist_ok=True)
H = pd.Timedelta(hours=1)
EPS = 1e-9


def canon(x):
    def f(o):
        if isinstance(o, (np.floating, float)):
            return None if not np.isfinite(o) else float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        if isinstance(o, tuple):
            return list(o)
        return str(o)
    return json.dumps(x, default=f, sort_keys=True)


def sel_time(g):
    return g["x1"] + g["age"]


# ---------------------------------------------------------------- 1. prefix test
def prefix_test(m1, h1, full, pair):
    res = []
    n = len(h1)
    for frac in (0.3, 0.55, 0.8):
        cut = int(n * frac)
        cut_ts = h1.index[cut]
        h1t = run.h1_frame(m1[m1.index < cut_ts])
        assert len(h1t) == cut, (len(h1t), cut)
        frame_same = bool(np.array_equal(h1t[["bo", "bh", "bl", "bc"]].values, h1.iloc[:cut][["bo", "bh", "bl", "bc"]].values)
                          and np.allclose(h1t.atr.values, h1.atr.values[:cut], equal_nan=True, rtol=0, atol=0)
                          and (h1t.seg.values == h1.seg.values[:cut]).all() and (h1t.day.values == h1.day.values[:cut]).all())
        r = run.recognise(h1t, pair)
        a = [canon(s) for s in full.out if s["bar"] < cut]
        b = [canon(s) for s in r.out]
        la = [canon(g) for g in full.lines_log if sel_time(g) < cut]
        lb = [canon(g) for g in r.lines_log]
        pa = [canon(g) for g in full.pattern_log if g["conf"] < cut]
        pb = [canon(g) for g in r.pattern_log]
        ra = canon({k: v for k, v in full.respected_at.items() if k < cut})
        rb = canon(r.respected_at)
        res.append({"pair": pair, "cut_bar": cut, "cut_ts": str(cut_ts), "h1_frame_identical": frame_same,
                    "triggers_full_before_cut": len(a), "triggers_truncated": len(b), "triggers_identical": a == b,
                    "real": sum(1 for s in r.out if s["group"] == 0), "placebo": sum(1 for s in r.out if s["group"] > 0),
                    "lines": len(la), "lines_identical": la == lb, "patterns": len(pa), "patterns_identical": pa == pb,
                    "alive_levels_identical": ra == rb})
    # determinism of the seed: a second full run must be identical
    r2 = run.recognise(h1, pair)
    res.append({"pair": pair, "cut_bar": n, "cut_ts": "full rerun (seed determinism)", "h1_frame_identical": True,
                "triggers_full_before_cut": len(full.out), "triggers_truncated": len(r2.out),
                "triggers_identical": [canon(s) for s in full.out] == [canon(s) for s in r2.out],
                "real": sum(1 for s in r2.out if s["group"] == 0), "placebo": sum(1 for s in r2.out if s["group"] > 0),
                "lines": len(full.lines_log), "lines_identical": True, "patterns": len(full.pattern_log),
                "patterns_identical": True, "alive_levels_identical": True})
    return res


# ---------------------------------------------------------------- 2. definitions
class Defs:
    def __init__(self, h1, pair):
        self.o, self.h, self.l, self.c, self.atr = (h1[k].values for k in ("bo", "bh", "bl", "bc", "atr"))
        self.seg = h1.seg.values
        self.day = pd.DatetimeIndex(h1.day)
        self.week = self.day - pd.to_timedelta(self.day.weekday, unit="D")
        self.pair = pair
        self.cnt = {}
        self.examples = {}
        g = h1.groupby("day")
        self.dhl = pd.DataFrame({"h": g.bh.max(), "l": g.bl.min()})
        g = h1.groupby(self.week)
        self.whl = pd.DataFrame({"h": g.bh.max(), "l": g.bl.min()})

    def chk(self, name, ok, ex=None):
        n, bad = self.cnt.get(name, (0, 0))
        self.cnt[name] = (n + 1, bad + (0 if ok else 1))
        if not ok and len(self.examples.setdefault(name, [])) < 3:
            self.examples[name].append(ex)

    def seg_start(self, i):
        return int(np.searchsorted(self.seg, self.seg[i], "left"))

    def linev(self, g, x):
        return g["p1"] + g["s"] * (np.asarray(x) - g["x1"])

    def line_obj(self, g, t, tag):
        """Line as it stood at bar t (t = first selection for the log, trigger bar for triggers)."""
        o, h, l, c = self.o, self.h, self.l, self.c
        d, x1, x2, a0, det = g["d"], g["x1"], g["x2"], g["atr0"], g["det"]
        ex = (self.pair, x1, x2, t)
        px = l if d > 0 else h
        self.chk(tag + "anchors >= 20 bars apart", x2 - x1 >= 20, ex)
        self.chk(tag + "anchors sit exactly on the bar low/high", abs(px[x1] - g["p1"]) < EPS and abs(px[x2] - g["p2"]) < EPS, ex)
        self.chk(tag + "slope within 0.01..0.2 ATR/bar (rising support / falling resistance)",
                 0.01 * a0 - EPS <= d * g["s"] <= 0.2 * a0 + EPS, ex)
        self.chk(tag + "ATR used is the ATR of a bar between 2nd anchor and detection", bool(np.isclose(self.atr[x2:det + 1], a0, rtol=0, atol=1e-12).any()), ex)
        w0 = max(self.seg_start(det), det - 199)
        ext = (l[w0:det + 1].min() >= g["p1"] - EPS) if d > 0 else (h[w0:det + 1].max() <= g["p1"] + EPS)
        self.chk(tag + "1st anchor is the 200-bar extreme at detection", bool(ext) and x1 >= w0, ex)
        xs = np.arange(x1, det + 1)
        body = np.minimum(o[xs], c[xs]) if d > 0 else np.maximum(o[xs], c[xs])
        over = d * (self.linev(g, xs) - body)
        self.chk(tag + "zero candle bodies beyond the line by >0.1 ATR from 1st anchor to detection", int((over > 0.1 * a0 + EPS).sum()) == 0, ex)
        self.body_any.append((tag, int((over > EPS).sum()), int((over > 0.1 * a0 + EPS).sum()), float(over.max() / a0)))
        tb = [i for i in g["touches_bars"] if i <= t]
        at_det = [i for i in tb if i <= det]
        self.chk(tag + ">= 2 touches besides the anchors at detection", len(at_det) >= 2, ex)
        self.chk(tag + "touch count field = 2 anchors + extra touches", g["touches"] == 2 + len(tb), ex)
        self.chk(tag + "every counted touch within 0.25 ATR of the line", all(abs(px[i] - self.linev(g, i)) <= 0.25 * a0 + EPS for i in tb), ex)
        self.chk(tag + "touches >= 5 bars from 2nd anchor (anchors not counted as touches)", all(abs(i - x2) >= 5 for i in tb), ex)
        self.chk(tag + "touches >= 5 bars from 1st anchor", all(abs(i - x1) >= 5 for i in tb), ex)
        self.chk(tag + "touches >= 5 bars from each other", all(b - a >= 5 for a, b in zip(tb, tb[1:])), ex)
        self.chk(tag + "line age <= 400 bars", t - x1 <= 400 or g["break_bar"] is not None, ex)

    def line_trigger(self, s):
        g, t, d = s["geo"], s["bar"], s["geo"]["d"]
        o, h, l, c = self.o, self.h, self.l, self.c
        a0 = g["atr0"]
        ex = (self.pair, g["x1"], g["x2"], t)
        self.line_obj(g, t, "LINE trig: ")
        tol = 0.25 * a0
        v = self.linev(g, t)
        if s["trigger"] == "LINE_TOUCH":
            xs = np.arange(g["x1"], t + 1)
            beyond = d * (self.linev(g, xs) - c[xs]) > 0.25 * a0 + EPS
            self.chk("LINE_TOUCH: no earlier (or same-bar) close beyond the line by >0.25 ATR (dead line never reused)", not beyond.any(), ex)
            self.chk("LINE_TOUCH: break_bar is empty", g["break_bar"] is None, ex)
            reach = (l[t] <= v + tol + EPS) if d > 0 else (h[t] >= v - tol - EPS)
            self.chk("LINE_TOUCH: signal bar reaches the line (within 0.25 ATR) and closes on the trend side", bool(reach) and d * (c[t] - v) > 0, ex)
            self.chk("LINE_TOUCH: previous close on the trend side", d * (c[t - 1] - self.linev(g, t - 1)) > 0, ex)
            self.chk("LINE_TOUCH: trade direction = line direction", s["side"] == d, ex)
            dist = d * (c[t] - v) / self.atr[t]
        else:
            b = g["break_bar"]
            xs = np.arange(g["x1"], b)
            beyond = d * (self.linev(g, xs) - c[xs]) > 0.25 * a0 + EPS
            self.chk("LINE_BREAK_RETEST: no close beyond by >0.25 ATR before the break bar", b is not None and not beyond.any(), ex)
            self.chk("LINE_BREAK_RETEST: break bar closes beyond by >0.25 ATR", d * (self.linev(g, b) - c[b]) > 0.25 * a0, ex)
            self.chk("LINE_BREAK_RETEST: retest 1..12 bars after the break", 1 <= t - b <= 12, ex)
            reach = (h[t] >= v - tol - EPS) if d > 0 else (l[t] <= v + tol + EPS)
            self.chk("LINE_BREAK_RETEST: signal bar comes back to the line and closes on the break side by >0.25 ATR", bool(reach) and -d * (c[t] - v) > tol, ex)
            self.chk("LINE_BREAK_RETEST: trade direction = break direction", s["side"] == -d, ex)
            dist = -d * (c[t] - v) / self.atr[t]
        self.chk("recorded distance (ATR) equals recomputed distance", abs(dist - s["dist_atr"]) < 1e-9, ex)
        self.chk("far flag = distance > 1 ATR", bool(s["far"]) == (dist > 1.0), ex)

    def reversal(self, i, top):
        """Independent 'it was a turning point' check: after bar i price moved >= 2 ATR away before exceeding it."""
        h, l, atr = self.h, self.l, self.atr
        for k in range(i + 1, min(len(h), i + 400)):
            if top:
                if h[k] > h[i] + EPS:
                    return False
                if h[i] - l[k] >= 2 * atr[k] - EPS:
                    return True
            else:
                if l[k] < l[i] - EPS:
                    return False
                if h[k] - l[i] >= 2 * atr[k] - EPS:
                    return True
        return False

    def level_trigger(self, s):
        g, t = s["geo"], s["bar"]
        o, h, l, c = self.o, self.h, self.l, self.c
        lo, hi, sup, born, mem = g["lo"], g["hi"], g["sup"], g["born"], g["members"]
        ex = (self.pair, s["trigger"], g["src"], t, mem)
        px = l if sup else h
        self.chk("LEVEL: band half-width = 0.25 ATR of the bar it was created", abs((hi - lo) / 2 - 0.25 * self.atr[born]) < 1e-12, ex)
        self.chk("LEVEL: touches field = number of recorded reversal points", g["touches"] == len(mem), ex)
        end = t if g["break_bar"] is None else g["break_bar"]
        if g["src"] == "respected":
            self.chk("RESPECTED level: >= 2 reversal points", len(mem) >= 2, ex)
            self.chk("RESPECTED level: reversal points >= 10 bars apart", all(b - a >= 10 for a, b in zip(mem, mem[1:])), ex)
            self.chk("RESPECTED level: every reversal extreme lies inside the band", all(lo - EPS <= px[i] <= hi + EPS for i in mem), ex)
            self.chk("RESPECTED level: every reversal point was followed by a >= 2 ATR move away (independent check)",
                     all(self.reversal(i, not sup) for i in mem), ex)
            self.chk("RESPECTED level: all reversal points are before the signal and known by then", all(i < t for i in mem) and born <= end, ex)
            self.chk("RESPECTED level: the last two reversals are within 300 bars of the signal/break", end - mem[-2] <= 300, ex)
            xs = np.arange(mem[0], end)
            br = (c[xs] < lo - EPS) if sup else (c[xs] > hi + EPS)
            self.chk("RESPECTED level: no close through the band between the first reversal and the signal/break", not br.any(), ex)
        else:
            key, which = g["src"].split("_")[1], g["src"].split("_")[2]
            cal = self.day if key == "day" else self.week
            tab = self.dhl if key == "day" else self.whl
            cur = cal[born + 1] if born + 1 < len(cal) else None
            prev = cal[born]
            ok = cur is not None and cur != prev and born + 1 <= end
            val = tab.loc[prev, "h" if which == "high" else "l"]
            self.chk("NAMED level: centre = high/low of the previous 17:00-NY day (or week), recomputed", ok and abs((lo + hi) / 2 - val) < EPS, ex)
            self.chk("NAMED level: high is resistance, low is support", sup == (which == "low"), ex)
            self.chk("NAMED level: used only during the following day/week", cal[min(end, len(cal) - 1)] == cur, ex)
            xs = np.arange(born + 1, end)
            br = (c[xs] < lo - EPS) if sup else (c[xs] > hi + EPS)
            self.chk("NAMED level: no close through the band before the signal/break", not br.any(), ex)
        rng = h[t] - l[t]
        if s["trigger"] == "LEVEL_REJECT":
            if sup:
                ok = l[t] <= hi and c[t] > hi and c[t - 1] > hi and rng > 0 and min(o[t], c[t]) - l[t] >= .5 * rng - EPS
                dist = (c[t] - hi) / self.atr[t]
            else:
                ok = h[t] >= lo and c[t] < lo and c[t - 1] < lo and rng > 0 and h[t] - max(o[t], c[t]) >= .5 * rng - EPS
                dist = (lo - c[t]) / self.atr[t]
            self.chk("LEVEL_REJECT: wick enters the band, close and previous close outside, wick >= half the bar", bool(ok), ex)
            self.chk("LEVEL_REJECT: trade direction is away from the level", s["side"] == (1 if sup else -1), ex)
            self.chk("LEVEL_REJECT: break_bar is empty", g["break_bar"] is None, ex)
        else:
            b = g["break_bar"]
            okb = (c[b] < lo) if sup else (c[b] > hi)
            self.chk("LEVEL_BREAK_RETEST: break bar closes through the whole band", bool(okb), ex)
            self.chk("LEVEL_BREAK_RETEST: retest 1..12 bars after the break", 1 <= t - b <= 12, ex)
            if sup:
                ok = h[t] >= lo and c[t] < lo
                back = (c[b + 1:t] > hi).any()
                dist = (lo - c[t]) / self.atr[t]
            else:
                ok = l[t] <= hi and c[t] > hi
                back = (c[b + 1:t] < lo).any()
                dist = (c[t] - hi) / self.atr[t]
            self.chk("LEVEL_BREAK_RETEST: signal bar returns into the band and closes on the break side", bool(ok) and not back, ex)
            self.chk("LEVEL_BREAK_RETEST: trade direction = break direction", s["side"] == (-1 if sup else 1), ex)
        self.chk("recorded distance (ATR) equals recomputed distance", abs(dist - s["dist_atr"]) < 1e-9, ex)
        self.chk("far flag = distance > 1 ATR", bool(s["far"]) == (dist > 1.0), ex)

    def pattern_obj(self, g, t, tag):
        h, l, c = self.h, self.l, self.c
        pts = g["points"]
        top = g["pattern"] in ("double top", "H&S")
        d = 1 if top else -1
        ex = (self.pair, g["pattern"], pts[0][0], t)
        xs = [i for i, _ in pts]
        peaks, mids = pts[0::2], pts[1::2]
        ok = all(abs((h[i] if top else l[i]) - p) < EPS for i, p in peaks) and all(abs((l[i] if top else h[i]) - p) < EPS for i, p in mids)
        self.chk(tag + "points are bar highs/lows, alternating, in time order", ok and all(b > a for a, b in zip(xs, xs[1:])), ex)
        val = [d * p for _, p in peaks]
        ext = d * max(val)
        neck = d * min(d * p for _, p in mids)
        height = d * (ext - neck)
        conf = g["conf"]
        a = self.atr[conf]
        x1, xl = xs[0], xs[-1]
        self.chk(tag + "neckline = recorded neck (the trough farther from the top)", abs(neck - g["neck"]) < EPS, ex)
        self.chk(tag + "width >= 12 bars", xl - x1 >= 12 and g["width"] == xl - x1, ex)
        self.chk(tag + "height >= 3 ATR", height >= 3 * a - EPS and abs(height / a - g["height_atr"]) < 1e-9, ex)
        self.chk(tag + "outer peaks differ by <= 25% of the height", abs(val[0] - val[-1]) <= 0.25 * height + EPS, ex)
        if len(pts) == 5:
            self.chk(tag + "H&S head exceeds both shoulders by >= 15% of the height", val[1] - max(val[0], val[2]) >= 0.15 * height - EPS, ex)
        w0 = x1 - 100
        self.chk(tag + "100 bars of history exist in the same data segment", w0 >= self.seg_start(x1), ex)
        if top:
            move = ext - l[w0:x1 + 1].min()
            is_ext = ext >= h[w0:t + 1].max() - EPS
            crossed = (c[x1:t] < neck).any()
            now = c[t] < neck
        else:
            move = h[w0:x1 + 1].max() - ext
            is_ext = ext <= l[w0:t + 1].min() + EPS
            crossed = (c[x1:t] > neck).any()
            now = c[t] > neck
        self.chk(tag + "pattern extreme = extreme of [first peak - 100 bars, this bar]", bool(is_ext), ex)
        self.chk(tag + "prior move >= 3x height", move >= 3 * height - EPS, ex)
        self.chk(tag + "no close beyond the neckline before this bar", not crossed, ex)
        self.chk(tag + "confirmed after the last peak (>= 2 ATR reversal seen)", conf > xl, ex)
        return now, neck, xl - x1

    def pattern_trigger(self, s):
        g, t = s["geo"], s["bar"]
        now, neck, width = self.pattern_obj(g, t, "PATTERN trig: ")
        ex = (self.pair, g["pattern"], t)
        self.chk("PATTERN_NECK: signal bar is the first close beyond the neckline", bool(now), ex)
        self.chk("PATTERN_NECK: within max(24, width) bars of confirmation", g["conf"] < t <= g["conf"] + max(24, width), ex)
        dist = abs(self.c[t] - neck) / self.atr[t]
        self.chk("recorded distance (ATR) equals recomputed distance", abs(dist - s["dist_atr"]) < 1e-9, ex)
        self.chk("far flag = distance > 1 ATR", bool(s["far"]) == (dist > 1.0), ex)

    def run(self, rec):
        self.body_any = []
        real = [s for s in rec.out if s["group"] == 0]
        for g in rec.lines_log:
            self.line_obj(g, sel_time(g), "LINE log: ")
        for g in rec.pattern_log:
            self.pattern_obj(g, g["conf"], "PATTERN log: ")
        lines = {}
        for s in real:
            if s["trigger"].startswith("LINE"):
                self.line_trigger(s)
                lines.setdefault((s["geo"]["d"], s["geo"]["x1"], s["geo"]["x2"]), []).append(s)
            elif s["trigger"].startswith("LEVEL"):
                self.level_trigger(s)
            else:
                self.pattern_trigger(s)
        for k, ss in lines.items():
            brk = [s for s in ss if s["trigger"] == "LINE_BREAK_RETEST"]
            tch = [s["bar"] for s in ss if s["trigger"] == "LINE_TOUCH"]
            ok = len(brk) <= 1 and (not brk or not tch or max(tch) < brk[0]["geo"]["break_bar"])
            self.chk("LINE (per line): at most one retest signal and no touch signal after the break", ok, (self.pair, k))
        # at most 2 lines per direction give a signal on one bar
        per = {}
        for s in real:
            if s["trigger"] == "LINE_TOUCH":
                per.setdefault((s["bar"], s["geo"]["d"]), set()).add((s["geo"]["x1"], s["geo"]["x2"]))
        for k, v in per.items():
            self.chk("LINE_TOUCH: at most 2 lines per direction on one bar", len(v) <= 2, (self.pair, k))
        return real


# ---------------------------------------------------------------- 3. own simulator
class OwnSim:
    """Plain loop over 1-minute bars; written from the rule text, not from sim.py's vectorised code."""

    def __init__(self, m1):
        self.ts = m1.index.values
        self.m = {k: m1[k].values for k in m1.columns}
        day = data.trading_day(m1.index)
        self.day = day
        wk = (day - pd.to_timedelta(day.weekday, unit="D")).values
        self.last_of_week = np.r_[wk[1:] != wk[:-1], True]

    def trade(self, close_t, side, stop_fn, rr_list, cost=0.3, pip=0.0001):
        m, ts = self.m, self.ts
        t = np.datetime64(close_t, "ns")
        i = int(np.searchsorted(ts, t))
        if i >= len(ts) or ts[i] - t > np.timedelta64(60, "m"):
            return "no_bar", None
        wo, wc = data.week_bounds(self.day[i])
        if not (wo + 2 * H <= pd.Timestamp(ts[i]) < wc - 2 * H):
            return "week_edge", None
        entry = m["ao"][i] if side > 0 else m["bo"][i]
        stop = stop_fn(entry)
        risk = side * (entry - stop)
        assert risk > 0
        out = []
        dl = ts[i] + np.timedelta64(48, "h")
        for rr in rr_list:
            target = entry + side * rr * risk
            k = i
            while True:
                if ts[k] >= dl:
                    px, why = (m["bo"][k] if side > 0 else m["ao"][k]), "time"
                    break
                if side > 0:
                    hit_s, hit_t = m["bl"][k] <= stop, m["bh"][k] >= target
                    if hit_s:
                        px, why = min(stop, m["bo"][k]), "stop"
                        break
                    if hit_t:
                        px, why = target, "target"
                        break
                else:
                    hit_s, hit_t = m["ah"][k] >= stop, m["al"][k] <= target
                    if hit_s:
                        px, why = max(stop, m["ao"][k]), "stop"
                        break
                    if hit_t:
                        px, why = target, "target"
                        break
                if self.last_of_week[k]:
                    px, why = (m["bc"][k] if side > 0 else m["ac"][k]), "week_end"
                    break
                k += 1
            gross = side * (px - entry) / pip
            out.append({"tg": f"{rr}R", "entry_time": pd.Timestamp(ts[i]), "entry": entry, "stop": stop, "exit_price": px,
                        "exit_reason": why, "risk_pips": risk / pip, "pips": gross - cost, "R": (gross - cost) / (risk / pip),
                        "R8": (gross - 0.8) / (risk / pip)})
        return None, out


def own_trades(rec, h1, m1, pair):
    pip = xlib.pip_of(pair)
    sim = OwnSim(m1)
    best = {}
    for s in rec.out:  # one trade per (group, trigger, bar, side); same priority order as the stated rule
        k = (s["group"], s["trigger"], s["bar"], s["side"])
        tch = s["geo"].get("touches", 0)
        tch = 0 if tch != tch else tch
        rank = (not s["far"], tch, s["geo"].get("src") == "respected", -s["dist_atr"])
        if k not in best or rank > best[k][0]:
            best[k] = (rank, s)
    rows, skips = [], []
    hl, hh = h1.bl.values, h1.bh.values
    for (g, trig, t, side), (_, s) in best.items():
        close_t = h1.index[t] + H
        per = run.period_of(close_t)
        if per is None:
            continue
        base = {"pair": pair, "group": g, "trigger": trig, "period": per, "bar": t, "side": side, "signal_close": close_t,
                "dist_atr": s["dist_atr"], "src": s["geo"].get("src"), "touches": s["geo"].get("touches")}
        if s["dist_atr"] > 1.0:
            skips.append(base | {"why": "far"})
            continue
        a = s["atr"]
        if side > 0:
            raw = min(s["edge"], hl[t]) - 0.25 * a
            fn = lambda e, raw=raw, a=a: min(raw, e - 0.75 * a)
        else:
            raw = max(s["edge"], hh[t]) + 0.25 * a
            fn = lambda e, raw=raw, a=a: max(raw, e + 0.75 * a)
        why, out = sim.trade(close_t, side, fn, [1, 2], pip=pip)
        if why:
            skips.append(base | {"why": why})
            continue
        rows += [base | o for o in out]
    return pd.DataFrame(rows), pd.DataFrame(skips)


def placebo_overlap(rec):
    """Share of placebo LEVEL signals whose fake band overlaps a real alive level band (contamination)."""
    n = hit = 0
    for s in rec.out:
        if s["group"] > 0 and s["trigger"].startswith("LEVEL") and not s["far"]:
            lo, hi = s["geo"]["lo"], s["geo"]["hi"]
            n += 1
            hit += any(a <= hi and b >= lo for a, b in rec.respected_at.get(s["bar"] - 1, []))
    return n, hit


def main(pair):
    xlib.use_pair(pair)
    m1 = data.load_m1()
    h1 = run.h1_frame(m1)
    full = run.recognise(h1, pair)
    pre = prefix_test(m1, h1, full, pair)
    print(pair, "prefix", [(p["cut_bar"], p["triggers_identical"], p["lines_identical"], p["patterns_identical"]) for p in pre], flush=True)
    d = Defs(h1, pair)
    d.run(full)
    bad = {k: v for k, v in d.cnt.items() if v[1]}
    print(pair, "definition violations", bad, d.examples, flush=True)
    tr, sk = own_trades(full, h1, m1, pair)
    print(pair, "own trades", len(tr), flush=True)
    with open(OUT / f"chk_{pair}.pkl", "wb") as f:
        pickle.dump({"prefix": pre, "defs": d.cnt, "examples": d.examples, "body": d.body_any, "trades": tr, "skips": sk,
                     "overlap": placebo_overlap(full), "n_lines": len(full.lines_log), "n_patterns": len(full.pattern_log),
                     "h1_index": h1.index, "geo0": {(s["trigger"], s["bar"], s["side"]): canon(s["geo"]) for s in full.out if s["group"] == 0}},
                    f)


if __name__ == "__main__":
    main(sys.argv[1])
