"""Detector B: confirmed multi-level zigzag (waves.py, 1.5/3/6 ATR) + geometric rules + quality + life cycle.
Described for tops; bottoms are evaluated by mirroring prices (s = -1)."""
import math

import numpy as np

import skeleton
from events import PatternEvent, life_cycle

PARAMS = {"w_min": 10, "w_max": 150, "k_h": 2.5, "k_eq": 0.25, "sym_lo": 1 / 3, "sym_hi": 3.0, "k_tr": 1.5,
          "q_min": 0.5, "head_min": 0.15, "slope_max": 0.5, "tri_res": 0.25, "tri_out": 0.1, "tri_conv": 0.6,
          "tri_apex": 2.0, "tri_flat": 0.15, "loose_atr": 0.6}


def _clean(b, pts, a):
    """Share of bars whose close is within +-0.5a of the polyline through the pattern's pivots."""
    xs = [p.i for p in pts]
    x = np.arange(xs[0], xs[-1] + 1)
    line = np.interp(x, xs, [p.price for p in pts])
    return float(np.mean(np.abs(b.c[xs[0]:xs[-1] + 1] - line) <= 0.5 * a))


def _quality(subs):
    v = [max(0.0, min(1.0, x)) for x in subs.values()]
    return 0.0 if min(v) <= 0 else math.exp(sum(map(math.log, v)) / len(v))


def reversal(b, pts, a, t, p=PARAMS):
    """pts: 3 (double) or 5 (head and shoulders) confirmed pivots; returns dict of conditions or None."""
    top = pts[0].kind == "H"
    s = 1.0 if top else -1.0  # s*price makes every shape a top
    y = [s * q.price for q in pts]
    hi = s * b.h if top else s * b.l  # "upper" extreme in mirrored space
    lo = s * b.l if top else s * b.h
    close = s * b.c
    hs = len(pts) == 5
    first, last = pts[0], pts[-1]
    width = last.i - first.i
    if width <= 0:
        return None
    if hs:
        head = pts[2]
        sl = (y[3] - y[1]) / (pts[3].i - pts[1].i)
        ic = y[1] - sl * pts[1].i
        height = y[2] - (ic + sl * head.i)
    else:
        sl, ic = 0.0, y[1]
        height = max(y[0], y[2]) - y[1]
    if height <= 0:
        return None
    L = min(3 * width, 300)
    j0 = max(0, first.i - L)
    ref = y[2] if hs else y[0]
    rise = ref - float(lo[j0:first.i + 1].min())
    cond, val = {}, {}
    cond["G1"] = p["w_min"] <= width <= p["w_max"]
    cond["G2"] = height >= p["k_h"] * a
    if hs:
        eq = abs(y[0] - y[4]) / height
        ratio = (pts[2].i - pts[0].i) / max(1, pts[4].i - pts[2].i)
        cond["head"] = y[2] - max(y[0], y[4]) >= p["head_min"] * height
        cond["slope"] = abs(sl) <= p["slope_max"] * height / width
    else:
        eq = abs(y[0] - y[2]) / height
        ratio = (pts[1].i - pts[0].i) / max(1, pts[2].i - pts[1].i)
    cond["G3"] = eq <= p["k_eq"]
    cond["G4"] = p["sym_lo"] <= ratio <= p["sym_hi"]
    cond["G5"] = rise >= p["k_tr"] * height
    peak = y[2] if hs else max(y[0], y[2])
    cond["G6"] = peak >= float(hi[j0:t + 1].max()) - 1e-12
    xs = np.arange(first.i, t + 1)
    cond["G7"] = not bool(np.any(close[first.i:t + 1] < ic + sl * xs - 1e-12))
    cond["G8"] = not bool(np.any(close[first.i:last.i + 1] > peak + 1e-12))
    subs = {"s_eq": 1 - eq / p["k_eq"], "s_sym": 1 - abs(math.log(max(ratio, 1e-9))) / math.log(3),
            "s_tr": rise / (2 * p["k_tr"] * height), "s_clean": _clean(b, pts, a),
            "s_scale": height / (2 * p["k_h"] * a)}
    subs = {k: round(float(max(0.0, min(1.0, v))), 4) for k, v in subs.items()}
    q = _quality(subs)
    cond["q"] = q >= p["q_min"]
    val = {"eq": eq, "rise": rise / height, "ratio": ratio}
    fam = (("head_and_shoulders" if top else "inverse_head_and_shoulders") if hs else
           ("double_top" if top else "double_bottom"))
    names = ("LS", "N1", "H", "N2", "RS") if hs else ("T1", "NL", "T2")
    parts = {n: (q_.i, q_.price) for n, q_ in zip(names, pts)}
    return {"family": fam, "side": -1 if top else 1, "parts": parts, "neck_a": s * ic, "neck_b": s * sl,
            "height": float(height), "width": int(width), "quality": float(q), "subs": subs, "cond": cond,
            "val": val}


def triangle(b, pts, a, t, p=PARAMS):
    H = [q for q in pts if q.kind == "H"]
    L = [q for q in pts if q.kind == "L"]
    if len(H) != 3 or len(L) != 3:
        return None
    i0, i1 = pts[0].i, pts[-1].i
    width = i1 - i0
    fit = []
    res = []
    for g in (H, L):
        x = np.array([q.i for q in g], float)
        y = np.array([q.price for q in g])
        xm, ym = x.mean(), y.mean()
        sl = float(((x - xm) * (y - ym)).sum() / ((x - xm) ** 2).sum())
        ic = ym - sl * xm
        fit.append((ic, sl))
        res += list(np.abs(y - (ic + sl * x)))
    if max(res) > p["tri_res"] * a:
        return None
    (ua, ub), (la, lb) = fit
    gap0 = (ua + ub * i0) - (la + lb * i0)
    gap1 = (ua + ub * t) - (la + lb * t)
    if gap0 <= 0 or gap1 <= 0 or gap1 > p["tri_conv"] * gap0 or ub >= lb:
        return None
    apex = (ua - la) / (lb - ub)
    if not (t < apex <= t + p["tri_apex"] * width):
        return None
    x = np.arange(i0, t + 1)
    if np.any(b.c[i0:t + 1] > ua + ub * x + p["tri_out"] * a) or np.any(b.c[i0:t + 1] < la + lb * x - p["tri_out"] * a):
        return None
    flat_u, flat_l = abs(ub) * width <= p["tri_flat"] * gap0, abs(lb) * width <= p["tri_flat"] * gap0
    if flat_u and not flat_l and lb > 0:
        fam = "triangle_asc"
    elif flat_l and not flat_u and ub < 0:
        fam = "triangle_desc"
    elif not flat_u and not flat_l and ub < 0 < lb:
        fam = "triangle_sym"
    else:
        return None
    subs = {"s_fit": 1 - float(np.mean(res)) / (p["tri_res"] * a), "s_conv": (1 - gap1 / gap0) / 0.7,
            "s_scale": gap0 / (2 * p["k_h"] * a)}
    subs = {k: round(float(max(0.0, min(1.0, v))), 4) for k, v in subs.items()}
    q = _quality(subs)
    parts = {f"H{k + 1}": (g.i, g.price) for k, g in enumerate(H)}
    parts.update({f"L{k + 1}": (g.i, g.price) for k, g in enumerate(L)})
    return {"family": fam, "side": 0, "parts": parts, "neck_a": np.nan, "neck_b": 0.0, "height": float(gap0),
            "width": int(width), "quality": float(q), "subs": subs, "cond": {"q": q >= p["q_min"]}, "val": {},
            "upper": fit[0], "lower": fit[1]}


def make(r, b, a, t, level, det):
    e = PatternEvent(det, b.pair, b.tf, level, r["family"], r["side"], r["parts"], r["neck_a"], r["neck_b"],
                     r["height"], r["width"], a, r["quality"], r["subs"], t_forming=t, upper=r.get("upper"),
                     lower=r.get("lower"))
    return life_cycle(e, b)


def detect(b, ws=None, levels=skeleton.LEVELS, p=PARAMS, extras=False):
    """Events (GEO). extras=True also returns (near-miss candidates, loose old-rule bumps)."""
    ws = ws or skeleton.compute(b)
    out, near, loose = [], [], []
    for level in levels:
        seq = skeleton.pivot_seq(ws, level)
        for k in range(2, len(seq)):
            t = seq[k].conf_i
            a = float(ws.atr_w[t])
            if not a > 0:
                continue
            for n in (3, 5, 6):
                if k + 1 < n:
                    continue
                pts = seq[k + 1 - n:k + 1]
                if any(x.kind == y.kind or y.i <= x.i for x, y in zip(pts, pts[1:])):
                    continue
                if n == 6:
                    r = triangle(b, pts, a, t, p)
                else:
                    r = reversal(b, pts, a, t, p)
                if r is None:
                    continue
                failed = [c for c, ok in r["cond"].items() if not ok]
                if not failed:
                    out.append(make(r, b, a, t, level, "B"))
                    continue
                if not extras or n == 6:
                    continue
                if len(failed) == 1:
                    e = make(r, b, a, t, level, "NEAR")
                    e.subscores = dict(e.subscores, failed=failed[0], **r["val"])
                    near.append(e)
                if n == 3 and abs(pts[0].price - pts[2].price) <= p["loose_atr"] * a:
                    loose.append(make(r, b, a, t, level, "LOOSE"))
    out.sort(key=lambda e: (e.t_forming, e.level))
    return (out, near, loose) if extras else out
