"""EXPERIMENT (study gate not passed). Entry comparison at the double bottom/top. Rules: ../PREREG.md
W slots: "H4" = line frame, "D" = swing frame, "M15" = shape frame / entry clock (as line_shape_small)."""
import pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/line_shape_small/code"))
import small as SM                                            # noqa: E402
from small import slots, trades, ends, set_wl, W2, L0, M, K, WL, watch_lines, band_states, retest, PIP, load_bars   # noqa: E402,F401
from ls import TOL, STOPB, NEAR, BRK, LEFT                    # noqa: E402
import numpy as np, pandas as pd

SCR = Path("/tmp/claude-0/s/297670254253/scratchpad")
SIZES = ("big", "small", "tiny")
JA = {"big": "大きい波", "small": "小さい版", "tiny": "もっと小さい版"}
BARLEN = {"big": np.timedelta64(4, "h"), "small": np.timedelta64(1, "h"), "tiny": np.timedelta64(15, "m")}   # line frame
COMBOS = [("E1", "N"), ("E1", "MM"), ("E1", "Q7")] + [(e, x) for e in ("E2a", "E2", "E3") for x in ("MM", "Q7")]


class W3(W2):
    def target(self, s, entry, i):
        if s.get("mode") == "n": return s["neck"] if s["side"] * (s["neck"] - entry) > 0 else None
        return super().target(s, entry, i)


def signals(line, b, S, kind, diag=None):
    """kind: LS (copy of ls.shapes, for the self-check), E2a, E1. Uses only bars <= t."""
    o, h, l, c, a = (b[q] for q in "ohlca")
    opened = np.searchsorted(line["end"], b["start"], side="right")
    sigs, last_sig, done, lost = [], {}, set(), set()

    def band(sg, i1, p1, i2, p2, t):
        k1, kn = int(opened[i1]), int(opened[t])
        if k1 < 14: return None
        A = line["a"][k1 - 1]; low = min(p1, p2) if sg > 0 else max(p1, p2); cands = []
        for comp, lo, hi, role in S[k1]:
            if role != sg: continue
            zl, zh = lo - NEAR * A, hi + NEAR * A
            if not (zl <= p1 <= zh and zl <= p2 <= zh): continue
            outside = np.flatnonzero((c[:i1] > zh) | (c[:i1] < zl)) if i1 < 5000 else None
            if outside is None:                                # same as above, searched backwards
                j = i1
                while True:
                    j0 = max(j - 5000, 0); x = c[j0:j]
                    outside = np.flatnonzero((x > zh) | (x < zl)) + j0
                    if len(outside) or j0 == 0: break
                    j = j0
            if not len(outside) or sg * (c[outside[-1]] - (zh if sg > 0 else zl)) <= 0: continue
            if (h[i1:t + 1].min() <= lo - LEFT * A) if sg > 0 else (l[i1:t + 1].max() >= hi + LEFT * A): continue
            if not any(r == sg and set(cm) & set(comp) for cm, _, _, r in S[kn]): continue
            if any(last_sig.get(q, -1) >= min(i1, i2) for q in comp): continue
            cands.append((max(lo - low, low - hi, 0.0), comp, lo, hi))
        if not cands: return None
        dist, comp, lo, hi = min(cands)
        for q in comp: last_sig[q] = t
        return dict(dist=dist, members=comp, lo=lo, hi=hi, A=A)

    def add(sg, t, i1, p1, iN, neck, i2, p2, z):
        low = min(p1, p2) if sg > 0 else max(p1, p2)
        sigs.append(dict(side=sg, i=t, t=t, stop=low - sg * STOPB * a[i2], i1=i1, p1=p1, iN=iN, neck=neck, i2=i2, p2=p2,
                         meas=neck + (neck - low), end=b["end"][t], **z))

    for t, P in enumerate(M["reversal"](b, K)):
        if t < 2: continue
        if kind == "E1":
            pairs = []
            if len(P) >= 2: pairs.append((P[-2], P[-1]))
            if len(P) >= 3 and P[-1][0] == P[-3][0]: pairs.append((P[-3], P[-2]))
            for (typ1, i1, p1, _), (_, iN, neck, kH) in pairs:
                sg = 1 if typ1 == "L" else -1
                if (sg, i1) in done or t <= iN + 1: continue
                if not (c[t] > h[t - 1] if sg > 0 else c[t] < l[t - 1]): continue
                seg = l[iN + 1:t + 1] if sg > 0 else h[iN + 1:t + 1]
                i2 = iN + 1 + int(np.argmin(seg) if sg > 0 else np.argmax(seg))
                if i2 >= t or not np.isfinite(a[i2]): continue
                p2 = l[i2] if sg > 0 else h[i2]
                if abs(p1 - p2) > TOL * a[i2]: continue
                earlier = (c[i2 + 1:t] > h[i2:t - 1]) if sg > 0 else (c[i2 + 1:t] < l[i2:t - 1])
                if earlier.any():
                    first = i2 + 1 + int(np.argmax(earlier))
                    if first < kH: lost.add((sg, i1, i2))
                    continue
                z = band(sg, i1, p1, i2, p2, t)
                if z is None: continue
                done.add((sg, i1)); add(sg, t, i1, p1, iN, neck, i2, p2, z)
            continue
        if len(P) < 3: continue
        typ2, i2, p2, known = P[-1]
        sg = 1 if typ2 == "L" else -1
        (_, i1, p1, _), (_, iN, neck, _) = P[-3], P[-2]
        br = t - 1 if kind == "LS" else t
        if br <= i2 or not np.isfinite(a[i2]) or abs(p1 - p2) > TOL * a[i2]: continue
        m = BRK if kind == "LS" else 0.0
        u = np.arange(i2 + 1, br + 1)
        over = np.flatnonzero(sg * (c[u] - neck) > m * a[u])
        if not len(over): continue
        first = u[over[0]]
        if first != br:
            if first + (1 if kind == "LS" else 0) < known: lost.add((sg, i1, i2))
            continue
        if kind == "LS" and not sg * (c[t] - c[br]) > 0: continue
        low = min(p1, p2) if sg > 0 else max(p1, p2)
        stop = low - sg * STOPB * a[i2]
        ext = l[i2 + 1:t + 1].min() if sg > 0 else h[i2 + 1:t + 1].max()
        if sg * (ext - stop) <= 0: continue
        z = band(sg, i1, p1, i2, p2, t)
        if z is not None: add(sg, t, i1, p1, iN, neck, i2, p2, z)
    if diag is not None: diag["lost"] = len(lost)
    return sigs


KEY = lambda x: (x["side"], x["t"], x["i1"], x["i2"], round(x["stop"], 6), round(x["neck"], 6), round(x["lo"], 6), round(x["hi"], 6))


def load(size):
    """world + the four signal lists"""
    p = SCR / ("e3_big_world.pkl" if size == "big" else f"{size}_world.pkl")
    with open(p, "rb") as f: W = pickle.load(f)
    W.__class__ = W3
    set_wl(W.B["H4"], W.B["D"])
    q = SCR / f"e3_sig_{size}.pkl"
    S = pickle.load(open(q, "rb")) if q.exists() else None
    return W, S


def run(W, src, mode, lo, hi):
    """W2.run's loop for any signal list; mode: n, mm, q7"""
    b, t = W.B["M15"], W.t
    out, last = [], {}                                           # band line -> latest exit minute
    taken = set()
    for s in sorted(src, key=lambda s: (s["end"], s["dist"])):
        i = int(np.searchsorted(t, b["end"][s["i"]]))
        if not lo <= i < hi: continue
        entry = W.ao[i] if s["side"] > 0 else W.bo[i]
        if s["side"] * (entry - s["stop"]) <= 0: continue
        if (i, s["side"]) in taken: continue
        if any(last.get(q, -1) >= i for q in s["members"]): continue
        u = W.ltrade(dict(s, mode=mode), "tp", hi)
        out.append(u); taken.add((i, s["side"]))
        for q in s["members"]: last[q] = max(last.get(q, -1), u["j"])
    return out
