"""Recogniser E2. Bar by bar, closed bars only. Recognition only, NO trade outcomes. Thresholds: ../ASSUMPTIONS.csv."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/range_fix2/code"))   # imported read-only
from e import recognise as recognise_E, span, late, END, LOOK
from measure import *
from core import Waves

T = dict(height_max=6.0, cross=6, drift=0.25, imbalance=0.20, edge=2, leg=0.50, height_min=3.0, minlen=24)


def fails(m):
    f = []
    if m["n"] < T["minlen"]: f.append("short")
    if m["atr"] < T["height_min"]: f.append("low")
    if m["atr"] > T["height_max"]: f.append("tall")
    if m["cross"] < T["cross"]: f.append("cross")
    if abs(m["upper"] - .5) > T["imbalance"]: f.append("imbalance")
    if abs(m["drift"]) > T["drift"]: f.append("drift")
    if min(m["top_bars"], m["bot_bars"]) < T["edge"]: f.append("edge")
    if m["leg"] > T["leg"]: f.append("leg")
    return f


def leg_ended(b, turn, s, m):
    """the block may start at turn s only if the leg that brought price into the band ENDED there.
    Arrival side = the last close before s that was outside the band. From below -> s must be a HIGH turn that is still the
    ceiling (no later bar beyond it by more than the 15% edge zone); from above -> a LOW turn that is still the floor."""
    c, z = b["c"], EDGE * (m["top"] - m["bot"])
    out = np.nonzero((c[:s] > m["top"]) | (c[:s] < m["bot"]))[0]
    need = None if not len(out) else ("H" if c[out[-1]] < m["bot"] else "L")
    ok = dict(H=b["h"][s] >= m["top"] - z, L=b["l"][s] <= m["bot"] + z)
    return (need is None or turn == need) and ok[turn]


def recognise(b):
    c, a = b["c"], b["a"]
    W = Waves(b); boxes, box, floor = [], None, 0
    for i in range(len(c)):
        W.step(i)
        if box:
            up, dn = c[i] > box["top"] + END * a[i], c[i] < box["bot"] - END * a[i]
            f = [] if (up or dn) else fails(measure(b, box["left"], i))   # (c) re-check the whole block at every bar
            if up or dn or f:
                box.update(end=i, side=1 if up else -1 if dn else 0,
                           why="close_above" if up else "close_below" if dn else " ".join(f))
                floor, box = i, None
            continue
        if not np.isfinite(a[i]): continue
        for t, s in sorted({(x[0], x[1]) for x in W.raw if x[1] >= max(floor, i - LOOK)}, key=lambda x: x[1]):
            if i - s + 1 < T["minlen"]: break
            if not np.isfinite(a[s]): continue
            m = measure(b, s, i)
            if not fails(m) and leg_ended(b, t, s, m):
                box = dict(left=s, start=i, end=None, side=0, why="open", top=m["top"], bot=m["bot"], at_known=m)
                boxes.append(box); break
    return boxes


# ---- immediate measures: each uses only the last N closed bars
def sma(c, n):
    return pd.Series(c).rolling(n).mean().to_numpy()


def immediate(b, N):
    c, h, l, a = (pd.Series(b[k]) for k in "chla")
    net = (c - c.shift(N)).abs(); path = c.diff().abs().rolling(N).sum()
    height = (h.rolling(N).max() - l.rolling(N).min()) / a.rolling(N).median()

    def flips(d):
        s = np.sign(d).replace(0, np.nan).ffill()
        x = ((s != s.shift()) & s.notna() & s.shift().notna()).astype(float)
        return x.where(d.shift(N - 1).notna()).rolling(N).sum()
    s20, s75 = c.rolling(20).mean(), c.rolling(75).mean()
    cross = flips(c - s20); gm = flips(s20 - s75)
    return dict(ratio=(net / path).to_numpy(), height=height.to_numpy(), sma20_cross=cross.to_numpy(),
                sma20_75_cross=(gm > 0).astype(float).where(gm.notna()).to_numpy())
