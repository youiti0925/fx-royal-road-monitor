"""Common event type, life cycle (FORMING -> BROKEN -> RETESTED / INVALIDATED) and line derivation.
Every time field is decided from bars up to that time only and is never rewritten."""
from dataclasses import dataclass, field, asdict

import numpy as np

FAMILIES = ["double_top", "double_bottom", "head_and_shoulders", "inverse_head_and_shoulders",
            "triangle_asc", "triangle_desc", "triangle_sym"]
REVERSAL = FAMILIES[:4]
TOP_PARTS = {"double_top": ("T1", "T2"), "double_bottom": ("T1", "T2"),
             "head_and_shoulders": ("LS", "H", "RS"), "inverse_head_and_shoulders": ("LS", "H", "RS"),
             "triangle_asc": ("H1", "H2", "H3"), "triangle_desc": ("H1", "H2", "H3"),
             "triangle_sym": ("H1", "H2", "H3")}
SIDE = {"double_top": -1, "double_bottom": 1, "head_and_shoulders": -1, "inverse_head_and_shoulders": 1,
        "triangle_asc": 0, "triangle_desc": 0, "triangle_sym": 0}


@dataclass
class PatternEvent:
    detector: str
    pair: str
    tf: str
    level: int
    family: str
    side: int
    parts: dict  # name -> (bar index, price)
    neck_a: float
    neck_b: float
    height: float
    width: int
    atr: float
    quality: float
    subscores: dict = field(default_factory=dict)
    state: str = "FORMING"
    t_forming: int = -1
    t_broken: int | None = None
    t_retest: int | None = None
    t_invalid: int | None = None
    stop: float = np.nan
    target: float = np.nan
    # triangle only: the two boundary lines (a, b) and the initial gap
    upper: tuple | None = None
    lower: tuple | None = None

    def neck(self, i):
        return self.neck_a + self.neck_b * i

    def tops(self):
        return [self.parts[k] for k in TOP_PARTS.get(self.family, ()) if k in self.parts]

    def span(self):
        xs = [v[0] for v in self.parts.values()]
        return min(xs), max(xs)


def life_cycle(e: PatternEvent, b):
    """Fill state / lines using bars after e.t_forming."""
    n, a, t0 = len(b), e.atr, e.t_forming
    h, l, c = b.h, b.l, b.c
    tri = e.upper is not None
    end = min(n, t0 + 2 * max(e.width, 1) + 1)
    if tri:
        (ua, ub), (la, lb) = e.upper, e.lower
        apex = (ua - la) / (lb - ub) if lb != ub else np.inf
        for i in range(t0, end):
            if i > apex:
                e.t_invalid = i
                break
            if c[i] > ua + ub * i + 0.1 * a:
                e.side, e.t_broken = 1, i
                e.neck_a, e.neck_b = ua, ub
                break
            if c[i] < la + lb * i - 0.1 * a:
                e.side, e.t_broken = -1, i
                e.neck_a, e.neck_b = la, lb
                break
        ext = None
    else:
        ys = [p for _, p in e.tops()]
        ext = max(ys) if e.side < 0 else min(ys)
        for i in range(t0, end):
            if (e.side < 0 and h[i] > ext) or (e.side > 0 and l[i] < ext):
                e.t_invalid = i
                break
            if e.side * (c[i] - e.neck(i)) > 0.1 * a:
                e.t_broken = i
                break
    if e.t_broken is None:
        if e.t_invalid is None and t0 + 2 * e.width < n:
            e.t_invalid = t0 + 2 * e.width
        e.state = "INVALIDATED" if e.t_invalid is not None else "FORMING"
        return e
    i0, s = e.t_broken, e.side
    nk = e.neck(i0)
    if tri:
        other = e.lower if s > 0 else e.upper
        e.stop = other[0] + other[1] * i0 - s * 0.30 * a
        e.target = nk + s * e.height
    else:
        last = e.tops()[-1][1]
        e.stop = last - s * 0.30 * a
        e.target = nk + s * e.height
    e.state = "BROKEN"
    for i in range(i0 + 1, n):
        level = e.neck(i)
        if s * (c[i] - level) < -0.5 * a or (ext is not None and ((s < 0 and h[i] > ext) or (s > 0 and l[i] < ext))):
            e.t_invalid, e.state = i, "INVALIDATED"
            break
        if e.t_retest is None:
            if i <= i0 + 24:
                touch = h[i] if s < 0 else l[i]
                if abs(touch - level) <= 0.2 * a:
                    e._touched = True
            if getattr(e, "_touched", False) and s * (c[i] - level) > 0:
                e.t_retest, e.state = i, "RETESTED"
            elif i > i0 + 24 and not getattr(e, "_touched", False):
                pass
    return e


def same_tops(a_tops, b_tops, width):
    tol = max(2, 0.05 * width)
    return len(a_tops) == len(b_tops) and all(abs(x[0] - y[0]) <= tol for x, y in zip(a_tops, b_tops))


def same_place(fam, a_parts, b_parts, width):
    """Reversals: all tops within max(2, 5% width). Triangles (a PIP triangle has 5 named points, a zigzag one 6):
    every point of the smaller set has a same-side point of the other within tolerance."""
    if fam not in TOP_PARTS:  # flags / wedges (detector A only)
        return set(v[0] for v in a_parts.values()) == set(v[0] for v in b_parts.values())
    if not fam.startswith("triangle"):
        keys = TOP_PARTS[fam]
        if any(k not in a_parts or k not in b_parts for k in keys):
            return False
        return same_tops([a_parts[k] for k in keys], [b_parts[k] for k in keys], width)
    tol = max(2, 0.05 * width)
    small, big = sorted((a_parts, b_parts), key=len)
    ok = [any(m[0] == n[0] and abs(v[0] - w[0]) <= tol for m, w in big.items()) for n, v in small.items()
          if n[0] in "HL"]
    return len(ok) >= 4 and all(ok)


def dedupe(evs):
    """Same family and same place -> keep the earliest (ties: lower level, higher quality)."""
    out, by = [], {}
    for e in sorted(evs, key=lambda e: (e.t_forming, e.level, -e.quality)):
        lst = by.setdefault(e.family, [])
        if not any(same_place(e.family, e.parts, k.parts, max(e.width, k.width)) for k in lst[-60:]):
            lst.append(e)
            out.append(e)
    return out
