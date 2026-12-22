"""参照実装の写し (docs/research_assets/wave_study/algos.py の 3 関数だけ。編集しない)。"""
import numpy as np

PIP = 1e-4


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
