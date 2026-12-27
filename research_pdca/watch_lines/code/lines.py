"""観測専用. Horizontal lines, their life, their touches. No entries, no trades. Rules: ../README.md, ../ASSUMPTIONS.csv"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/scene4/code"))
import numpy as np, pandas as pd
from core import load_bars          # FXCM M1, 2022-02-11 <= t < 2024-02-01

# marks.py runs its own main() (rewrites round113 pictures) when imported, so take its definitions only.
_M = {"__file__": str(ROOT / "research_pdca/wave_marks/code/marks.py"), "__name__": "marks_defs"}
_src = Path(_M["__file__"]).read_text(encoding="utf-8")
assert _src.rstrip().endswith("\nmain()")
exec(compile(_src.rstrip()[:-len("main()")], _M["__file__"], "exec"), _M)
reversal = _M["reversal"]           # marks A (k=3) / B (k=2)

SAME, BRK, TOUCH, AWAY = 0.5, 0.3, 0.25, 1.0     # x H4 ATR14
BOX = 360                                        # H4 bars = 60 trading days (random lines)
NAMES = {"L1": "L1：4時間足で2回止まった値段（小さめの山と谷＝2倍戻り）",
         "L2": "L2：日足の山と谷の値段（全部）",
         "L3": "L3：4時間足で2回止まった値段（大きい山と谷＝3倍戻りだけ）"}

B = load_bars(("D", "H4"))
H, D = B["H4"], B["D"]
O, Hi, Lo, C, A = (H[k] for k in "ohlca")
N = len(C)
assert pd.Timestamp(H["end"][-1]) <= pd.Timestamp("2024-02-01")
NEXT = np.r_[C[1:], np.nan]
PREV = np.r_[C[0], C[:-1]]


def points(b, k):
    """every swing point exactly as known at the bar it became known: (type, bar, price, known)."""
    out = []
    for i, P in enumerate(reversal(b, k)):
        if P and P[-1][3] == i:
            out.append(tuple(P[-1]))
    return out


def breaks(price, sg):
    """K28: close beyond the line by 0.3 ATR and the next close still beyond. sg=+1 line is support. Index = break bar."""
    return (sg * (C - price) < -BRK * A) & (sg * (NEXT - price) < 0)


def first(mask, a):
    if a >= len(mask): return None
    i = int(np.argmax(mask[a:]))
    return a + i if mask[a + i] else None


def life(price, born, sg):
    """flip = bar whose close confirms the first break; end = bar confirming the break back (None = still alive)."""
    j = first(breaks(price, sg), born)
    if j is None: return None, None
    j2 = first(breaks(price, -sg), j + 2)
    return j + 1, None if j2 is None else j2 + 1


def alive(z, t):
    """role (+1 support, -1 resistance) of line z while bar t is forming, else 0. Uses closes before t only."""
    if t < z["born"] or (z["end"] is not None and t > z["end"]): return 0
    return -z["sg"] if z["flip"] is not None and t > z["flip"] else z["sg"]


def make(price, born, sg, pts):
    flip, end = life(price, born, sg)
    return dict(price=float(price), born=int(born), sg=sg, flip=flip, end=end, pts=pts)


def twice(k):
    """L1 / L3: a new point within 0.5 ATR of an earlier same-kind point, with no break of the level in between."""
    out, seen = [], []
    for p in points(H, k):
        typ, i, v, known = p
        born = known + 1
        sg = 1 if typ == "L" else -1
        for q in reversed([q for q in seen if q[0] == typ]):
            if abs(v - q[2]) > SAME * A[i]: continue
            lv = (v + q[2]) / 2
            if breaks(lv, sg)[q[1]:known].any(): continue
            if born < N and not any(alive(z, born) and abs(z["price"] - lv) <= SAME * A[i] for z in out):
                out.append(make(lv, born, sg, [(q[1], q[2]), (i, v)]))
            break
        seen.append(p)
    return out


def daily():
    """L2: every daily swing point (marks B on daily bars), known at that daily close."""
    out = []
    for typ, i, v, known in points(D, 2.0):
        born = int(np.searchsorted(H["start"], D["end"][known]))
        if born >= N: continue
        # position of the daily extreme on the H4 bars (drawing only)
        a, b = np.searchsorted(H["start"], D["start"][i]), np.searchsorted(H["start"], D["end"][i])
        x = int(a + (np.argmax(Hi[a:b]) if typ == "H" else np.argmin(Lo[a:b]))) if b > a else int(a)
        out.append(make(v, born, 1 if typ == "L" else -1, [(x, v)]))
    return out


def build():
    return {"L1": twice(2.0), "L2": daily(), "L3": twice(3.0)}


def touches(z):
    """touch episodes after the line is known: (bar, role, result) result 1 bounce, -1 break, 0 not decided."""
    L = z["price"]
    end = N - 1 if z["end"] is None else z["end"]
    segs = [(z["born"], end if z["flip"] is None else z["flip"], z["sg"])]
    if z["flip"] is not None: segs.append((z["flip"] + 1, end, -z["sg"]))
    out = []
    for a, b, sg in segs:
        if b < a: continue
        ext, fav = (Lo, Hi) if sg > 0 else (Hi, Lo)
        band = sg * (ext - L) <= TOUCH * A
        cand = band & ~np.r_[False, band[:-1]] & (sg * (PREV - L) >= -BRK * A)
        bk = breaks(L, sg)
        done = -1
        for t in (np.flatnonzero(cand[a:b + 1]) + a):
            t = int(t)
            if t <= done: continue
            need = AWAY * A[t]
            if sg * (C[t] - L) >= need:
                u, res = t, 1
            else:
                k = first(bk, t)
                v = first(sg * (fav - L) >= need, t + 1)
                if v is not None and (k is None or v <= k): u, res = v, 1
                elif k is not None: u, res = k + 1, -1
                else: u, res = N, 0
            out.append((t, sg, res))
            done = u
    return out


def box(born):
    a = max(born - BOX, 0)
    return Lo[a:born].min(), Hi[a:born].max()
