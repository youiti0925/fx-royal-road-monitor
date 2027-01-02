"""EXPERIMENT. Direction labels L0 / L1 / L1k (../PREREG.md). Known at each bar's close only."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/triple_dir/code"))
import numpy as np, pandas as pd
import td
from td import reversal, put, load_bars, bars_until      # noqa: F401

SIZES = ("2ATR", "5-5", "10-10")
TFS = ("H4", "H1")
LABELS = ("L0", "L1", "L1k")
UP, DOWN, BUP, BDN, NONE = 1, -1, 2, -2, 0


def fractal(b, N):
    h, l = b["h"], b["l"]; P = []
    for i in range(len(h)):
        p = i - N
        if p >= N:
            f = []
            if h[p] > h[p-N:p].max() and h[p] > h[p+1:i+1].max(): f.append(("H", p, h[p], i))
            if l[p] < l[p-N:p].min() and l[p] < l[p+1:i+1].min(): f.append(("L", p, l[p], i))
            if len(f) == 2 and P and P[-1][0] == "L": f.reverse()
            for x in f: put(P, *x)
        yield P


def swings(b, size):
    return reversal(b, 2.0) if size == "2ATR" else fractal(b, int(size.split("-")[0]))


def labels(c, gen):
    """c: closes; gen: per bar the swing list. -> {label: states}, {label: break events}, final swing list."""
    n = len(c); out = {k: np.zeros(n, int) for k in LABELS}; ev = {"L1": [], "L1k": []}
    st = {"L1": NONE, "L1k": NONE}; brk = {"L1": 0, "L1k": 0}; prev = None; P = []
    for i, P in enumerate(gen):
        H = [x for x in P[-5:] if x[0] == "H"][-2:]; L = [x for x in P[-5:] if x[0] == "L"][-2:]
        cur = tuple(tuple(x) for x in P[-3:]); changed = cur != prev; prev = cur
        l0 = NONE
        if len(H) == 2 and len(L) == 2:
            u = np.sign(H[1][2] - H[0][2]); v = np.sign(L[1][2] - L[0][2])
            l0 = int(u) if u == v else 0
        out["L0"][i] = l0
        for k in ("L1", "L1k"):
            s = st[k]

            def go(new, level):
                brk[k] = i
                ev[k].append(dict(bar=i, sw=level[1], price=float(level[2]), old=s, new=new))
                return new
            if s in (BUP, BDN):
                new = [x for x in P[-2:] if x[3] == i and x[1] >= brk[k]]
                for x in sorted(new, key=lambda x: x[1]):
                    if x[0] == "L" and len(L) == 2 and L[1][2] > L[0][2]: s = UP
                    elif x[0] == "H" and len(H) == 2 and H[1][2] < H[0][2]: s = DOWN
                if s == BUP and L and c[i] < L[-1][2]: s = go(BDN, L[-1])
                elif s == BDN and H and c[i] > H[-1][2]: s = go(BUP, H[-1])
            elif changed and (k == "L1" or s == NONE):
                s = l0
            if s == DOWN and H and c[i] > H[-1][2]: s = go(BUP, H[-1])
            elif s == UP and L and c[i] < L[-1][2]: s = go(BDN, L[-1])
            st[k] = out[k][i] = s
    return out, ev, P


def compute(bars):
    """{(tf, size): (states, events, swing list)}"""
    return {(tf, z): labels(bars[tf]["c"], swings(bars[tf], z)) for tf in TFS for z in SIZES}


def at_ends(bars, tf, series, T, fill=NONE):
    """value of a tf series at the last tf bar ended at or before each time in T."""
    i = np.searchsorted(bars[tf]["end"], T, side="right") - 1
    return np.where(i >= 0, series[np.maximum(i, 0)], fill)
