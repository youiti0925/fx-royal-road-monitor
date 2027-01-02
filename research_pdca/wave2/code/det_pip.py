"""Detector C: perceptually important points of the closes in windows 40..200 ending at bar t, snapped to the
high/low extreme within +-2 bars, matched against point-wise tolerance boxes. Score >= 0.4."""
import numpy as np

import cwave
from events import PatternEvent, life_cycle, TOP_PARTS
from templates_pip import ALL

WINDOWS = (40, 60, 90, 135, 200)
MIN_SCORE = 0.4
SNAP = 2


def _dist(v, lo, hi):
    if v < lo - 1e-9 or v > hi + 1e-9:
        return None
    half = (hi - lo) / 2
    return abs(v - (lo + hi) / 2) / half if half > 0 else 0.0


def match(T, names_x, names_y):
    """Score of normalised points (x, y lists in template order) or 0."""
    names = T["names"]
    X = dict(zip(names, names_x))
    Y = dict(zip(names, names_y))
    ds = []
    for nm, box in T["boxes"].items():
        d = _dist(Y[nm], *box["y"])
        if d is None:
            return 0.0
        ds.append(d)
        if "x" in box:
            d = _dist(X[nm], *box["x"])
        elif "r" in box:
            lo, hi, a, b = box["r"]
            d = _dist((X[nm] - X[a]) / max(1e-9, X[b] - X[a]), lo, hi)
        else:
            continue
        if d is None:
            return 0.0
        ds.append(d)
    base, off, top = T["right"]
    lo = (min(Y["N1"], Y["N2"]) if base == "minN" else Y[base]) + off
    hi = Y[top]
    if hi <= lo:
        return 0.0
    d = _dist(Y["R"], lo, hi)
    if d is None:
        return 0.0
    ds.append(d)
    if T["extra"]:
        a, b, m = T["extra"]
        if abs(Y[a] - Y[b]) > m:
            return 0.0
    return 1.0 - float(sum(ds)) / len(ds)


def window_points(b, s, t, order, K):
    """Snapped PIP points (index, price, kind) sorted by index, or None."""
    idx = sorted(int(v) + s for v in order[:K])
    if idx[0] < 0 or len(set(idx)) < K:
        return None
    cl = [float(b.c[i]) for i in idx]
    pts = [(idx[0], cl[0], "E")]
    prev = None
    for k in range(1, K - 1):
        i = idx[k]
        if cl[k] > cl[k - 1] and cl[k] > cl[k + 1]:
            kind = "H"
        elif cl[k] < cl[k - 1] and cl[k] < cl[k + 1]:
            kind = "L"
        else:
            return None
        if kind == prev:
            return None
        prev = kind
        a, z = max(s, i - SNAP), min(t, i + SNAP + 1)
        arr = b.h if kind == "H" else b.l
        j = a + int(arr[a:z].argmax() if kind == "H" else arr[a:z].argmin())
        if j <= pts[-1][0]:
            return None
        pts.append((j, float(arr[j]), kind))
    pts.append((idx[-1], cl[-1], "E"))
    return pts


def evaluate(b, t, W):
    """All template hits of the window ending at t: [(score, family, points, names)]."""
    s = t - W + 1
    order = cwave.pip(b.c[s:t + 1], 7)
    hits = []
    for K in (5, 7):
        pts = window_points(b, s, t, order, K)
        if pts is None:
            continue
        inner = "".join(p[2] for p in pts[1:-1])
        ys = [p[1] for p in pts]
        lo, hi = min(ys), max(ys)
        if hi <= lo:
            continue
        x = [(p[0] - s) / (W - 1) for p in pts]
        x[0], x[-1] = 0.0, 1.0
        yn = [(v - lo) / (hi - lo) for v in ys]
        for fam, T, mir in ALL:
            if T["K"] != K:
                continue
            want = T["kinds"] if not mir else T["kinds"].translate(str.maketrans("HL", "LH"))
            if inner != want:
                continue
            sc = match(T, x, [1 - v for v in yn] if mir else yn)
            if sc >= MIN_SCORE:
                hits.append((sc, fam, pts, T["names"], mir))
    return hits


def _event(b, t, sc, fam, pts, names, mir, atr):
    parts = {n: (p[0], p[1]) for n, p in zip(names, pts) if n not in ("P0", "R")}
    if mir and fam.startswith("triangle"):  # names must say the actual side: H = high, L = low
        parts = {{"H": "L", "L": "H"}[n[0]] + n[1:]: v for n, v in parts.items()}
    width = max(v[0] for v in parts.values()) - min(v[0] for v in parts.values())
    upper = lower = None
    side = -1 if fam in ("double_top", "head_and_shoulders") else 1
    if fam.startswith("double"):
        na, nb = parts["NL"][1], 0.0
        tops = [parts["T1"][1], parts["T2"][1]]
        height = abs((min(tops) if mir else max(tops)) - na)
    elif fam.endswith("shoulders"):
        (i1, p1), (i2, p2) = parts["N1"], parts["N2"]
        nb = (p2 - p1) / (i2 - i1)
        na = p1 - nb * i1
        height = abs(parts["H"][1] - (na + nb * parts["H"][0]))
    else:
        # triangle lines through the named points (least squares)
        lines = {}
        for key in "HL":
            src = [v for n, v in parts.items() if n[0] == key]
            lines[key] = np.polyfit([v[0] for v in src], [v[1] for v in src], 1)
        first, second = lines["H"], lines["L"]
        upper, lower = (float(first[1]), float(first[0])), (float(second[1]), float(second[0]))
        i0 = min(v[0] for v in parts.values())
        height = (upper[0] + upper[1] * i0) - (lower[0] + lower[1] * i0)
        na, nb, side = np.nan, 0.0, 0
        if height <= 0:
            return None
    e = PatternEvent("C", b.pair, b.tf, -1, fam, side, parts, na, nb, float(height), int(max(width, 1)), atr,
                     float(sc), {}, t_forming=t, upper=upper, lower=lower)
    return life_cycle(e, b)


def top_points(fam, parts):
    keys = TOP_PARTS[fam]
    return [parts[k] for k in keys if k in parts]


def detect(b, atr, windows=WINDOWS, start=0, per_bar=None):
    """Events: best hit per bar; new unless >=50% of its parts coincide with an earlier event of the family."""
    out, recent = [], {}
    n = len(b)
    for t in range(max(start, windows[0] - 1), n):
        a = float(atr[t])
        if not a > 0:
            continue
        best = None
        for W in windows:
            if t - W + 1 < 0:
                break
            for h in evaluate(b, t, W):
                if best is None or h[0] > best[0]:
                    best = h + (W,)
        if per_bar is not None:
            per_bar[t] = None if best is None else (best[1], best[2])
        if best is None:
            continue
        sc, fam, pts, names, mir, W = best
        inner = [p[0] for n_, p in zip(names, pts) if n_ not in ("P0", "R")]
        width = inner[-1] - inner[0]
        tol = max(2, 0.05 * width)
        lst = recent.setdefault(fam, [])
        dup = any(sum(min(abs(i - j) for j in old) <= tol for i in inner) >= 0.5 * len(inner) for old in lst[-30:])
        if dup:
            continue
        e = _event(b, t, sc, fam, pts, names, mir, a)
        if e is not None:
            e.subscores = {"W": W}
            lst.append(inner)
            out.append(e)
    return out
