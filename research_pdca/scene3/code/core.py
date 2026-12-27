"""Nested waves and bounce lines. Recognition only: no trade outcomes anywhere."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "zone_year2/check"))
import numpy as np, pandas as pd
import own

T0, T1 = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
MARGIN, N, STAY, LOOK, HALF, NEAR = 0.5, 6, 3, 300, 100, 6
REARM = 2.0     # 0 = first version (every return counts)


def load_bars(tfs=("D", "H4", "M15")):
    m = own.load()
    assert m.t.max() < T1
    m = m[m.t >= T0].reset_index(drop=True)
    out = {}
    for tf in tfs:
        b = own.bars(m, tf)
        start = pd.DatetimeIndex(b["start"])
        keep = np.asarray(pd.DatetimeIndex(b["end"]) <= T1)
        if tf in ("H4", "D"):
            ny = start.tz_localize("UTC").tz_convert("America/New_York")
            keep &= ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        out[tf] = {k: v[keep] for k, v in b.items()}
    return out


def put(P, typ, k, price, known):
    """alternating list of [type, bar, price, known_bar]."""
    if P and P[-1][0] == typ:
        if (price - P[-1][2]) * (1 if typ == "H" else -1) > 0:
            P[-1] = [typ, k, price, known]
        return
    P.append([typ, k, price, known])


class Waves:
    """feed closed bars in order; big = 3xATR reversal, small = 5 bars each side."""
    def __init__(self, b):
        self.h, self.l, self.a = b["h"], b["l"], b["a"]
        self.big, self.small, self.raw, self.dir, self.hi, self.lo = [], [], [], 0, 0, 0

    def step(self, i):
        h, l, a = self.h, self.l, self.a
        p = i - 5
        if p >= 5:
            f = []
            if h[p] > h[p-5:p].max() and h[p] >= h[p+1:i+1].max(): f.append(("H", p, h[p], i))
            if l[p] < l[p-5:p].min() and l[p] <= l[p+1:i+1].min(): f.append(("L", p, l[p], i))
            if len(f) == 2 and self.small and self.small[-1][0] == "L": f.reverse()
            for x in f:
                q = self.raw[-1] if self.raw else None
                if q and q[0] == x[0] and x[1] - q[1] > 1:   # two highs (lows) running: the dip between is a turn too
                    arr = l if x[0] == "H" else h
                    k = q[1] + 1 + int((np.argmin if x[0] == "H" else np.argmax)(arr[q[1]+1:x[1]]))
                    y = ("L" if x[0] == "H" else "H", k, arr[k], i)
                    self.raw.append(y); put(self.small, *y)
                self.raw.append(x); put(self.small, *x)
        if h[i] > h[self.hi]: self.hi = i
        if l[i] < l[self.lo]: self.lo = i
        up = self.dir >= 0 and i > self.hi and np.isfinite(a[self.hi]) and h[self.hi] - l[i] >= 3 * a[self.hi]
        dn = self.dir <= 0 and i > self.lo and np.isfinite(a[self.lo]) and h[i] - l[self.lo] >= 3 * a[self.lo]
        if up and dn:
            up, dn = self.hi < self.lo, self.lo <= self.hi
        if up:
            q = self.hi; put(self.big, "H", q, h[q], i); self.dir = -1
            self.lo = q + 1 + int(np.argmin(l[q+1:i+1]))
        elif dn:
            q = self.lo; put(self.big, "L", q, l[q], i); self.dir = 1
            self.hi = q + 1 + int(np.argmax(h[q+1:i+1]))

    def children(self):
        """small line with the big turning points forced in: list of [type, bar, price, known]."""
        big = {x[1]: x for x in self.big}
        pts = sorted([x for x in self.raw if x[1] not in big] + self.big, key=lambda x: x[1])
        out, seg = [], []
        for x in pts:
            if x[1] in big:
                if seg and seg[-1][0] == x[0]: seg.pop()     # a big turn outranks a small point beside it
                out += seg; out.append(x); seg = []
            elif not (not seg and out and out[-1][0] == x[0]):
                put(seg, *x)
        return out + seg


def states(b):
    """per bar dict of what is known at that bar's close."""
    h, l, c = b["h"], b["l"], b["c"]
    W = Waves(b); out = []; broken = None
    for i in range(len(c)):
        W.step(i)
        P = W.big
        s = dict(dir=9, phase="", depth=np.nan, deep=np.nan, nsmall=0, done=False, hlow="", hhigh="")
        out.append(s)
        H = [x for x in P if x[0] == "H"][-2:]; L = [x for x in P if x[0] == "L"][-2:]
        since = [x for x in W.raw if P and x[1] > P[-1][1]]
        sm = []
        for x in since: put(sm, *x)
        s["nsmall"] = len(sm)
        for typ, key in (("L", "hlow"), ("H", "hhigh")):
            y = [x for x in W.small if x[0] == typ][-2:]
            if len(y) == 2: s[key] = "up" if y[1][2] > y[0][2] else "down"
        if len(H) < 2 or len(L) < 2:
            continue
        d = 1 if H[1][2] > H[0][2] and L[1][2] > L[0][2] else -1 if H[1][2] < H[0][2] and L[1][2] < L[0][2] else 0
        key = tuple((x[0], x[1]) for x in P[-4:])
        if broken == key: d = 0
        elif (d == 1 and c[i] < L[1][2]) or (d == -1 and c[i] > H[1][2]):
            d = 0; broken = key
        s["dir"] = d
        if d == 0:
            top, bot = max(H[1][2], H[0][2]), min(L[1][2], L[0][2])
            s["pos"] = (c[i] - bot) / (top - bot) if top > bot else np.nan
            continue
        # mirrored so that the trend is always "up"
        hh, ll = (h, l) if d == 1 else (-l, -h)
        last = P[-1]; end_type = "H" if d == 1 else "L"
        if last[0] == end_type:          # confirmed push end; price is coming back
            start, ek, ev = d * P[-2][2], last[1], d * last[2]
            s["phase"] = "pull"
        else:                            # confirmed pullback end; price is pushing again
            k = last[1]; ek = k + int(np.argmax(hh[k:i+1])); ev = hh[ek]
            prev = d * P[-2][2]
            if ev > prev:
                start = d * last[2]; s["phase"] = "push"
            else:                        # not yet over the old end
                start, ek, ev = d * P[-3][2] if len(P) > 2 else d * last[2], P[-2][1], prev
                s["phase"] = "resume"
        rng = ev - start
        if rng > 0:
            s["depth"] = (ev - d * c[i]) / rng
            s["deep"] = (ev - ll[ek:i+1].min()) / rng if i > ek else 0.0
        # pullback finished? small higher low + close over the small high between
        after = []
        for x in W.raw:
            if x[1] > ek: put(after, *x)
        lows = [n for n, x in enumerate(after) if x[0] == ("L" if d == 1 else "H")]
        if len(lows) >= 2:
            a0, a1 = after[lows[-2]], after[lows[-1]]
            mid = after[lows[-1] - 1]
            s["done"] = bool(d * a1[2] > d * a0[2] and (d * c[a1[1]:i+1] > d * mid[2]).any())
    return out, W


def events(b, level, a0, t):
    """visits of a line between bar a0 and t using only bars <= t. level(j) -> price.
    returns [touch_bar, known_bar, side_came_from, kind]; kind bounce / pass / flip / none."""
    h, l, c, a = b["h"], b["l"], b["c"], b["a"]
    out, side, passed, j, armed = [], 0, 0, a0, False
    while j <= t:
        L = level(j); m = MARGIN * a[j]
        if not np.isfinite(m): j += 1; continue
        touch = l[j] <= L + m and h[j] >= L - m
        if side and (c[j] - L) * side > REARM * a[j]: armed = True
        if not touch or side == 0:
            if c[j] > level(j) + m: side = 1
            elif c[j] < L - m: side = -1
            j += 1; continue
        kind, k = None, j
        for k in range(j, min(j + N, t + 1)):
            d = (c[k] - level(k)) * side
            if d > m: kind = "bounce"; break
            if d < -m:
                if k + STAY > t: return out          # not yet decided
                back = [q for q in range(k + 1, k + STAY + 1) if (c[q] - level(q)) * side > m]
                if back: kind, k = "bounce", back[0]
                else: kind, k = "pass", k + STAY
                break
        if kind is None:
            if j + N - 1 > t: return out
            kind = "none"
        if not armed and REARM and kind != "pass":      # hovering at the line: not a new visit
            j = k + 1; continue
        armed = False
        if kind == "bounce" and passed == side:
            kind, passed = "flip", 0
        out.append((j, k, side, kind))
        if kind == "pass": side = -side; passed = side
        elif kind == "none": pass   # scene3 fix: a slow crossing was lost when side was reset here
        j = k + 1
    return out


def summary(ev, t):
    n = {k: sum(e[3] == k for e in ev) for k in ("bounce", "pass", "flip")}
    n["strength"] = sum((-1 if e[3] == "pass" else 1) * 0.5 ** ((t - e[1]) / HALF) for e in ev if e[3] != "none")
    return n


def flat(price):
    return lambda j: price


def horizontal(b, W, t):
    """all distinct horizontal lines near the close of bar t, strongest first."""
    a0 = max(0, t - LOOK); c, a = b["c"][t], b["a"][t]
    cand = []
    for x in W.big + W.raw:
        if x[1] >= a0 and x[3] <= t and abs(x[2] - c) <= NEAR * a:
            ev = events(b, flat(x[2]), a0, t)
            cand.append(dict(price=x[2], ev=ev, **summary(ev, t)))
    cand.sort(key=lambda q: (-q["strength"], abs(q["price"] - c)))
    kept = []
    for q in cand:
        if all(abs(q["price"] - k["price"]) > 2 * MARGIN * a for k in kept):
            kept.append(q)
    return kept


def slanted(b, W, t):
    """K17 lines from the window's lowest low (rising) and highest high (falling); steepest of each."""
    a0 = max(0, t - LOOK); h, l, a = b["h"], b["l"], b["a"][t]
    out = []
    for typ, sg in (("L", 1), ("H", -1)):
        arr = l if typ == "L" else h
        s = a0 + int((np.argmin if typ == "L" else np.argmax)(arr[a0:t+1]))
        pts = sorted({(x[1], x[2]) for x in W.big + W.raw if x[0] == typ and x[1] > s and x[3] <= t})
        best = None
        for k, v in pts:
            slope = (v - arr[s]) / (k - s)
            if k - s < 20 or slope * sg <= 0: continue
            f = lambda j, s=s, sl=slope, v0=arr[s]: v0 + sl * (j - s)
            touches = [q for q, w in pts if q != k and abs(w - f(q)) <= MARGIN * a]
            if len(touches) >= 2 and (best is None or slope * sg > best["slope"] * sg):
                best = dict(slope=slope, s=s, e=k, f=f, touches=touches)
        if best:
            best["ev"] = events(b, best["f"], best["s"], t)
            best.update(summary(best["ev"], t))
            out.append(best)
    return out
