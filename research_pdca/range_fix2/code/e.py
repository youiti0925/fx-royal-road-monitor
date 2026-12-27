"""Recogniser E / E-early. Bar by bar, closed bars only. Recognition only, NO trade outcomes.

Start of a block: at bar i the candidates are the confirmed small turns (scene4 Waves: highest/lowest of 5 bars each
side) after the previous box ended and no more than LOOK bars back, i.e. places where a leg ended. The EARLIEST one
whose stretch [turn..i] passes every test is taken (the longest block). A leg that only brought price into the area is
left out because a stretch containing it fails drift / time balance / longest leg.
Edges = highest high / lowest low of that stretch, frozen at the bar it first qualifies ("known").
End = first close more than END x ATR14 beyond an edge."""
from measure import *
from core import Waves

# thresholds: see ASSUMPTIONS.csv
T = dict(cross=4, imbalance=0.20, drift=0.22, edge=2, leg=0.50, height=3.0)
END, LOOK = 0.25, 150
MINLEN = {"E": 24, "E-early": 12}


def fails(m, minlen):
    f = []
    if m["n"] < minlen: f.append("short")
    if m["atr"] < T["height"]: f.append("height")
    if m["cross"] < T["cross"]: f.append("cross")
    if abs(m["upper"] - .5) > T["imbalance"]: f.append("imbalance")
    if abs(m["drift"]) > T["drift"]: f.append("drift")
    if min(m["top_bars"], m["bot_bars"]) < T["edge"]: f.append("edge")
    if m["leg"] > T["leg"]: f.append("leg")
    return f


def recognise(b, minlen):
    c, a = b["c"], b["a"]
    W = Waves(b); boxes, box, floor = [], None, 0
    for i in range(len(c)):
        W.step(i)
        if box:
            up, dn = c[i] > box["top"] + END * a[i], c[i] < box["bot"] - END * a[i]
            if up or dn:
                box["end"], box["side"] = i, 1 if up else -1
                floor, box = i, None
            continue
        if not np.isfinite(a[i]): continue
        for s in sorted({x[1] for x in W.raw if x[1] >= max(floor, i - LOOK)}):
            if i - s + 1 < minlen: break
            if not np.isfinite(a[s]): continue
            m = measure(b, s, i)
            if not fails(m, minlen):
                box = dict(left=s, start=i, end=None, side=0, top=m["top"], bot=m["bot"], at_known=m)
                boxes.append(box); break
    return boxes


def span(x, n):
    """bar indices of the box: left .. bar before the breaking close (or last bar of data)."""
    return x["left"], (x["end"] - 1 if x["end"] is not None else n - 1)


def late(x, n):
    """share of the box's life already over when it became known."""
    a, z = span(x, n)
    return (x["start"] - a) / max(1, z + 1 - a)
