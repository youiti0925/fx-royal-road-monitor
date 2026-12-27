"""Measures of one block of closed bars [a..z] (inclusive). Recognition only, no trade outcomes."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/range_fix/code"))
import numpy as np, pandas as pd
from box import load_bars, clock

EDGE, LEG_REV = 0.15, 0.5       # edge zone and leg reversal, both as share of block height


def bars():
    return load_bars(("D", "H4"))


def longest_leg(h, l, rev):
    """longest one-way leg in bars; a leg ends at its extreme once price moves rev the other way."""
    d, best, hi, lo, piv = 0, 0, 0, 0, 0
    for i in range(1, len(h)):
        if d >= 0 and h[i] > h[hi]: hi = i
        if d <= 0 and l[i] < l[lo]: lo = i
        if d >= 0 and h[hi] - l[i] >= rev and i > hi:
            best, piv, d, lo = max(best, hi - piv), hi, -1, i
        elif d <= 0 and h[i] - l[lo] >= rev and i > lo:
            best, piv, d, hi = max(best, lo - piv), lo, 1, i
    last = hi if d == 1 else lo if d == -1 else len(h) - 1
    return max(best, last - piv, len(h) - 1 - last)


def measure(b, a, z):
    h, l, c = b["h"][a:z+1], b["l"][a:z+1], b["c"][a:z+1]
    top, bot = h.max(), l.min(); H = top - bot; mid = (top + bot) / 2; n = len(c)
    side = np.sign(c - mid); side = side[side != 0]
    k = n // 2
    return dict(top=top, bot=bot, n=n,
                cross=int((side[1:] != side[:-1]).sum()),
                upper=float((c > mid).mean()),
                drift=float((c[n-k:].mean() - c[:k].mean()) / H) if k else 0.0,
                top_bars=int((h >= top - EDGE * H).sum()), bot_bars=int((l <= bot + EDGE * H).sum()),
                leg=float(longest_leg(h, l, LEG_REV * H) / n),
                atr=float(H / np.median(b["a"][a:z+1])))


REF_V = {1: "not", 2: "range", 3: "not", 4: "unclear", 5: "range", 6: "unclear", 7: "not", 8: "range",
         9: "range", 10: "not", 11: "unclear", 12: "range"}


def refs(B):
    """the 12 boxes of docs/research/round107/b_new_boxes_*.png: (no, frame, first bar, last bar before the break)."""
    S = pd.read_csv(ROOT / "research_pdca/range_fix/tables/picture_sample.csv", parse_dates=["drawn_from", "end"])
    out = []
    for r in S[S.id.str.startswith("new")].itertuples():
        t = clock(B[r.frame]); a = int(t.get_loc(r.drawn_from)); e = int(t.get_loc(r.end))
        out.append((int(r.id[3:]), r.frame, a, e - 1))
    return out
