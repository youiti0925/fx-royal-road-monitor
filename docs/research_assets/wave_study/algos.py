"""Swing-recognition algorithms for the wave study. All 'online' algorithms are
causal: an event is (confirm_bar, pivot_index, kind(+1 high / -1 low), price)."""
import json
import numpy as np

PIP = 1e-4
DATA = "/home/user/fx-royal-road-monitor/data/ohlc/experiment_7day.json"


def load():
    d = json.load(open(DATA))
    o = np.array([x["o"] for x in d]); h = np.array([x["h"] for x in d])
    l = np.array([x["l"] for x in d]); c = np.array([x["c"] for x in d])
    t = [x["t"] for x in d]
    return t, o, h, l, c


def wilder_atr(h, l, c, period=14):
    """Causal Wilder ATR per bar (value at bar t uses bars <= t)."""
    n = len(h)
    tr = np.empty(n)
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))
    a = np.empty(n)
    a[0] = tr[0]
    for i in range(1, n):
        p = min(i + 1, period)
        a[i] = (a[i - 1] * (p - 1) + tr[i]) / p
    return a


# ---------------------------------------------------------------- zigzag core
def zigzag(h, l, c, thr):
    """Threshold zigzag on high/low. thr: array (price units) per bar, causal.
    Returns (events, provisional_history) where provisional_history[t] =
    (idx, kind) of the unconfirmed running extreme shown at bar t."""
    n = len(h)
    ev = []
    prov = [None] * n
    # bootstrap: direction undecided until range from start >= thr
    hi_i = lo_i = 0
    d = 0
    ext_i = 0
    for t in range(1, n):
        th = thr[t]
        if d == 0:
            if h[t] > h[hi_i]: hi_i = t
            if l[t] < l[lo_i]: lo_i = t
            if h[hi_i] - l[lo_i] >= th and hi_i != lo_i:
                if hi_i < lo_i:      # high first then low -> high is a pivot
                    ev.append((t, hi_i, +1, h[hi_i])); d = -1; ext_i = lo_i
                else:
                    ev.append((t, lo_i, -1, l[lo_i])); d = +1; ext_i = hi_i
            continue
        if d == +1:   # up leg, tracking candidate high
            if h[t] > h[ext_i]:
                ext_i = t
                # same-bar reversal only if the close gave back >= thr
                if h[t] - c[t] >= th:
                    ev.append((t, t, +1, h[t])); d = -1; ext_i = t
            elif h[ext_i] - l[t] >= th:
                ev.append((t, ext_i, +1, h[ext_i])); d = -1
                ext_i = ext_i + 1 + int(np.argmin(l[ext_i + 1:t + 1]))
        else:
            if l[t] < l[ext_i]:
                ext_i = t
                if c[t] - l[t] >= th:
                    ev.append((t, t, -1, l[t])); d = +1; ext_i = t
            elif h[t] - l[ext_i] >= th:
                ev.append((t, ext_i, -1, l[ext_i])); d = +1
                ext_i = ext_i + 1 + int(np.argmax(h[ext_i + 1:t + 1]))
        prov[t] = (ext_i, d)
    return ev, prov


def zigzag_fixed_pips(h, l, c, pips):
    return zigzag(h, l, c, np.full(len(h), pips * PIP))


def zigzag_atr(h, l, c, atr, k, floor_pips=0.0):
    return zigzag(h, l, c, np.maximum(k * atr, floor_pips * PIP))


def directional_change(c, theta):
    """DC events on close, relative threshold theta (e.g. 0.0005 = 0.05%).
    Also returns overshoot lengths (in units of theta) per completed trend."""
    n = len(c)
    ev = []; prov = [None] * n
    d = 0; ext_i = 0; hi_i = lo_i = 0
    os_ratio = []
    last_dcc_price = None
    for t in range(1, n):
        if d == 0:
            if c[t] > c[hi_i]: hi_i = t
            if c[t] < c[lo_i]: lo_i = t
            if c[t] <= c[hi_i] * (1 - theta):
                ev.append((t, hi_i, +1, c[hi_i])); d = -1; ext_i = t; last_dcc_price = c[t]
            elif c[t] >= c[lo_i] * (1 + theta):
                ev.append((t, lo_i, -1, c[lo_i])); d = +1; ext_i = t; last_dcc_price = c[t]
            continue
        if d == +1:
            if c[t] > c[ext_i]: ext_i = t
            elif c[t] <= c[ext_i] * (1 - theta):
                os_ratio.append(max(0.0, (c[ext_i] - last_dcc_price) / (theta * last_dcc_price)))
                ev.append((t, ext_i, +1, c[ext_i])); d = -1; ext_i = t; last_dcc_price = c[t]
        else:
            if c[t] < c[ext_i]: ext_i = t
            elif c[t] >= c[ext_i] * (1 + theta):
                os_ratio.append(max(0.0, (last_dcc_price - c[ext_i]) / (theta * last_dcc_price)))
                ev.append((t, ext_i, -1, c[ext_i])); d = +1; ext_i = t; last_dcc_price = c[t]
        prov[t] = (ext_i, d)
    return ev, prov, os_ratio


# ---------------------------------------------------------------- fractals
def fractal(h, l, N, strict=True):
    """Williams-style N-bar fractal. strict: strictly greater than all 2N
    neighbours (classic). non-strict: >= left... tie -> earliest bar wins."""
    n = len(h); ev = []
    for i in range(N, n - N):
        wl = h[i - N:i]; wr = h[i + 1:i + N + 1]
        if strict: ok = h[i] > wl.max() and h[i] > wr.max()
        else: ok = h[i] > wl.max() and h[i] >= wr.max()
        if ok: ev.append((i + N, i, +1, h[i]))
        wl = l[i - N:i]; wr = l[i + 1:i + N + 1]
        if strict: ok = l[i] < wl.min() and l[i] < wr.min()
        else: ok = l[i] < wl.min() and l[i] <= wr.min()
        if ok: ev.append((i + N, i, -1, l[i]))
    ev.sort(key=lambda e: (e[1], -e[2]))
    return ev


# ---------------------------------------------------------------- repo method
def repo_pivots(h, l, atr_scalar, scales=((2, "micro"), (5, "swing"), (10, "major")), ratio=0.5):
    """Faithful re-implementation of pivots_v2.detect_multi_scale_pivots
    (verified against the real function in run_study.py)."""
    n = len(h); raw = {}
    rank = {"micro": 0, "swing": 1, "major": 2}
    for N, sc in scales:
        if n < 2 * N + 1: continue
        for i in range(N, n - N):
            wh = h[i - N:i + N + 1]; wl = l[i - N:i + N + 1]
            if h[i] >= wh.max() and (wh < h[i]).any():
                if not (atr_scalar > 0 and h[i] - wl.min() < atr_scalar * ratio):
                    k = (i, +1)
                    if k not in raw or rank[sc] > rank[raw[k][1]]: raw[k] = (h[i], sc)
            if l[i] <= wl.min() and (wl > l[i]).any():
                if not (atr_scalar > 0 and wh.max() - l[i] < atr_scalar * ratio):
                    k = (i, -1)
                    if k not in raw or rank[sc] > rank[raw[k][1]]: raw[k] = (l[i], sc)
    out = [(i, kd, p, sc) for (i, kd), (p, sc) in raw.items()]
    out.sort(key=lambda e: (e[0], -e[1]))   # repo sorts (index, kind): 'HIGH' < 'LOW'
    return out


# ---------------------------------------------------------------- PIP / RDP
def pip_threshold(y, eps):
    """Top-down split by max vertical distance (PIP-VD == RDP with vertical
    distance). Stop when max distance < eps. Returns sorted indices."""
    n = len(y); keep = {0, n - 1}; stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2: continue
        x = np.arange(a + 1, b)
        line = y[a] + (y[b] - y[a]) * (x - a) / (b - a)
        dist = np.abs(y[a + 1:b] - line)
        j = int(dist.argmax())
        if dist[j] >= eps:
            m = a + 1 + j; keep.add(m); stack.append((a, m)); stack.append((m, b))
    return sorted(keep)


def rdp_perp(y, eps, xscale):
    """Classic Ramer-Douglas-Peucker with perpendicular distance; x is scaled
    by xscale (price units per bar) so both axes are commensurable."""
    n = len(y); keep = {0, n - 1}; stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2: continue
        x = np.arange(a + 1, b)
        dx = (b - a) * xscale; dy = y[b] - y[a]
        num = np.abs(dy * (x - a) * xscale - dx * (y[a + 1:b] - y[a]))
        dist = num / np.hypot(dx, dy)
        j = int(dist.argmax())
        if dist[j] >= eps:
            m = a + 1 + j; keep.add(m); stack.append((a, m)); stack.append((m, b))
    return sorted(keep)


def pip_fixed_count(y, m):
    """Classic PIP (Chung/Fu): repeatedly add the point with max vertical
    distance to the line joining its two adjacent PIPs, until m points."""
    n = len(y); keep = [0, n - 1]
    while len(keep) < min(m, n):
        best = (-1.0, None)
        for a, b in zip(keep[:-1], keep[1:]):
            if b - a < 2: continue
            x = np.arange(a + 1, b)
            line = y[a] + (y[b] - y[a]) * (x - a) / (b - a)
            dist = np.abs(y[a + 1:b] - line)
            j = int(dist.argmax())
            if dist[j] > best[0]: best = (dist[j], a + 1 + j)
        if best[1] is None: break
        keep.append(best[1]); keep.sort()
    return keep


# ---------------------------------------------------------------- hierarchy
def hierarchical(h, l, c, atr, ks=(1.0, 2.0, 4.0), floor_pips=0.0):
    """Level 0 = ATR zigzag with ks[0]. Level j>0 is a zigzag over the level
    j-1 *confirmed pivots* with reversal threshold ks[j]*ATR tested on bar
    prices -> every level-j pivot is a level-(j-1) pivot by construction.
    Returns list of event lists (one per level)."""
    n = len(h)
    thr0 = np.maximum(ks[0] * atr, floor_pips * PIP)
    ev0, prov0 = zigzag(h, l, c, thr0)
    levels = [ev0]
    for j in range(1, len(ks)):
        lower = levels[-1]
        by_bar = {}
        for e in lower: by_bar.setdefault(e[0], []).append(e)
        thr = np.maximum(ks[j] * atr, floor_pips * PIP)
        ev = []; d = 0; cand = None; pool = []  # pool: lower pivots after last pivot of this level
        for t in range(n):
            for e in by_bar.get(t, []):
                pool.append(e)
                if d == 0:
                    continue
                if d == +1 and e[2] == +1 and (cand is None or e[3] > cand[3]): cand = e
                if d == -1 and e[2] == -1 and (cand is None or e[3] < cand[3]): cand = e
            if d == 0:
                # bootstrap: highest lower-high and lowest lower-low so far
                hs = [e for e in pool if e[2] == +1]; ls = [e for e in pool if e[2] == -1]
                if hs and ls:
                    H = max(hs, key=lambda e: e[3]); L = min(ls, key=lambda e: e[3])
                    if H[3] - L[3] >= thr[t]:
                        first, second = (H, L) if H[1] < L[1] else (L, H)
                        ev.append((t, first[1], first[2], first[3]))
                        d = -first[2]
                        # candidate = most extreme opposite pivot after `first`
                        cs = [e for e in pool if e[1] > first[1] and e[2] == d]
                        cand = (max if d == +1 else min)(cs, key=lambda e: e[3]) if cs else None
                        pool = [e for e in pool if e[1] > first[1]]
                continue
            if cand is None: continue
            if d == +1:
                lo = l[cand[1] + 1:t + 1].min() if t > cand[1] else np.inf
                if cand[3] - lo >= thr[t]:
                    ev.append((t, cand[1], +1, cand[3])); d = -1
                    pool = [e for e in pool if e[1] > cand[1]]
                    cs = [e for e in pool if e[2] == -1]
                    cand = min(cs, key=lambda e: e[3]) if cs else None
            else:
                hi = h[cand[1] + 1:t + 1].max() if t > cand[1] else -np.inf
                if hi - cand[3] >= thr[t]:
                    ev.append((t, cand[1], -1, cand[3])); d = +1
                    pool = [e for e in pool if e[1] > cand[1]]
                    cs = [e for e in pool if e[2] == +1]
                    cand = max(cs, key=lambda e: e[3]) if cs else None
        levels.append(ev)
    return levels
