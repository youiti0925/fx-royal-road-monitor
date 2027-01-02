"""Entry-timing candidates A/B/C, copied from cycle_research/msa_timing/code/common.py (owner has not chosen). No outcomes."""
import numpy as np, pandas as pd

MA_N, MA_AWAY, SWING, MACD_P = (10, 25), 3, 6, (8, 17, 9)

def mirrored(b, d):
    if d == 1: return b["o"], b["h"], b["l"], b["c"]
    return -b["o"], -b["l"], -b["h"], -b["c"]

def sig_ma(b, d):
    o, h, l, c = mirrored(b, d)
    ma = {n: pd.Series(c).rolling(n).mean().values for n in MA_N}
    up = np.r_[False, np.diff(ma[25]) > 0]
    hit = np.zeros(len(c), bool)
    for n in MA_N:
        away = pd.Series(l > ma[n]).astype(float).shift(1).rolling(MA_AWAY).sum().values == MA_AWAY
        hit |= (l <= ma[n]) & (c > ma[n]) & (c > o) & up & away
    return np.flatnonzero(hit)

def swings(h):
    s = pd.Series(h)
    mx = s.rolling(2 * SWING + 1, center=True).max().values
    left = s.shift(1).rolling(SWING).max().values
    return np.flatnonzero((h == mx) & (h > left))

def sig_ms(b, d):
    o, h, l, c = mirrored(b, d)
    sw = swings(h)
    out, p, used = [], 0, -1
    for i in range(1, len(c)):
        while p < len(sw) and sw[p] + SWING <= i: p += 1     # a swing is usable only SWING bars later
        if p < 2: continue
        k1, k0 = sw[p-1], sw[p-2]
        if k1 != used and h[k1] < h[k0] and c[i] > h[k1] and c[i-1] <= h[k1]:
            out.append(i); used = k1
    return np.array(out, int)

def sig_macd(b, d):
    c = mirrored(b, d)[3]
    f, s, g = MACD_P
    e = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().values
    m = e(c, f) - e(c, s)
    hist = m - e(m, g)
    x = np.flatnonzero((hist[1:] > 0) & (hist[:-1] <= 0)) + 1
    return x[x >= 50]

CANDS = dict(A=sig_ma, B=sig_ms, C=sig_macd)

def all_signals(b):
    return {(k, d): f(b, d) for k, f in CANDS.items() for d in (1, -1)}
