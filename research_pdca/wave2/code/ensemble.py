"""Consensus E = GEO (B) confirmed by a PIP (C) event: same family and side, tops within max(2, 5% width),
neckline within 0.15 height, PIP time in [t_forming - width, t_broken]. Parts / lines / states from GEO."""
import copy

from events import same_place


def combine(geo, pip):
    by = {}
    for p in pip:
        by.setdefault(p.family, []).append(p)
    out = []
    for g in geo:
        end = g.t_broken if g.t_broken is not None else (g.t_invalid if g.t_invalid is not None else 10**12)
        hit = None
        for p in by.get(g.family, ()):
            if not (g.t_forming - g.width <= p.t_forming <= end):
                continue
            if g.side and p.side and g.side != p.side:
                continue
            if not same_place(g.family, g.parts, p.parts, g.width):
                continue
            if g.upper is None:
                i = g.t_broken if g.t_broken is not None else max(g.t_forming, p.t_forming)
                if abs(g.neck(i) - p.neck(i)) > 0.15 * g.height:
                    continue
            hit = p
            break  # pip list is in time order: the earliest confirming event
        if hit is not None:
            e = copy.copy(g)
            e.detector = "E"
            e.subscores = dict(g.subscores, pip_score=hit.quality, t_pip=hit.t_forming)
            e.t_forming = max(g.t_forming, hit.t_forming)
            out.append(e)
    out.sort(key=lambda e: (e.t_forming, e.level))
    return out
