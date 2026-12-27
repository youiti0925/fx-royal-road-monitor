"""EXPERIMENT (study gate not passed). Target places, RR split, target/stop exits. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
RR = Path(__file__).resolve().parents[1]
ROOT = RR.parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/entry3/code"))
from e3 import *            # noqa: E402,F403
from e3 import M, K, PIP    # noqa: E402
import numpy as np, pandas as pd

ENTRIES = ("E1", "E2a", "E2", "E3")
NAME = {"E1": "E1 (AI assumption)", "E2a": "E2a (diagnostic)", "E2": "E2", "E3": "E3"}


def swing_points(line):
    """{'H': (known_bar, price), 'L': ...}: every swing of the line timeframe at the bar it became known."""
    out = {"H": [], "L": []}
    for i, P in enumerate(M["reversal"](line, K)):
        if P and P[-1][3] == i: out[P[-1][0]].append((i, P[-1][2]))
    return {k: (np.array([x[0] for x in v], int), np.array([x[1] for x in v], float)) for k, v in out.items()}


def places(W, s, entry, S, pts, k):
    """(T1, T2) with k line bars closed; None if no place ahead."""
    sg = s["side"]
    t1 = W.candidates(s, entry, S, k)[1]
    known, price = pts["H" if sg > 0 else "L"]
    p = price[known < k]; p = p[sg * (p - entry) > 0]
    t2 = None if not len(p) else float(p.min() if sg > 0 else p.max())
    return (None if t1 is None else float(t1)), t2


def nearer(sg, a, b):
    v = [x for x in (a, b) if x is not None]
    return None if not v else (min(v) if sg > 0 else max(v))


def first_true(f, i, hi, step=20000):
    while i < hi:
        j = min(i + step, hi); x = f(slice(i, j))
        if x.any(): return i + int(np.argmax(x))
        i, step = j, step * 2
    return None


def simulate(W, sg, i, hi, entry, stop, target, be):
    """target/stop only. -> (j, exit, how)"""
    hitS = lambda level: (lambda x: W.bl[x] <= level) if sg > 0 else (lambda x: W.ah[x] >= level)
    hitT = (lambda x: W.bh[x] >= target) if sg > 0 else (lambda x: W.al[x] <= target)
    jS, jT = first_true(hitS(stop), i, hi), first_true(hitT, i, hi)
    level, how = stop, "stop"
    if be:
        one = entry + (entry - stop)
        jm = first_true((lambda x: W.bh[x] >= one) if sg > 0 else (lambda x: W.al[x] <= one), i, hi)
        if jm is not None and (jS is None or jm < jS) and (jT is None or jm < jT):
            jS, level, how = first_true(hitS(entry), jm + 1, hi), entry, "be"
    op = lambda j: W.bo[j] if sg > 0 else W.ao[j]
    if jS is not None and (jT is None or jS <= jT):
        return jS, (min(level, op(jS)) if sg > 0 else max(level, op(jS))), how
    if jT is not None:
        return jT, (max(target, op(jT)) if sg > 0 else min(target, op(jT))), "tp"
    return hi - 1, (W.bc[hi - 1] if sg > 0 else W.ac[hi - 1]), "end"


def candidates_list(W, src, pts, lo, hi):
    """signals of one year with entry price and places, in entry3's order."""
    b, t, out = W.B["M15"], W.t, []
    for s in sorted(src, key=lambda s: (s["end"], s["dist"])):
        i = int(np.searchsorted(t, b["end"][s["i"]]))
        if not lo <= i < hi: continue
        sg = s["side"]; entry = W.ao[i] if sg > 0 else W.bo[i]
        if sg * (entry - s["stop"]) <= 0: continue
        t1, t2 = places(W, s, entry, W.S4, pts, int(np.searchsorted(W.B["H4"]["end"], t[i], side="right")))
        out.append(dict(s=s, sg=sg, i=i, entry=entry, T1=t1, T2=t2, T12=nearer(sg, t1, t2)))
    return out


def run_group(W, cands, key, taken_group, be, hi):
    out, last, used = [], {}, set()
    for c in cands:
        s, sg, i, entry, tg = c["s"], c["sg"], c["i"], c["entry"], c[key]
        if tg is None: continue
        rr = sg * (tg - entry) / (sg * (entry - s["stop"]))
        if (rr >= 2.0) != taken_group: continue
        if (i, sg) in used or any(last.get(q, -1) >= i for q in s["members"]): continue
        j, ex, how = simulate(W, sg, i, hi, entry, s["stop"], tg, be)
        used.add((i, sg))
        for q in s["members"]: last[q] = max(last.get(q, -1), j)
        out.append(dict(side=sg, i=i, j=j, entry=entry, exit=ex, pips=sg * (ex - entry) / PIP - 0.5, how=how, stop=s["stop"], target=tg,
                        stopd=sg * (entry - s["stop"]) / PIP, tgtd=sg * (tg - entry) / PIP, rr=rr, sig=s))
    return out
