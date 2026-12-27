"""Three "no flow now" states, computable at each closed bar. 「実験」. No trade outcomes here. Definitions: ../ASSUMPTIONS.csv."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "research_pdca/range_fix3/code"), str(ROOT / "research_pdca/sma_1h/code")]
import numpy as np, pandas as pd
import e2                                   # imported read-only
from e2 import bars, clock, measure, span, late, Waves, END, LOOK, EDGE, T
import detect                               # sma_1h, imported read-only

LOW = 4.0                                   # E3: imbalance rule dropped at or below this height (ATR14)
FLAT_SLOPE, FLAT_N = detect.MID["slope"], 24   # slide 9 bullet 1: same threshold the sma_1h code already uses
TANGLE_N, TANGLE_K = 38, 3                  # slide 9 picture: 38 candles wide, 20 SMA goes across the 75 SMA 3 times


def fails3(m):
    f = e2.fails(m)
    if m["atr"] <= LOW and "imbalance" in f: f.remove("imbalance")
    return f


def recognise3(b):
    """E2 without the start-leg rule, imbalance dropped for low bands. Re-checked at every bar."""
    c, a = b["c"], b["a"]
    W = Waves(b); boxes, box, floor = [], None, 0
    for i in range(len(c)):
        W.step(i)
        if box:
            up, dn = c[i] > box["top"] + END * a[i], c[i] < box["bot"] - END * a[i]
            f = [] if (up or dn) else fails3(measure(b, box["left"], i))
            if up or dn or f:
                box.update(end=i, side=1 if up else -1 if dn else 0,
                           why="close_above" if up else "close_below" if dn else " ".join(f))
                floor, box = i, None
            continue
        if not np.isfinite(a[i]): continue
        for s in sorted({x[1] for x in W.raw if x[1] >= max(floor, i - LOOK)}):
            if i - s + 1 < T["minlen"]: break
            if not np.isfinite(a[s]): continue
            m = measure(b, s, i)
            if not fails3(m):
                box = dict(left=s, start=i, end=None, side=0, why="open", top=m["top"], bot=m["bot"], at_known=m)
                boxes.append(box); break
    return boxes


def known_mask(boxes, n):
    """True at bar i when, after bar i closed, a box is known and not yet broken."""
    m = np.zeros(n, bool)
    for x in boxes:
        m[x["start"]:span(x, n)[1] + 1] = True
    return m


def sma_state(c, a):
    s = pd.Series(c); s20, s75 = s.rolling(20).mean().to_numpy(), s.rolling(75).mean().to_numpy()
    slope = np.r_[np.full(FLAT_N, np.nan), s75[FLAT_N:] - s75[:-FLAT_N]] / a
    flat = np.abs(slope) < FLAT_SLOPE
    side = pd.Series(np.sign(s20 - s75)).replace(0, np.nan).ffill()
    x = ((side != side.shift()) & side.notna() & side.shift().notna()).astype(float)
    tangled = (x.rolling(TANGLE_N).sum() >= TANGLE_K).to_numpy()
    return flat, tangled


class State:
    def __init__(self):
        self.W = W = detect.H1()
        self.B = bars(); self.C = clock(self.B["H4"])
        h4 = self.B["H4"]; h1 = W.D.B["H1"]; n = len(h4["c"])
        assert max(h4["end"].max(), h1["end"].max()) <= np.datetime64("2024-02-01")
        self.BX = {"N1": e2.recognise(h4), "N2": recognise3(h4)}
        self.h4 = {k: known_mask(v, n) for k, v in self.BX.items()}
        self.flat, self.tangled = sma_state(h1["c"], h1["a"])
        n3 = self.flat | self.tangled
        # H1 decision time = close of the H1 bar; N1/N2 = last H4 bar closed by then
        j = np.searchsorted(h4["end"], h1["end"], side="right") - 1
        self.h1 = {k: np.where(j >= 0, v[np.clip(j, 0, None)], False) for k, v in self.h4.items()}
        self.h1["N3"] = n3
        # for the H4 strip: N3 of the last H1 bar closed by the H4 close
        i = np.searchsorted(h1["end"], h4["end"], side="right") - 1
        self.h4["N3"] = np.where(i >= 0, n3[np.clip(i, 0, None)], False)
