"""Builds q001..q060.png and key.json. THE TEST-TAKER MUST NOT READ THIS FILE OR key.json."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator, MaxNLocator, FormatStrFormatter
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[2] / "data" / "ohlc" / "fxcm_m1"
LOCK = pd.Timestamp("2025-07-01")  # same CONFIRM lock as code/data.py: nothing at or after this is used
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
BASE = {"EURUSD": (1.08, .0001), "GBPUSD": (1.27, .0001), "USDJPY": (148.0, .01),
        "AUDUSD": (0.66, .0001), "EURJPY": (160.0, .01)}
SEED, N = 20261223, 120
rng = np.random.default_rng(SEED)


def j(x, d):
    return int(x + rng.integers(-d, d + 1))


def u(a, b):
    return float(rng.uniform(a, b))


def candles(sk, turns, noise=1.0):
    """sk: [(bar, level)] from bar 0 to N-1; turns: {bar: +1 peak / -1 trough}. Levels in pattern-height units."""
    o, h, l, c = (np.zeros(N) for _ in range(4))
    prev = sk[0][1]
    step = np.median([abs(b[1] - a[1]) / max(1, b[0] - a[0]) for a, b in zip(sk, sk[1:])])
    for k, ((i0, p0), (i1, p1)) in enumerate(zip(sk, sk[1:])):
        n, amp = i1 - i0, abs(p1 - p0)
        sig = noise * min(.17, max(.06, .40 * amp / np.sqrt(n))) * u(.8, 1.25)
        w = np.r_[0, np.cumsum(rng.standard_t(5, n) * sig * .8)]
        path = p0 + (p1 - p0) * np.arange(n + 1) / n + w - w[-1] * np.arange(n + 1) / n
        lo = p0 if turns.get(i0) == -1 else p1 if turns.get(i1) == -1 else -np.inf
        hi = p0 if turns.get(i0) == 1 else p1 if turns.get(i1) == 1 else np.inf
        for t in range(0 if k == 0 else 1, n + 1):
            i = i0 + t
            cl = path[t] + rng.normal(0, .35 * sig)
            if cl > hi - .03:
                cl = hi - .03 - min(.6 * (cl - hi + .03), .12) - u(0, .02)
            if cl < lo + .03:
                cl = lo + .03 + min(.6 * (lo + .03 - cl), .12) + u(0, .02)
            op = prev + rng.normal(0, .15 * sig)
            op = min(max(op, lo + .015), hi - .015)
            wick = .6 * sig + .3 * step
            top = max(op, cl) + rng.exponential(wick * .6)
            bot = min(op, cl) - rng.exponential(wick * .6)
            top = max(op, cl, min(top, hi - u(.01, .04)))
            bot = min(op, cl, max(bot, lo + u(.01, .04)))
            o[i], h[i], l[i], c[i], prev = op, top, bot, cl, cl
    for i, s in turns.items():
        p = dict(sk)[i]
        if s == 1:
            h[i] = p
            c[i] = min(c[i], p - .03)
            o[i] = min(o[i], p - .03)
        else:
            l[i] = p
            c[i] = max(c[i], p + .03)
            o[i] = max(o[i], p + .03)
        h[i], l[i] = max(h[i], o[i], c[i]), min(l[i], o[i], c[i])
    return np.array([o, h, l, c])


def prior_up(first_bar, first_level, floor):
    """Rising swings from bar 0 up to the first pattern point (first_level)."""
    a, b = j(int(first_bar * .38), 3), j(int(first_bar * .66), 3)
    s = floor - u(1.6, 2.1)
    return [(0, s), (a, s + u(1.2, 1.5)), (b, s + u(.65, .9))]


def skeleton(cls, sub):
    """Returns sk, names of the defining points (bar->name), turn signs, neckline, prior trend, break direction."""
    if cls in ("double_top", "double_bottom"):
        p1 = j(54, 4); nk = p1 + j(16, 3); p2 = nk + j(16, 3); br = p2 + j(12, 2)
        body = [(p1, 1.0), (nk, 0.0), (p2, 1.0 + u(-.07, .07))]
        sk = prior_up(p1, 1.0, 0.0) + body + [(br, -.05), (N - 1, -u(.45, .85))]
        names, neck = ["top1", "neck", "top2"], 0.0
    elif cls in ("head_and_shoulders", "inverse_head_and_shoulders"):
        ls = j(40, 3); n1 = ls + j(12, 2); hd = n1 + j(13, 2); n2 = hd + j(13, 2); rs = n2 + j(12, 2); br = rs + j(11, 2)
        t1, t2 = u(-.04, .04), u(-.04, .04)
        sh = u(.55, .68)
        body = [(ls, sh), (n1, t1), (hd, u(1.15, 1.35)), (n2, t2), (rs, sh + u(-.07, .07))]
        neck = (t1 + t2) / 2
        sk = prior_up(ls, sh, 0.0) + body + [(br, neck - .03), (N - 1, neck - u(.45, .85))]
        names = ["left_shoulder", "neck1", "head", "neck2", "right_shoulder"]
    elif cls == "triangle":
        a = j(42, 3); gaps = [j(11, 1) for _ in range(5)]
        bars = np.cumsum([a] + gaps).tolist()
        br = bars[-1] + j(9, 2)
        if sub == "symmetric":
            lv = [1.0, -.5, .75, -.25, .52, -.02]
        else:  # flat top, rising lows (mirrored below for descending)
            lv = [1.0, -.3, 1.0, .12, 1.0, .5]
        body = [(b, v + (u(-.025, .025))) for b, v in zip(bars, lv)]
        if sub == "symmetric":
            f = np.polyfit(bars[0::2], [p for _, p in body[0::2]], 1)
            neck = float(np.polyval(f, br))
        else:
            neck = 1.0
        sk = prior_up(a, 1.0, -.3) + body + [(br, neck + .05), (N - 1, neck + u(.5, .9))]
        names = ["H1", "L1", "H2", "L2", "H3", "L3"]
    else:  # trend with pullbacks, drawn upward
        bars = [0]
        for g in (19, 11, 21, 11, 22, 12):
            bars.append(bars[-1] + j(g, 2))
        lv = [0.0]
        for k in range(6):
            lv.append(lv[-1] + (u(.9, 1.15) if k % 2 == 0 else -u(.38, .55)))
        sk = list(zip(bars, lv)) + [(N - 1, lv[-1] + u(.7, 1.0))]
        body = sk[2:7]
        names = ["HL_or_HH%d" % k for k in range(1, 6)]
        neck = sk[-3][1]  # last swing high, broken by the final impulse
    turns = {}
    for i in range(1, len(sk) - 1):
        d0, d1 = sk[i][1] - sk[i - 1][1], sk[i + 1][1] - sk[i][1]
        if d0 * d1 < 0:
            turns[sk[i][0]] = 1 if d0 > 0 else -1
    flip = (cls in ("double_bottom", "inverse_head_and_shoulders") or sub in ("descending", "sym_down", "down"))
    if flip:
        sk = [(b, -p) for b, p in sk]
        body = [(b, -p) for b, p in body]
        turns = {b: -s for b, s in turns.items()}
        neck = -neck
    prior = "down" if flip else "up"
    if cls in ("double_top", "double_bottom", "head_and_shoulders", "inverse_head_and_shoulders"):
        brk = "up" if flip else "down"
    else:
        brk = prior
    return sk, [b for b, _ in body], names, turns, neck, prior, brk


def scale(ohlc):
    """Map unit levels to a realistic FX price."""
    pair = PAIRS[rng.integers(5)]
    base, pip = BASE[pair]
    H = u(35, 75) * pip
    off = base * u(.96, 1.04)
    dec = 3 if pip == .01 else 5
    off -= float(ohlc.mean()) * H
    return np.round(off + ohlc * H, dec), lambda x: round(float(off + x * H), dec), dec


def synth_pattern(cls, sub):
    sk, body, names, turns, neck, prior, brk = skeleton(cls, sub)
    ohlc, conv, dec = scale(candles(sk, turns))
    name = dict(zip(body, names))
    pts = [{"name": name[b], "bar": int(b), "price": float(ohlc[1 if turns[b] > 0 else 2][b]),
            "type": "high" if turns[b] > 0 else "low"} for b in body]
    full = [{"bar": int(b), "price": conv(p)} for b, p in sk]
    cross = None
    s = 1 if brk == "up" else -1
    for i in range(body[-1] + 1 if cls != "trend" else sk[-3][0] + 1, N):
        if s * (ohlc[3][i] - conv(neck)) > 0:
            cross = i
            break
    k = {"group": "A", "class": "trend_" + prior if cls == "trend" else cls, "subtype": sub, "prior_trend": prior,
         "points": pts[-5:], "skeleton": full, "neckline": conv(neck), "break_direction": brk, "completion_bar": cross}
    return ohlc, k, dec


def synth_negative(kind):
    d = {"rw": 0, "up": 1, "down": -1}[kind]
    sig = u(.10, .16)
    steps = rng.standard_t(5, N) * sig * .8 + d * sig * u(.28, .4)
    c = np.cumsum(steps)
    o = np.r_[0, c[:-1]] + rng.normal(0, .15 * sig, N)
    h = np.maximum(o, c) + rng.exponential(.5 * sig, N)
    l = np.minimum(o, c) - rng.exponential(.5 * sig, N)
    ohlc, _, dec = scale(np.array([o, h, l, c]))
    k = {"group": "B", "class": "none", "subtype": "random_walk" if d == 0 else "drift_" + kind,
         "prior_trend": None if d == 0 else kind}
    return ohlc, k, dec


def load_h1(pair):
    parts = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(RAW / f"{pair}_m1_{y}.csv.gz").dropna()
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.index < LOCK])
    d = pd.concat(parts).sort_index()
    d = d[~d.index.duplicated()]
    loc = d.index.tz_localize("UTC").tz_convert("America/New_York")
    d = d[~np.asarray((loc.weekday == 5) | ((loc.weekday == 4) & (loc.hour >= 17))
                      | ((loc.weekday == 6) & (loc.hour < 17)))]
    mid = pd.DataFrame({k: (d["Bid" + n] + d["Ask" + n]) / 2 for k, n in
                        zip("ohlc", ["Open", "High", "Low", "Close"])})
    g = mid.resample("1h").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    pc = g.c.shift()
    tr = np.maximum(g.h, pc) - np.minimum(g.l, pc)
    g["atr"] = tr.rolling(14).mean()
    return g.dropna()


def zigzag_count(h, l, atr, mult=2.0):
    """Number of pivots confirmed inside the window by a reversal of at least mult*ATR14 from the running extreme."""
    d, hi, lo, n = 0, h[0], l[0], 0
    for i in range(1, len(h)):
        t = mult * atr[i]
        if d == 0:
            hi, lo = max(hi, h[i]), min(lo, l[i])
            if h[i] - lo >= t:
                d, hi = 1, h[i]
            elif hi - l[i] >= t:
                d, lo = -1, l[i]
        elif d == 1:
            if h[i] > hi:
                hi = h[i]
            elif hi - l[i] >= t:
                n, d, lo = n + 1, -1, l[i]
        else:
            if l[i] < lo:
                lo = l[i]
            elif h[i] - lo >= t:
                n, d, hi = n + 1, 1, h[i]
    return n


def real_windows():
    out = []
    for pair in PAIRS:
        g = load_h1(pair)
        dec = 3 if pair.endswith("JPY") else 5
        starts = []
        while len(starts) < 3:
            s = int(rng.integers(0, len(g) - N))
            w = g.iloc[s:s + N]
            if all(abs(s - t) >= N for t in starts) and (w.index[-1] - w.index[0]) < pd.Timedelta(days=12):
                starts.append(s)
                ohlc = np.round(w[list("ohlc")].values.T, dec)
                hh, ll = int(np.argmax(ohlc[1])), int(np.argmin(ohlc[2]))
                k = {"group": "C", "pair": pair, "start_utc": str(w.index[0]),
                     "highest_high_bar": hh, "highest_high_price": float(ohlc[1][hh]),
                     "lowest_low_bar": ll, "lowest_low_price": float(ohlc[2][ll]),
                     "last_close_above_first": bool(ohlc[3][-1] > ohlc[3][0]),
                     "swing_count": zigzag_count(ohlc[1], ohlc[2], w.atr.values)}
                out.append((ohlc, k, dec))
    return out


def draw(ohlc, dec, path):
    o, h, l, c = ohlc
    fig, ax = plt.subplots(figsize=(14, 8), dpi=100)
    x = np.arange(N)
    col = np.where(c >= o, "#1a9850", "#d73027")
    rng_ = h.max() - l.min()
    ax.vlines(x, l, h, colors=col, linewidth=1)
    ax.bar(x, np.maximum(np.abs(c - o), rng_ * .0015), bottom=np.minimum(o, c), width=.7, color=col, linewidth=0)
    ax.set_xlim(-1, N)
    ax.set_ylim(l.min() - .04 * rng_, h.max() + .04 * rng_)
    ax.xaxis.set_major_locator(MultipleLocator(10))
    ax.xaxis.set_minor_locator(MultipleLocator(2))
    ax.yaxis.set_major_locator(MaxNLocator(14))
    ax.yaxis.set_major_formatter(FormatStrFormatter(f"%.{dec - 1}f"))
    ax.yaxis.tick_right()
    ax.grid(which="major", color="#cccccc", linewidth=.6)
    ax.set_axisbelow(True)
    ax.set_xlabel("bar index")
    fig.subplots_adjust(left=.02, right=.93, top=.98, bottom=.07)
    fig.savefig(path)
    plt.close(fig)


def main():
    items = []
    for cls in ("double_top", "double_bottom", "head_and_shoulders", "inverse_head_and_shoulders"):
        items += [synth_pattern(cls, None) for _ in range(5)]
    items += [synth_pattern("triangle", s) for s in ("ascending", "ascending", "descending", "descending",
                                                     ["symmetric", "sym_down"][rng.integers(2)])]
    items += [synth_pattern("trend", s) for s in ("up", "up", "up", "down", "down")]
    items += [synth_negative(k) for k in ["rw"] * 9 + ["up"] * 3 + ["down"] * 3]
    items += real_windows()
    assert len(items) == 60
    key = {}
    for n, i in enumerate(rng.permutation(60), 1):
        ohlc, k, dec = items[i]
        q = f"q{n:03d}"
        draw(ohlc, dec, HERE / f"{q}.png")
        k["price_min"], k["price_max"] = float(ohlc[2].min()), float(ohlc[1].max())
        hh, ll = int(np.argmax(ohlc[1])), int(np.argmin(ohlc[2]))
        k.setdefault("highest_high_bar", hh)
        k.setdefault("lowest_low_bar", ll)
        k.setdefault("highest_high_price", float(ohlc[1][hh]))
        k.setdefault("lowest_low_price", float(ohlc[2][ll]))
        key[q] = k
    (HERE / "key.json").write_text(json.dumps(key, indent=1))


if __name__ == "__main__":
    main()
