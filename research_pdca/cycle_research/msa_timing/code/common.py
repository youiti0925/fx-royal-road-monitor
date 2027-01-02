"""Entry-timing triggers A/B/C. COUNTS AND PICTURES ONLY: no trade outcomes. USDJPY bid 2022-02-11..2024-01-31."""
import sys, pickle, os
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research_pdca/scene3/code"))
import numpy as np, pandas as pd
import scene                      # wave states (big-wave direction), loader own.py stops before 2024-02
import own

T0, T1, PIP = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01"), 0.01
FRAMES = {"M15": 15, "M5": 5, "M1": 1}
MA_N, MA_AWAY, SWING, MACD_P, LOW_WIN = (10, 25), 3, 6, (8, 17, 9), 40

def load():
    m = own.load()
    m = m[m.t >= T0].reset_index(drop=True)
    assert m.t.max() < T1
    out = {}
    for tf, n in FRAMES.items():
        g = m.groupby(m.t.dt.floor(f"{n}min").values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
        b = {k: g[k].values.astype(float) for k in "ohlc"}
        b["start"] = g.index.values.astype("datetime64[ns]")
        b["end"] = b["start"] + np.timedelta64(n, "m")
        out[tf] = b
    h4 = scene.all_bars()["H4"]
    st, _ = scene.wave_states(h4, "V2")
    h4["dir"] = np.array([s["dir"] if s["dir"] in (1, -1) else 0 for s in st])
    for tf, b in out.items():      # direction = last H4 bar already closed when the entry bar closes
        k = np.searchsorted(h4["end"], b["end"], side="right") - 1
        b["dir"] = np.where(k >= 0, h4["dir"][np.maximum(k, 0)], 0)
    return out, h4

def mirrored(b, d):
    if d == 1: return b["o"], b["h"], b["l"], b["c"]
    return -b["o"], -b["l"], -b["h"], -b["c"]

def sig_ma(b, d):
    o, h, l, c = mirrored(b, d)
    ma = {n: pd.Series(c).rolling(n).mean().values for n in MA_N}
    up = np.r_[False, np.diff(ma[25]) > 0]
    hit = np.zeros(len(c), bool)
    for n in MA_N:
        above = pd.Series(l > ma[n]).astype(float)
        away = above.shift(1).rolling(MA_AWAY).sum().values == MA_AWAY
        hit |= (l <= ma[n]) & (c > ma[n]) & (c > o) & up & away
    return np.flatnonzero(hit)

def swings(h):
    """index of swing highs: higher than SWING bars each side (usable only SWING bars later)."""
    w = 2 * SWING + 1
    s = pd.Series(h)
    mx = s.rolling(w, center=True).max().values
    left = s.shift(1).rolling(SWING).max().values
    return np.flatnonzero((h == mx) & (h > left))

def sig_ms(b, d):
    o, h, l, c = mirrored(b, d)
    sw = swings(h)
    out, p, used = [], 0, -1
    for i in range(1, len(c)):
        while p < len(sw) and sw[p] + SWING <= i: p += 1
        if p < 2: continue
        k1, k0 = sw[p-1], sw[p-2]
        if k1 != used and h[k1] < h[k0] and c[i] > h[k1] and c[i-1] <= h[k1]:
            out.append(i); used = k1
    return np.array(out, int)

def macd(c):
    f, s, g = MACD_P
    e = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().values
    m = e(c, f) - e(c, s)
    return m, e(m, g)

def sig_macd(b, d):
    o, h, l, c = mirrored(b, d)
    m, s = macd(c)
    hist = m - s
    x = np.flatnonzero((hist[1:] > 0) & (hist[:-1] <= 0)) + 1
    return x[x >= 50]

CANDS = {"A": sig_ma, "B": sig_ms, "C": sig_macd}

def signals(b, cand):
    """(bar, direction) of signals that agree with the big-wave direction."""
    out = []
    for d in (1, -1):
        out += [(int(i), d) for i in CANDS[cand](b, d) if b["dir"][i] == d]
    return sorted(out)

def top_low(b, i, d):
    """pullback = from the highest high of the last LOW_WIN bars (before the signal) to the lowest low up to the signal (mirrored for d=-1)."""
    a = max(0, i - LOW_WIN)
    o, h, l, c = mirrored(b, d)
    t = a + int(np.argmax(h[a:i]))
    j = t + int(np.argmin(l[t:i+1]))
    return t, j

def low_bar(b, i, d):
    return top_low(b, i, d)[1]
