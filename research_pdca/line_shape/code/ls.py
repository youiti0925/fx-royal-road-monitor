"""EXPERIMENT (study gate not passed). LT bands + double bottom/top + neckline break. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
from lt import LTWorld, watch_lines, band_states, WL, M, K, MID_Y, PIP, NEAR, BRK, LEFT   # noqa: E402
import numpy as np, pandas as pd

TOL, STOPB = 0.5, 0.5
TFS = ("M15", "H1")
LSV = tuple(f"LS{'' if tf == 'M15' else '-H1'}-{b}-{x}" for tf in TFS for b in ("all", "noagainst") for x in ("hold", "tp"))


def shapes(h4, b, m15, S, diag=None):
    o, h, l, c, a = (b[q] for q in "ohlca")
    opened = np.searchsorted(h4["end"], b["start"], side="right")      # H4 bars closed when bar i opened
    sigs, last_sig = [], {}                                            # line -> F bar of its last signal
    lost = set()
    for t, P in enumerate(M["reversal"](b, K)):
        if len(P) < 3 or t < 2: continue
        typ2, i2, p2, known = P[-1]
        sg = 1 if typ2 == "L" else -1
        (_, i1, p1, _), (_, iN, neck, _) = P[-3], P[-2]
        br = t - 1
        if br <= i2 or not np.isfinite(a[i2]) or abs(p1 - p2) > TOL * a[i2]: continue
        key = (sg, i1, i2)
        u = np.arange(i2 + 1, t)                                       # .. br
        over = np.flatnonzero(sg * (c[u] - neck) > BRK * a[u])
        if not len(over): continue
        first = u[over[0]]
        if first != br:
            if first + 1 < known: lost.add(key)                        # broke before the second low was known
            continue
        if not sg * (c[t] - c[br]) > 0: continue
        low = min(p1, p2) if sg > 0 else max(p1, p2)
        stop = low - sg * STOPB * a[i2]
        ext = l[i2 + 1:t + 1].min() if sg > 0 else h[i2 + 1:t + 1].max()
        if sg * (ext - stop) <= 0: continue
        k1, kn = int(opened[i1]), int(opened[t])
        if k1 < 14: continue
        A = h4["a"][k1 - 1]
        cands = []
        for comp, lo, hi, role in S[k1]:
            if role != sg: continue
            zl, zh = lo - NEAR * A, hi + NEAR * A
            if not (zl <= p1 <= zh and zl <= p2 <= zh): continue
            outside = np.flatnonzero((c[:i1] > zh) | (c[:i1] < zl))
            if not len(outside) or sg * (c[outside[-1]] - (zh if sg > 0 else zl)) <= 0: continue   # FIX 1 correct side
            if (h[i1:t + 1].min() <= lo - LEFT * A) if sg > 0 else (l[i1:t + 1].max() >= hi + LEFT * A): continue
            if not any(r == sg and set(cm) & set(comp) for cm, _, _, r in S[kn]): continue
            if any(last_sig.get(q, -1) >= min(i1, i2) for q in comp): continue
            cands.append((max(lo - low, low - hi, 0.0), comp, lo, hi))
        if not cands: continue
        dist, comp, lo, hi = min(cands)
        for q in comp: last_sig[q] = t
        i15 = int(np.searchsorted(m15["end"], b["end"][t], side="right")) - 1
        sigs.append(dict(side=sg, i=i15, t=t, A=A, stop=stop, lo=lo, hi=hi, members=comp, dist=dist, i1=i1, p1=p1,
                         iN=iN, neck=neck, i2=i2, p2=p2, known=known, br=br, meas=neck + (neck - low), end=b["end"][t]))
    if diag is not None: diag["broke_before_known"] = len(lost)
    return sigs


class LSWorld(LTWorld):
    def __init__(self):
        super().__init__()
        self.diag = {tf: {} for tf in TFS}
        self.ls = {tf: shapes(self.B["H4"], self.B[tf], self.B["M15"], self.S4, self.diag[tf]) for tf in TFS}
        for x in self.B.values(): assert x["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
        assert self.t[-1] < np.datetime64("2024-02-01", "ns")

    def candidates(self, s, entry, S, k):
        """(measured move or None, next opposite band edge or None), only those ahead of the entry."""
        sg = s["side"]
        m = s["meas"] if sg * (s["meas"] - entry) > 0 else None
        near = [(lo if sg > 0 else hi) for _, lo, hi, r in S[k] if r == -sg]
        ok = [x for x in near if sg * (x - entry) > 0]
        return m, ((min(ok) if sg > 0 else max(ok)) if ok else None)

    def target(self, s, entry, i):
        if "meas" not in s: return super().target(s, entry, i)         # LT unchanged
        k = int(np.searchsorted(self.B["H4"]["end"], self.t[i], side="right"))
        v = [x for x in self.candidates(s, entry, self.S4, k) if x is not None]
        return (min(v) if s["side"] > 0 else max(v)) if v else None

    def lstrades(self, tf, base, exit_, lo=0, hi=None, skipped=None):
        hi = len(self.t) if hi is None else hi
        out = []
        for s in sorted(self.ls[tf], key=lambda s: (s["end"], s["dist"])):
            i = int(np.searchsorted(self.t, self.B["M15"]["end"][s["i"]]))
            if not lo <= i < hi or not self.keep(base, s): continue
            why = ("same_minute" if any(u["i"] == i and u["side"] == s["side"] for u in out) else
                   "band_open" if any(u["j"] >= i and set(u["sig"]["members"]) & set(s["members"]) for u in out) else None)
            if why:
                if skipped is not None: skipped[why] = skipped.get(why, 0) + 1
                continue
            out.append(self.ltrade(s, exit_, hi))
        return out

    def check_cutoff_ls(self, n=20, seed=123):
        full = dict(WL.B)
        names = ("H", "D", "O", "Hi", "Lo", "C", "A", "N", "NEXT", "PREV")
        keep = {k: getattr(WL, k) for k in names}
        h, t = self.B["H4"], self.t
        pool = [(tf, q) for tf in TFS for q in range(len(self.ls[tf]))]
        pick = np.random.default_rng(seed).choice(len(pool), size=min(n, len(pool)), replace=False)
        key = lambda x: (x["side"], x["t"], x["i1"], x["i2"], round(x["stop"], 6), round(x["neck"], 6), round(x["lo"], 6), round(x["hi"], 6))
        try:
            for z in sorted(pick):
                tf, q = pool[z]; s = self.ls[tf][q]; T = s["end"]
                i = int(np.searchsorted(t, self.B["M15"]["end"][s["i"]]))
                ch = {k: v[h["end"] <= T] for k, v in h.items()}
                cd = {k: v[full["D"]["end"] <= T] for k, v in full["D"].items()}
                cb = {k: v[self.B[tf]["end"] <= T] for k, v in self.B[tf].items()}
                cm = {k: v[self.B["M15"]["end"] <= T] for k, v in self.B["M15"].items()}
                dum = {k: np.r_[v, v[-1:]] for k, v in ch.items()}      # one empty forming bar (as lt.check_cutoff)
                for k in "ohl": dum[k][-1] = dum["c"][-1]
                dum["start"][-1] = T; dum["end"][-1] = T + np.timedelta64(4, "h")
                WL.H, WL.D, WL.O, WL.Hi, WL.Lo, WL.C, WL.A = dum, cd, dum["o"], dum["h"], dum["l"], dum["c"], dum["a"]
                WL.N = len(WL.C); WL.NEXT = np.r_[WL.C[1:], np.nan]; WL.PREV = np.r_[WL.C[0], WL.C[:-1]]
                S = band_states(watch_lines(), ch["c"], ch["a"])
                got = [key(x) for x in shapes(ch, cb, cm, S)]
                want = [key(x) for x in self.ls[tf] if x["t"] <= s["t"]]
                assert got == want, ("cut-off differs", tf, q, len(got), len(want))
                entry = self.ao[i] if s["side"] > 0 else self.bo[i]
                v = [x for x in self.candidates(s, entry, S, len(ch["c"])) if x is not None]
                tg = (min(v) if s["side"] > 0 else max(v)) if v else None
                assert tg == self.target(s, entry, i), ("target differs", tf, q, tg, self.target(s, entry, i))
        finally:
            for k, v in keep.items(): setattr(WL, k, v)
        return len(pick)
