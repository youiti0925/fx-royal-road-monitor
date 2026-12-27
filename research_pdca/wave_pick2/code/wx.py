"""EXPERIMENT. R2x / R3x = wave_pick R2 / R3 + void on an H4 close beyond 78.6% (../PREREG.md).
python -B wx.py  (counts)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/wave_pick/code"))
import numpy as np, pandas as pd
import wp
from wp import bars, far, reversal, seen
HERE = Path(__file__).resolve().parents[1]
VOID = 0.786
RULES = ("R2", "R2x", "R3", "R3x")
wp.RULES = RULES
wp.BINS = (("past end (<0)", -1e9, 0), ("0-38.2", 0, 38.2), ("38.2-50", 38.2, 50), ("50-61.8", 50, 61.8), ("61.8-78.6", 61.8, 78.6),
           ("78.6-100", 78.6, 100), ("past start (>=100)", 100, 1e9))


def live_x(b, k, voids=None, on=True):
    """wp.live with the void step; on=False must equal wp.live."""
    out, W, dead, c, counter = [], None, None, b["c"], None
    for i, P in enumerate(reversal(b, k)):
        sw = [(t, q, float(p)) for t, q, p, _ in P[-40:]]

        def passed(q, price, side):
            return bool(((c[q+1:i+1] - price) * side < 0).any())
        if not on and W and (c[i] - W[2]) * W[0] < 0:
            dead, W = (W[0], W[1]), None
        if W:
            side, q0, _ = W
            start_type = "L" if side > 0 else "H"
            for t, q, p in reversed(sw):
                if q <= q0: break
                if t != start_type or passed(q, p, side): continue
                if (far(b, side, q, i)[1] - far(b, side, q0, q)[1]) * side > 0:
                    W = (side, q, p); break
        if not W and dead:
            side = -dead[0]
            z = [(p * -side, q, p) for t, q, p in sw if q > dead[1] and t == ("L" if side > 0 else "H")]
            if z:
                _, q, p = max(z)
                if not passed(q, p, side): W = (side, q, p)
        if not W and not dead and len(sw) >= 2:
            (_, q, p), (t, _, _) = sw[-2], sw[-1]
            side = 1 if t == "H" else -1
            if not passed(q, p, side): W = (side, q, p)
        if on and W:
            side, q, p = W
            qe, pe = far(b, side, q, i)
            if (pe - c[i]) * side > VOID * (pe - p) * side:
                W = (-side, qe, pe); counter = (-side, qe)
                if voids is not None: voids.append(i)
        if W:
            side, q, p = W
            a = q + 1 if (side, q) == counter and q < i else q   # a counter-move lies after the old extreme's bar
            out.append(dict(side=side, s=(q, p), e=far(b, side, a, i), stale=False))
        else:
            out.append(None)
    return out


def compute(B, voids=None):
    voids = {} if voids is None else voids
    W = dict(R2=wp.live(B["H4"], 2.0), R3=wp.live(B["H4"], 3.0))
    for name, k in (("R2x", 2.0), ("R3x", 3.0)):
        W[name] = live_x(B["H4"], k, voids.setdefault(name, []))
    return W


if __name__ == "__main__":
    B = bars(); V = {}; W = compute(B, V)
    assert live_x(B["H4"], 2.0, on=False) == W["R2"] and live_x(B["H4"], 3.0, on=False) == W["R3"]
    d = wp.counts(B, W)
    d["voids"] = [len(V.get(r, [])) for r in d.rule]
    d.to_csv(HERE / "tables/counts.csv", index=False)
    print(d.T.to_string())
