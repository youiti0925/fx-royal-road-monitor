"""観測専用 / READY通知不可 / 売買未使用. Owner rule slanted lines (CORE K17/K18/K28), known at the time.
No entries, no trades. AI choices: ../ASSUMPTIONS.csv. Time index t = bar whose CLOSE is the latest information used."""
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/slant_lines/code"))
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
import slant                                   # two-point version; loads the same bars; writes nothing
from fx_monitor.live.atr import atr
from fx_monitor.live.candle import Candle
from fx_monitor.live.pivots_v2 import detect_multi_scale_pivots

TOL = 0.6        # x ATR14 of the window: touch tolerance (owner_line.py's written value) - AI choice, undecided (K19)
GAP = 20         # candles between the two end points (K17, owner)
MORE = 2         # touches besides the end points (K17, owner)
BRK = 0.3        # K28
FAR = 3.0        # x ATR: a broken line stays dashed only this near to price (task)


class Bars:
    def __init__(self, b):
        self.o, self.h, self.l, self.c, self.a = (b[k] for k in "ohlca")
        self.start = pd.DatetimeIndex(b["start"]); self.n = len(self.c)


H4 = Bars(slant.H)
H1 = Bars(slant.W.load_bars(("H1",))["H1"])
assert H1.start[-1] < pd.Timestamp("2024-02-01") and H4.start[-1] < pd.Timestamp("2024-02-01")


def val(z, t):
    return z["v0"] + z["slope"] * (t - z["x0"])


def candidates(B, pivots, a, atr_w, sg):
    """all K17 lines of one side in the window starting at bar a. sg=+1 support from the lowest low."""
    kind = "LOW" if sg > 0 else "HIGH"
    pool = [(p.index + a, p.price) for p in pivots if p.kind == kind]
    if len(pool) < MORE + 2: return []
    x0, v0 = (min if sg > 0 else max)(pool, key=lambda p: p[1])       # ties: the earliest
    out = []
    for x2, v2 in pool:
        if x2 - x0 < GAP: continue
        slope = (v2 - v0) / (x2 - x0)
        t = [(x, v) for x, v in pool if x0 < x < x2 and abs(v - (v0 + slope * (x - x0))) <= TOL * atr_w]
        if len(t) >= MORE:
            out.append(dict(sg=sg, x0=x0, v0=v0, x2=x2, v2=v2, slope=slope, pts=t, tol=TOL * atr_w))
    out.sort(key=lambda z: (abs(z["slope"]), len(z["pts"])), reverse=True)        # K18: steepest first
    return out


def broke_at(B, z, t):
    """K28 confirmed by the close of bar t: close of t-1 beyond by 0.3 ATR and close of t still beyond."""
    u = t - 1
    return z["sg"] * (B.c[u] - val(z, u)) < -BRK * B.a[u] and z["sg"] * (B.c[t] - val(z, t)) < 0


def already_broken(B, z, t):
    u = np.arange(z["x2"] + 1, t)
    if not len(u): return False
    return bool(((z["sg"] * (B.c[u] - val(z, u)) < -BRK * B.a[u]) & (z["sg"] * (B.c[u + 1] - val(z, u + 1)) < 0)).any())


def body_cross(B, z):
    """K21: any candle body beyond the line strictly between the two end points (no margin). Never removes."""
    u = np.arange(z["x0"] + 1, z["x2"])
    body = np.minimum(B.o[u], B.c[u]) if z["sg"] > 0 else np.maximum(B.o[u], B.c[u])
    return bool((z["sg"] * (body - val(z, u)) < 0).any())


def build(B, window, hold=False):
    """-> lines (every distinct pair ever drawn), runs (one continuous appearance), alone (rule without life rules).
    run: born = first bar on which the line can be used (found at the close of born-1), flip = bar whose close
    confirmed the break, end = last bar shown, why = how it ended.
    hold=False: a different pair found later replaces the unbroken line (K18). hold=True (comparison only): it does not."""
    candles = [Candle(t=datetime.fromtimestamp(int(s.timestamp()), timezone.utc), o=float(o), h=float(h), l=float(l), c=float(c))
               for s, o, h, l, c in zip(B.start, B.o, B.h, B.l, B.c)]
    lines, runs, alone = {}, [], {}
    cur, dashed = {1: None, -1: None}, []
    for t in range(window - 1, B.n):
        a = t - window + 1
        w = candles[a:t + 1]
        atr_w = atr(w, period=14)
        piv = detect_multi_scale_pivots(w, atr_m5=atr_w)
        for d in list(dashed):
            gap = d["sg"] * (B.c[t] - val(d, t))
            if gap > 0 or -gap > FAR * B.a[t]:
                d["end"], d["why"] = t, "closed back" if gap > 0 else "far"
                dashed.remove(d)
        for sg in (1, -1):
            r = cur[sg]
            if r is not None and broke_at(B, r, t):
                r["flip"] = t; cur[sg] = None
                if abs(val(r, t) - B.c[t]) > FAR * B.a[t]: r["end"], r["why"] = t, "far"
                else: dashed.append(r)
            cand = candidates(B, piv, a, atr_w, sg)
            if not cand: continue
            top = cand[0]; k = (sg, top["x0"], top["x2"])
            alone.setdefault(k, dict(top, seen=[]))["seen"].append(t)
            new = next((z for z in cand if not already_broken(B, z, t)), None)
            if new is None or (hold and cur[sg] is not None): continue      # hold: keep the drawn line until K28
            k = (sg, new["x0"], new["x2"])
            r = cur[sg]
            if r is not None and r["key"] == k: continue
            if r is not None: r["end"], r["why"] = t, "replaced"
            z = lines.get(k)
            if z is None:
                z = lines[k] = dict(new, key=k, no=len(lines) + 1, found=t, cross=body_cross(B, new))
            cur[sg] = dict(z, born=t + 1, flip=None, end=None, why="")
            runs.append(cur[sg])
    for r in runs:
        if r["end"] is None: r["end"] = B.n - 1
    runs = [r for r in runs if r["born"] <= min(r["end"], B.n - 1)]
    return lines, runs, alone


def shown(r, t):
    """role while bar t is forming (+1 support, -1 resistance), 0 if the run is not on the chart."""
    if t < r["born"] or t > r["end"]: return 0
    return -r["sg"] if r["flip"] is not None and t > r["flip"] else r["sg"]


def touches(B, z):
    """touch episodes after the line is known: (bar, role, result) 1 moved 1 ATR away, -1 closed through (K28), 0 open."""
    end = min(z["end"], B.n - 1)
    segs = [(z["born"], end if z["flip"] is None else z["flip"], z["sg"])]
    if z["flip"] is not None: segs.append((z["flip"] + 1, end, -z["sg"]))
    out = []
    for a, b, sg in segs:
        if b < a or a >= B.n: continue
        stop = min(B.n, b + 61)
        t = np.arange(a - 1, stop)
        L = val(z, t)
        ext, fav = (B.l[t], B.h[t]) if sg > 0 else (B.h[t], B.l[t])
        band = sg * (ext - L) <= slant.TOUCH * B.a[t]
        prev = B.c[np.maximum(np.arange(a, stop) - 1, 0)]
        cand = band[1:] & ~band[:-1] & (sg * (prev - L[1:]) >= -BRK * B.a[a:stop])
        u = np.arange(a, stop); nx = np.minimum(u + 1, B.n - 1)
        bk = (sg * (B.c[u] - L[1:]) < -BRK * B.a[u]) & (sg * (B.c[nx] - val(z, nx)) < 0) & (u + 1 < B.n)
        done = -1
        for i in np.flatnonzero(cand[:b - a + 1]):
            u0 = a + int(i)
            if u0 <= done: continue
            need = slant.AWAY * B.a[u0]
            if sg * (B.c[u0] - L[i + 1]) >= need:
                v1, res = u0, 1
            else:
                k = np.flatnonzero(bk[i:]); v = np.flatnonzero(sg * (fav[i + 2:] - L[i + 2:]) >= need)
                k = int(k[0]) if len(k) else None; v = int(v[0]) + 1 if len(v) else None
                if v is not None and (k is None or v <= k): v1, res = u0 + v, 1
                elif k is not None: v1, res = u0 + k + 1, -1
                else: v1, res = B.n, 0
            out.append((u0, sg, res))
            done = v1
    return out
