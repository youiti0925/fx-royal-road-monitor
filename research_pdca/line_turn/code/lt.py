"""EXPERIMENT (study gate not passed). Horizontal bands (watch_lines L1+L2) + M15 swing break. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
for p in ("zone_turn/code", "watch_lines/code"):
    sys.path.insert(0, str(ROOT / "research_pdca" / p))
from zt import ZTWorld, M, K, MID_Y, PIP, state      # noqa: E402
import lines as WL                                   # noqa: E402  (loads bars only, writes nothing)
import numpy as np, pandas as pd

SAME, BRK, NEAR, BUF, LEFT, MINT = 0.5, 0.3, 0.25, 0.1, 1.0, 1.0      # x H4 ATR14
BASE = ("all", "with", "noagainst")
LTV = tuple(f"LT-{b}-{x}" for b in BASE for x in ("hold", "tp"))
ORDER = ("born", "kind", "price")


def watch_lines():
    """L1 + L2 as watch_lines makes them, on whatever bars WL currently holds."""
    z = [dict(x, kind="L1") for x in WL.twice(2.0)] + [dict(x, kind="L2") for x in WL.daily()]
    return sorted(z, key=lambda x: tuple(x[k] for k in ORDER))          # index = age order


def band_states(L, c, a):
    """S[k] = bands as known when k H4 bars are closed: list of (members, lo, hi, role)."""
    n = len(c); P = [x["price"] for x in L]
    near = [set() for _ in L]
    for i in range(len(L)):
        for j in range(i):
            later = max(L[i]["born"], L[j]["born"])
            if abs(P[i] - P[j]) <= SAME * a[later - 1]: near[i].add(j); near[j].add(i)
    role = {}; S = []
    for k in range(n + 1):
        alive = [i for i, x in enumerate(L) if x["born"] <= k and (x["end"] is None or k <= x["end"])]
        left, out = set(alive), []
        for i in alive:
            if i not in left: continue
            comp, todo = [], [i]; left.discard(i)
            while todo:
                q = todo.pop(); comp.append(q)
                for r in near[q] & left: left.discard(r); todo.append(r)
            comp.sort()
            lo, hi = min(P[q] for q in comp), max(P[q] for q in comp)
            sg = next((role[q] for q in comp if q in role), None)
            if sg is None:
                last = c[k - 1]
                sg = 1 if last > hi else -1 if last < lo else WL.alive(L[comp[0]], k)
            elif k >= 2:
                edge = lo if sg > 0 else hi
                if sg * (c[k - 2] - edge) < -BRK * a[k - 2] and sg * (c[k - 1] - edge) < 0: sg = -sg
            for q in comp: role[q] = sg
            out.append((tuple(comp), lo, hi, sg))
        S.append(sorted(out, key=lambda b: b[1]))
    return S


def signals(h, m, S):
    st = {}                                     # line -> dict(used, arr, ext, A, side)
    sigs = []
    closed = np.searchsorted(h["end"], m["start"], side="right")
    for i, P in enumerate(M["reversal"](m, K)):
        k = int(closed[i])
        if k < 14: continue
        A = h["a"][k - 1]
        lo_, hi_, c = m["l"][i], m["h"][i], m["c"][i]
        lastH = lastL = None
        for comp, lo, hi, sg in S[k]:
            own = [st[q] for q in comp if q in st]
            used = any(x["used"] for x in own)
            arrs = [x for x in own if x["arr"] is not None and x["side"] == sg]
            gone = lo_ >= hi + LEFT * A or hi_ <= lo - LEFT * A
            new = dict(used=used, arr=None, ext=None, A=None, side=sg, inside=False)
            if used:
                if gone: new["used"] = False
            elif not arrs:
                if lo_ <= hi + NEAR * A and hi_ >= lo - NEAR * A:
                    new.update(arr=i, ext=lo_ if sg > 0 else hi_, A=A)
            else:
                first = min(arrs, key=lambda x: x["arr"])
                ext = min([x["ext"] for x in arrs] + [lo_]) if sg > 0 else max([x["ext"] for x in arrs] + [hi_])
                new.update(arr=first["arr"], ext=ext, A=first["A"])
                mk = "H" if sg > 0 else "L"
                sw = next((x for x in reversed(P) if x[0] == mk), None)
                if sw is not None and sg * (c - sw[2]) > 0:
                    sigs.append(dict(side=sg, i=i, k=k, arr=first["arr"], ext=ext, A=first["A"], stop=ext - sg * BUF * first["A"],
                                     swing_bar=sw[1], swing=sw[2], lo=lo, hi=hi, members=comp))
                    new.update(used=True, arr=None)
                elif gone:
                    new.update(arr=None)
            for q in comp: st[q] = new
    return sigs


class LTWorld(ZTWorld):
    def __init__(self):
        super().__init__()
        h, m = self.B["H4"], self.B["M15"]
        for x in ("o", "h", "l", "c", "a", "start", "end"):
            assert np.array_equal(h[x], WL.H[x], equal_nan=x == "a"), x      # same H4 bars as watch_lines
        self.L = watch_lines()
        self.S4 = band_states(self.L, h["c"], h["a"])
        self.lt = signals(h, m, self.S4)
        self.st4 = state(h)

    def keep(self, base, s):
        if base == "all": return True
        k = int(np.searchsorted(self.B["H4"]["end"], self.B["M15"]["end"][s["i"]], side="right"))   # closed at the signal
        st = int(self.st4[k - 1])
        return st == s["side"] if base == "with" else st != -s["side"]

    def target(self, s, entry, i):
        k = int(np.searchsorted(self.B["H4"]["end"], self.t[i], side="right")); sg = s["side"]
        near = [(lo if sg > 0 else hi) for _, lo, hi, _ in self.S4[k]]
        ok = [x for x in near if sg * (x - entry) >= MINT * s["A"]]
        return (min(ok) if sg > 0 else max(ok)) if ok else None

    def ltrade(self, s, exit_, hi):
        h, b, t = self.B["H4"], self.B["M15"], self.t; sg = s["side"]
        i = int(np.searchsorted(t, b["end"][s["i"]]))
        if i >= hi: return None
        entry = self.ao[i] if sg > 0 else self.bo[i]
        stop, target = s["stop"], self.target(s, entry, i)
        side = 1 if sg > 0 else 0                                    # P4 = (last high, last low)
        j0 = int(np.searchsorted(h["end"], t[i], side="right"))
        cand = self.P4[j0 - 1][side]
        lv = cand if cand is not None and sg * (entry - cand) > 0 else None
        k14, line = None, [(t[i], lv)]
        for j in range(j0, len(h["c"])):
            new = self.P4[j][side]
            if new is not None:
                if lv is None:
                    if sg * (h["c"][j] - new) > 0: lv = new; line.append((h["end"][j], lv))
                elif sg * (new - lv) > 0: lv = new; line.append((h["end"][j], lv))
            if lv is not None and sg * (h["c"][j] - lv) < 0:
                k14 = int(np.searchsorted(t, h["end"][j])); break
        stop_at = k14 if k14 is not None and k14 < hi else hi
        hitS = (self.bl[i:stop_at] <= stop) if sg > 0 else (self.ah[i:stop_at] >= stop)
        hitT = np.zeros_like(hitS)
        if exit_ == "tp" and target is not None:
            hitT = (self.bh[i:stop_at] >= target) if sg > 0 else (self.al[i:stop_at] <= target)
        any_ = hitS | hitT
        if any_.any():
            q = int(np.argmax(any_)); j = i + q
            op = self.bo[j] if sg > 0 else self.ao[j]
            if hitS[q]: ex, how = (min(stop, op) if sg > 0 else max(stop, op)), "stop"
            else: ex, how = (max(target, op) if sg > 0 else min(target, op)), "tp"
        elif stop_at < hi:
            j, how = stop_at, "k14"; ex = self.bo[j] if sg > 0 else self.ao[j]
        else:
            j, how = hi - 1, "end"; ex = self.bc[j] if sg > 0 else self.ac[j]
        return dict(side=sg, i=i, j=j, entry=entry, exit=ex, pips=sg * (ex - entry) / PIP - 0.5, how=how, stop=stop,
                    target=np.nan if target is None else target, stopd=sg * (entry - stop) / PIP, line=line, sig=s)

    def ltrades(self, base, exit_, lo=0, hi=None):
        hi = len(self.t) if hi is None else hi
        out = []
        for s in self.lt:
            i = int(np.searchsorted(self.t, self.B["M15"]["end"][s["i"]]))
            if lo <= i < hi and self.keep(base, s): out.append(self.ltrade(s, exit_, hi))
        return out

    def check_cutoff(self, n=20, seed=122):
        """rebuild lines, bands and signals with everything after the entry time removed."""
        full = dict(WL.B)
        names = ("H", "D", "O", "Hi", "Lo", "C", "A", "N", "NEXT", "PREV")
        keep = {k: getattr(WL, k) for k in names}
        h, m, t = self.B["H4"], self.B["M15"], self.t
        pick = np.random.default_rng(seed).choice(len(self.lt), size=min(n, len(self.lt)), replace=False)
        try:
            for q in sorted(pick):
                s = self.lt[q]; i = int(np.searchsorted(t, m["end"][s["i"]])); T = m["end"][s["i"]]
                ch = {k: v[h["end"] <= T] for k, v in h.items()}
                cd = {k: v[full["D"]["end"] <= T] for k, v in full["D"].items()}
                cm = {k: v[m["end"] <= T] for k, v in m.items()}
                # one empty forming bar starting at T, so that lines known at the last close exist (its flat values are never used)
                dum = {k: np.r_[v, v[-1:]] for k, v in ch.items()}
                for k in "ohl": dum[k][-1] = dum["c"][-1]
                dum["start"][-1] = T; dum["end"][-1] = T + np.timedelta64(4, "h")
                WL.H, WL.D, WL.O, WL.Hi, WL.Lo, WL.C, WL.A = dum, cd, dum["o"], dum["h"], dum["l"], dum["c"], dum["a"]
                WL.N = len(WL.C); WL.NEXT = np.r_[WL.C[1:], np.nan]; WL.PREV = np.r_[WL.C[0], WL.C[:-1]]
                L = watch_lines()
                S = band_states(L, ch["c"], ch["a"])
                got = signals(ch, cm, S)
                key = lambda s, L: (s["side"], s["i"], s["arr"], round(s["stop"], 6), round(s["lo"], 6), round(s["hi"], 6))
                want = [key(x, self.L) for x in self.lt if x["i"] <= s["i"]]
                assert [key(x, L) for x in got] == want, ("cut-off differs", q, len(got), len(want))
                entry = self.ao[i] if s["side"] > 0 else self.bo[i]
                k = len(ch["c"])
                near = [(lo if s["side"] > 0 else hi) for _, lo, hi, _ in S[k]]
                ok = [x for x in near if s["side"] * (x - entry) >= MINT * s["A"]]
                tg = (min(ok) if s["side"] > 0 else max(ok)) if ok else None
                assert tg == self.target(s, entry, i), ("target differs", q)
        finally:
            for k, v in keep.items(): setattr(WL, k, v)
        return len(pick)
