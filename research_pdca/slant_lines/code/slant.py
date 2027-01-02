"""観測専用 / READY通知不可 / 売買未使用. Slanted lines, their life, their touches. No entries, no trades.
Rules and assumptions: ../README.md, ../ASSUMPTIONS.csv. Known-at-the-time: a line exists from `born`."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/watch_lines/code"))
import numpy as np, pandas as pd
import lines as W      # horizontal layer: loads the same bars, swing points (marks A/B); writes nothing

H, D, O, Hi, Lo, C, A, N = W.H, W.D, W.O, W.Hi, W.Lo, W.C, W.A, W.N
PREV = W.PREV
BRK, TOUCH, AWAY = W.BRK, W.TOUCH, W.AWAY      # 0.3 / 0.25 / 1.0 x H4 ATR14
SAME = 0.5          # two lines this close (x ATR) at both ends = one line
BACK = 360          # H4 bars: how far back the first point may be
DASH = 120          # H4 bars: longest life of a broken (dashed) line
NAMES = {"S1": "S1：4時間足の山と谷（小さめ＝2倍戻り）を2つ結んだ斜め線",
         "S2": "S2：4時間足の大きい山と谷（3倍戻り）を2つ結んだ斜め線",
         "S3": "S3：日足の山と谷を2つ結んだ斜め線"}


def val(z, t):
    return z["v0"] + z["slope"] * (t - z["x0"])


def h4_points(k):
    """(type, x, price, born) : born = first H4 bar on which the point can be used."""
    return [(t, int(i), float(v), int(kn) + 1) for t, i, v, kn in W.points(H, k)]


def day_points():
    out = []
    for typ, i, v, known in W.points(D, 2.0):
        born = int(np.searchsorted(H["start"], D["end"][known]))
        a, b = np.searchsorted(H["start"], D["start"][i]), np.searchsorted(H["start"], D["end"][i])
        x = int(a + (np.argmax(Hi[a:b]) if typ == "H" else np.argmin(Lo[a:b]))) if b > a else int(a)
        out.append((typ, x, float(v), born))
    return out


D_LAST = np.searchsorted(H["start"], D["end"]) - 1      # last H4 bar of each day


def clean(z, x1, x2, daily):
    """no body close beyond the line between the two points (strict, no margin)."""
    if daily:
        m = (D_LAST > x1) & (D_LAST < x2) & (np.abs(D_LAST - x2) > 5)
        return bool((z["sg"] * (D["c"][m] - val(z, D_LAST[m])) >= 0).all())
    t = np.arange(x1 + 1, x2)
    return bool((z["sg"] * (C[t] - val(z, t)) >= 0).all())


def brk(z, a, b, sg):
    """bars a..b-1 whose close is 0.3 ATR beyond the line and the next close still beyond (K28)."""
    t = np.arange(a, b)
    nx = np.minimum(t + 1, N - 1)
    return (sg * (C[t] - val(z, t)) < -BRK * A[t]) & (sg * (C[nx] - val(z, nx)) < 0) & (t + 1 < N)


def life(z):
    """flip = bar whose close confirms the break; end = close back across, or DASH bars later (None = alive)."""
    a = max(z["born"] - 1, 0)
    m = brk(z, a, N, z["sg"])
    z["flip"] = z["end"] = None
    if not m.any(): return z
    z["flip"] = f = a + int(np.argmax(m)) + 1
    u = np.arange(f + 1, min(f + DASH + 1, N))
    back = z["sg"] * (C[u] - val(z, u)) > 0
    if back.any(): z["end"] = int(u[np.argmax(back)])
    elif f + DASH < N: z["end"] = f + DASH
    return z


def alive(z, t):
    """role (+1 support, -1 resistance) while bar t is forming, else 0."""
    if t < z["born"] or (z["end"] is not None and t > z["end"]): return 0
    return -z["sg"] if z["flip"] is not None and t > z["flip"] else z["sg"]


def build(pts, daily=False):
    out = []
    for n, (typ, x2, v2, born) in enumerate(pts):
        if born >= N: continue
        sg = 1 if typ == "L" else -1
        ok = []
        for q in pts[:n]:
            if q[0] != typ or sg * (v2 - q[2]) <= 0 or not 0 < x2 - q[1] <= BACK: continue
            z = dict(x0=q[1], v0=q[2], slope=(v2 - q[2]) / (x2 - q[1]), sg=sg, born=born, x2=x2, v2=v2)
            if clean(z, q[1], x2, daily) and not brk(z, x2 + 1, max(x2 + 1, born - 1), sg).any():
                ok.append(z)
        if not ok: continue
        for z in ([ok[-1], ok[0]] if len(ok) > 1 else ok):       # latest valid first point, and earliest
            if any(o["sg"] == sg and alive(o, born) == sg and abs(val(o, born) - val(z, born)) <= SAME * A[born]
                   and abs(val(o, x2) - v2) <= SAME * A[x2] for o in out):
                continue
            out.append(life(z))
    # third (and later) swing points on the line while it is still solid
    for z in out:
        typ = "L" if z["sg"] > 0 else "H"
        stop = N if z["flip"] is None else z["flip"]
        z["pts"] = [(z["x0"], z["v0"]), (z["x2"], z["v2"])]
        z["third"] = None
        for t, x, v, born in pts:
            if t != typ or x <= z["x0"] or x == z["x2"] or x >= stop or born >= N: continue
            if abs(v - val(z, x)) <= TOUCH * A[x] and max(born, z["born"]) <= stop:
                z["pts"].append((x, v))
                if z["third"] is None: z["third"] = max(born, z["born"])
    return out


def build_all():
    return {"S1": build(h4_points(2.0)), "S2": build(h4_points(3.0)), "S3": build(day_points(), True)}


def touches(z):
    """touch episodes after the line is known: (bar, role, result) 1 bounce, -1 broke, 0 not decided."""
    end = N - 1 if z["end"] is None else z["end"]
    segs = [(z["born"], end if z["flip"] is None else z["flip"], z["sg"])]
    if z["flip"] is not None: segs.append((z["flip"] + 1, end, -z["sg"]))
    out = []
    for a, b, sg in segs:
        if b < a: continue
        stop = min(N, b + 61)                       # outcome looked for up to 60 bars past the segment
        t = np.arange(a - 1, stop)
        L = val(z, t)
        ext, fav = (Lo[t], Hi[t]) if sg > 0 else (Hi[t], Lo[t])
        band = sg * (ext - L) <= TOUCH * A[t]
        cand = band[1:] & ~band[:-1] & (sg * (PREV[a:stop] - L[1:]) >= -BRK * A[a:stop])
        bk = brk(z, a, stop, sg)
        done = -1
        for i in np.flatnonzero(cand[:b - a + 1]):
            u0 = a + int(i)
            if u0 <= done: continue
            need = AWAY * A[u0]
            if sg * (C[u0] - L[i + 1]) >= need:
                u, res = u0, 1
            else:
                k = np.flatnonzero(bk[i:]); v = np.flatnonzero(sg * (fav[i + 2:] - L[i + 2:]) >= need)
                k = int(k[0]) if len(k) else None; v = int(v[0]) + 1 if len(v) else None
                if v is not None and (k is None or v <= k): u, res = u0 + v, 1
                elif k is not None: u, res = u0 + k + 1, -1
                else: u, res = N, 0
            out.append((u0, sg, res))
            done = u
    return out


def k17(z):
    """owner rule CORE K17: starts at the extreme, ends >= 20 candles apart, >= 2 touches besides the ends."""
    x1, x2 = z["x0"], z["x2"]
    ext = Lo[x1:x2 + 1].min() >= z["v0"] - 1e-9 if z["sg"] > 0 else Hi[x1:x2 + 1].max() <= z["v0"] + 1e-9
    return bool(ext and x2 - x1 >= 20 and len(z["pts"]) - 2 >= 2)
