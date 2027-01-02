"""EXPERIMENT (study gate not passed). Entry at the end of the pullback vs dow_ride; same exit. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/dow_ride/code"))
from dow import DowWorld, run as dow_run, M, K, TOL, MID_Y, PIP   # noqa: E402
import numpy as np, pandas as pd

VARS = ("X0", "PB1", "PB2", "PB3")
FR = ("H1", "H4")
HIGHER = {"H1": "H4", "H4": "D"}
X0_TOTALS = {("H1", 1): -1321, ("H1", 2): -254, ("H4", 1): 767, ("H4", 2): 317}
NEAR = 0.5


def marks_per_bar(b):
    for P in M["reversal"](b, K):
        yield P


def state(b):
    """per bar: +1 / -1 / 0 from the last two known highs and lows."""
    a = b["a"]; out = np.zeros(len(b["c"]), int)
    for i, P in enumerate(marks_per_bar(b)):
        H = [x for x in P if x[0] == "H"][-2:]; L = [x for x in P if x[0] == "L"][-2:]
        if len(H) < 2 or len(L) < 2: continue
        for sg in (1, -1):
            if all(sg * (y[2] - x[2]) > TOL * a[y[1]] for x, y in (H, L)): out[i] = sg
    return out


def run(b, v, hs=None):
    """hs: higher-frame state per bar of b. Returns want, level, entry signals (bar, side, pivot price)."""
    c, a = b["c"], b["a"]; n = len(c)
    want, level, sig = np.zeros(n, int), np.full(n, np.nan), []
    pos, lv, used = 0, np.nan, set()

    def rising(x, y, sg):
        return sg * (y[2] - x[2]) > TOL * a[y[1]]

    for i, P in enumerate(marks_per_bar(b)):
        H = [x for x in P if x[0] == "H"][-2:]; L = [x for x in P if x[0] == "L"][-2:]
        if pos:
            new = L if pos > 0 else H
            if new and pos * (new[-1][2] - lv) > 0: lv = new[-1][2]
            if pos * (c[i] - lv) < 0: pos, lv = 0, np.nan
        for sg, mine, other in ((1, H, L), (-1, L, H)):     # long: mine = highs, other = lows
            if len(other) < 2: continue
            if v == "X0":
                if not mine: continue
                key = (sg, mine[-1][1])
                if key in used or not rising(*other, sg) or not sg * (c[i] - mine[-1][2]) > 0: continue
                used.add(key)
            else:
                new = other[-1]
                if not (P[-1][1] == new[1] and new[3] == i): continue     # the low became known on this bar
                if len(mine) < 2 or not rising(*other, sg) or not rising(*mine, sg): continue
                if v in ("PB2", "PB3") and hs[i] != sg: continue
                if v == "PB3" and not sg * (new[2] - mine[-2][2]) <= NEAR * a[new[1]]: continue
            if pos == 0:
                pos, lv = sg, other[-1][2]
                sig.append((i, sg, lv))
        want[i], level[i] = pos, lv
    return want, level, sig


def higher_state(B, tf, upto=None):
    """state of the higher frame as known at each tf bar close."""
    h = B[HIGHER[tf]]; b = B[tf]
    s = state(h)
    k = np.searchsorted(h["end"], b["end"], side="right") - 1
    out = np.where(k >= 0, s[np.maximum(k, 0)], 0)
    return out if upto is None else out[:upto]


class PBWorld(DowWorld):
    def __init__(self):
        super().__init__()
        self.HS = {tf: higher_state(self.B, tf) for tf in FR}
        self.V = {(tf, v): run(self.B[tf], v, self.HS[tf]) for tf in FR for v in VARS}
        for tf in FR:                                   # X0 here must be dow_ride itself
            assert (self.V[tf, "X0"][0] == self.D[tf][0]).all()
            for y in (1, 2):
                got = round(self.dow(tf, y).pips.sum())
                assert got == X0_TOTALS[tf, y], (tf, y, got)

    def vrides(self, tf, v, y):
        J, I, hi = self.fills(tf, y)
        return self._rides(J, I, hi, self.V[tf, v][0])

    def check_no_lookahead(self):
        for tf in FR:
            b = self.B[tf]; h = self.B[HIGHER[tf]]
            for n in (500, 1500, len(b["c"]) * 2 // 3):
                cb = {k: x[:n] for k, x in b.items()}
                ch = {k: x[h["end"] <= cb["end"][-1]] for k, x in h.items()}
                hs = higher_state({tf: cb, HIGHER[tf]: ch}, tf)
                for v in VARS:
                    assert (run(cb, v, hs)[0] == self.V[tf, v][0][:n]).all(), (tf, v, n)
