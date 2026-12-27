"""EXPERIMENT (study gate not passed). Ride a Dow wave: on at the renewed high, off when the last pullback low breaks. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/sma_ride2/code"))
from ride2 import World2, MID_Y, PIP   # noqa: E402
import numpy as np, pandas as pd

# wave_marks functions, loaded without running its main() (which would rewrite figures)
_f = ROOT / "research_pdca/wave_marks/code/marks.py"
M = {"__file__": str(_f), "__name__": "marks_lib"}
exec(compile(_f.read_text().rsplit("\nmain()", 1)[0], str(_f), "exec"), M)
K, TOL = 2.0, M["TOL"]          # marking B; 0.5 ATR "equal"


def run(b):
    """per bar: position wanted after the close (+1/-1/0) and the exit level in force for it (nan when flat)."""
    h, l, c, a = b["h"], b["l"], b["c"], b["a"]
    n = len(c)
    want, level = np.zeros(n, int), np.full(n, np.nan)
    pos, lv, used, P = 0, np.nan, set(), []

    def rising(x, y, sg):
        return sg * (y[2] - x[2]) > TOL * a[y[1]]

    for i, P in enumerate(M["reversal"](b, K)):
        H = [x for x in P if x[0] == "H"][-2:]; L = [x for x in P if x[0] == "L"][-2:]
        if pos:                                   # move the level (only in the ride's favour), then test the body close
            new = (L if pos > 0 else H)
            if new and pos * (new[-1][2] - lv) > 0: lv = new[-1][2]
            if pos * (c[i] - lv) < 0: pos, lv = 0, np.nan
        for sg, mine, other in ((1, H, L), (-1, L, H)):
            if not mine or len(other) < 2: continue
            key = (sg, mine[-1][1])
            if key in used or not rising(*other, sg) or not sg * (c[i] - mine[-1][2]) > 0: continue
            used.add(key)
            if pos == 0: pos, lv = sg, other[-1][2]
        want[i], level[i] = pos, lv
    return want, level, P


class DowWorld(World2):
    def __init__(self):
        super().__init__()
        self.D = {tf: run(self.B[tf]) for tf in ("H1", "H4")}

    def _rides(self, J, I, hi, want):
        w = want[J]
        ch = np.flatnonzero(np.r_[True, w[1:] != w[:-1]])
        out, slots = [], []
        for n, k in enumerate(ch):
            s = int(w[k])
            if s == 0: continue
            nxt = ch[n + 1] if n + 1 < len(ch) else None
            out.append((s, int(I[k]), None if nxt is None else int(I[nxt])))
            slots.append((k, len(I) if nxt is None else nxt))
        d = self.table(out, hi)
        d["k0"] = [a for a, _ in slots]; d["k1"] = [b for _, b in slots]
        return d

    def dow(self, tf, y):
        J, I, hi = self.fills(tf, y)
        return self._rides(J, I, hi, self.D[tf][0])

    def whole(self, tf, want):
        """both years in one piece (pictures only): no cut at the year boundary."""
        x = self.S[tf]
        first = np.flatnonzero(np.isfinite(x["s75"]))[1]
        J = np.arange(first, len(x["c"])); I = np.searchsorted(self.t, x["end"][J])
        ok = I < len(self.t); J, I = J[ok], I[ok]
        keep = np.r_[I[1:] != I[:-1], True]; J, I = J[keep], I[keep]
        return self._rides(J, I, len(self.t), want), J
