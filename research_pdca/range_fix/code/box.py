"""Range (box) recogniser: copy of the box part of scene4 plus a "goes back and forth" test. Recognition only.
NO trade outcomes. scene4 is imported read-only. Data: USDJPY bid 2022-02-11..2024-01-31."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/scene4/code"))
import numpy as np, pandas as pd
from core import Waves, states, load_bars, LOOK
from scene import wave_states, AGE

# need = turns from (ceiling or floor, the other); tol = turn must be within tol x ATR14 of the edge;
# tol_h = same as a share of box height (replaces tol); hmin = minimum height in ATR14; confirm = closes beyond to end
MAIN = dict(need=(2, 2), tol=1.0, tol_h=None, hmin=3.0, confirm=1)
VARIANTS = {"new 2+2 (main)": MAIN, "new 2+1": dict(MAIN, need=(2, 1)), "new 2+2 tol 0.5 ATR": dict(MAIN, tol=0.5),
            "new 2+2 tol 25% of height": dict(MAIN, tol_h=0.25), "new 2+2 height >= 2 ATR": dict(MAIN, hmin=2.0),
            "new 2+2 end: close beyond + next bar holds": dict(MAIN, confirm=2)}


def edge_visits(pts, top, bot, tol):
    """turns that reach the ceiling zone (C) or floor zone (F), same letter in a row merged."""
    out = []
    for p in pts:
        e = "C" if p[0] == "H" and top - p[2] <= tol else "F" if p[0] == "L" and p[2] - bot <= tol else None
        if e and not (out and out[-1][0] == e):
            out.append((e, p[1], p[2]))
    return out


def enough(v, need):
    n = sorted((sum(x[0] == "C" for x in v), sum(x[0] == "F" for x in v)), reverse=True)
    return n[0] >= need[0] and n[1] >= need[1]


def recognise(b, P, stop=None):
    """bar by bar; only bars <= i are used. box: left (first edge turn), start (bar it became known), end, top, bot."""
    h, l, c, a = b["h"], b["l"], b["c"], b["a"]
    W = Waves(b); boxes, box, floor_bar = [], None, 0
    for i in range(len(c) if stop is None else stop):
        W.step(i)
        if box:
            k = P["confirm"]
            up = all(c[i - j] > box["top"] for j in range(k) if i - j > box["start"])
            dn = all(c[i - j] < box["bot"] for j in range(k) if i - j > box["start"])
            if i - box["start"] >= k and (up or dn):
                box["end"], box["side"] = i, 1 if up else -1
                floor_bar, box = i, None
            continue
        if not np.isfinite(a[i]): continue
        pts = [p for p in W.children() if p[1] >= max(floor_bar, i - LOOK)]
        need_n = sum(P["need"])
        for j in range(len(pts) - need_n + 1):          # earliest first = longest stretch
            sub = pts[j:]
            hs = [p[2] for p in sub if p[0] == "H"]; ls = [p[2] for p in sub if p[0] == "L"]
            if not hs or not ls: continue
            top, bot = max(hs), min(ls)
            if top - bot < P["hmin"] * a[i]: continue
            cc = c[sub[0][1]:i+1]
            if cc.max() > top or cc.min() < bot: continue
            tol = P["tol_h"] * (top - bot) if P["tol_h"] else P["tol"] * a[i]
            v = edge_visits(sub, top, bot, tol)
            if v and v[0][1] == sub[0][1] and enough(v, P["need"]):
                box = dict(left=sub[0][1], start=i, end=None, top=top, bot=bot, side=0, visits=v, tol=tol)
                boxes.append(box); break
    return boxes


def legs(b, a, z, rev):
    """number of one-way legs in bars a..z-1 (a leg ends after a move of rev the other way)."""
    h, l = b["h"], b["l"]; d, n, hi, lo = 0, 0, h[a], l[a]
    for i in range(a + 1, z):
        if d >= 0 and h[i] > hi: hi = h[i]
        if d <= 0 and l[i] < lo: lo = l[i]
        if d == 0:
            if h[i] - lo >= rev: d, n, hi = 1, 1, h[i]
            elif hi - l[i] >= rev: d, n, lo = -1, 1, l[i]
        elif d == 1 and hi - l[i] >= rev: d, n, lo = -1, n + 1, l[i]
        elif d == -1 and h[i] - lo >= rev: d, n, hi = 1, n + 1, h[i]
    return max(n, 1)


def judge_old(b, x, P=MAIN):
    """the new test applied to the rectangle scene4 draws (left .. end)."""
    n = len(b["c"]); z = x["end"] if x["end"] is not None else n
    W = Waves(b)
    for i in range(min(z + 5, n)): W.step(i)
    pts = [p for p in W.children() if x["left"] <= p[1] < z]
    tol = P["tol_h"] * (x["top"] - x["bot"]) if P["tol_h"] else P["tol"] * b["a"][x["start"]]
    v = edge_visits(pts, x["top"], x["bot"], tol)
    c = b["c"][x["left"]:z]
    inside = bool(c.max() <= x["top"] and c.min() >= x["bot"])
    ok = inside and enough(v, P["need"]) and x["top"] - x["bot"] >= P["hmin"] * b["a"][x["start"]]
    k = legs(b, x["left"], z, 0.5 * (x["top"] - x["bot"]))
    why = "pass" if ok else "trend" if k == 1 else "V" if k == 2 else "other"
    return dict(ok=ok, why=why, visits=v, legs=k, C=sum(e[0] == "C" for e in v), F=sum(e[0] == "F" for e in v), inside=inside)


def dir_states(b, boxes):
    """copy of the direction part of scene4 wave_states V2, with the boxes given from outside."""
    c = b["c"]; v1, _ = states(b); W = Waves(b); out, after = [], None
    starts = {x["start"]: x for x in boxes}; ends = {x["end"]: x for x in boxes if x["end"] is not None}
    active = None
    for i in range(len(c)):
        W.step(i); d = v1[i]["dir"]
        if i in ends and ends[i] is active:
            after = dict(side=active["side"], bar=i, far=active["bot"] if active["side"] == 1 else active["top"])
            active = None
        if after:
            new = sum(x[1] > after["bar"] for x in W.big)
            if new >= 2 or (c[i] - after["far"]) * after["side"] < 0: after = None
        if i in starts: active, after = starts[i], None
        if active: d = 0
        elif after: d = after["side"]
        out.append(d)
    return np.array(out)


def clock(b):
    return pd.DatetimeIndex(b["start"]) + pd.Timedelta("7h")     # Japan time


def bars():
    return load_bars(("D", "H4", "H1"))
