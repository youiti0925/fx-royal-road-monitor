"""EXPERIMENT (study gate not passed). LS with the Q7 target and a neckline-retest entry. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/line_shape/code"))
from ls import *          # noqa: E402,F403
import ls as L0           # noqa: E402
ROOT, HERE = L0.ROOT, Path(__file__).resolve().parents[1]
import numpy as np, pandas as pd

WAIT = 12                                                  # ASSUMPTIONS T03


def retest(b, s):
    """b: bars of the shape timeframe; s: LS signal. -> (status, info)"""
    o, h, l, c, a = (b[q] for q in "ohlca")
    sg, t, neck, stop = s["side"], s["t"], s["neck"], s["stop"]
    first, n, inside = None, 0, False
    for u in range(t + 1, min(t + 1 + WAIT, len(c))):
        if (l[u] <= stop) if sg > 0 else (h[u] >= stop): return "stop_first", {}
        touch = (l[u] <= neck) if sg > 0 else (h[u] >= neck)
        if touch and not inside: n += 1
        inside = touch
        if touch and first is None: first = u
        if first is not None and sg * (c[u] - neck) > 0 and sg * (c[u] - o[u]) > 0:
            ext = h[t - 1:first].max() if sg > 0 else l[t - 1:first].min()
            back = l[first:u + 1].min() if sg > 0 else h[first:u + 1].max()
            A = a[t - 1]
            return "ok", dict(u=u, first=first, returns=n, depth=sg * (ext - back) / A, dip=sg * (neck - back) / A)
    return ("no_bounce" if first is not None else "no_return"), {}


class W2(L0.LSWorld):
    def __init__(self):
        super().__init__()
        m = self.B["M15"]
        self.rt, self.why = {}, {}
        for tf in L0.TFS:
            b = self.B[tf]; out, why = [], {}
            for k, s in enumerate(self.ls[tf]):
                st, info = retest(b, s)
                why[k] = st
                if st == "ok":
                    u = info["u"]
                    i15 = int(np.searchsorted(m["end"], b["end"][u], side="right")) - 1
                    out.append(dict(s, i=i15, end=b["end"][u], k=k, **info))
            self.rt[tf], self.why[tf] = out, why

    def target(self, s, entry, i):
        mode = s.get("mode")
        if mode is None: return super().target(s, entry, i)          # LS / LT unchanged
        k = int(np.searchsorted(self.B["H4"]["end"], self.t[i], side="right"))
        mm, line = self.candidates(s, entry, self.S4, k)
        if mode == "mm": return mm
        return line if line is not None else mm                      # Q7

    def both_targets(self, s, entry, i):
        return self.candidates(s, entry, self.S4, int(np.searchsorted(self.B["H4"]["end"], self.t[i], side="right")))

    def run(self, kind, tf, base, lo, hi):
        """kind: Q7, retest-mm, retest-Q7"""
        mode = "mm" if kind == "retest-mm" else "q7"
        src = self.rt[tf] if kind.startswith("retest") else [dict(s, k=k) for k, s in enumerate(self.ls[tf])]
        out = []
        for s in sorted(src, key=lambda s: (s["end"], s["dist"])):
            i = int(np.searchsorted(self.t, self.B["M15"]["end"][s["i"]]))
            if not lo <= i < hi or not self.keep(base, s): continue
            entry = self.ao[i] if s["side"] > 0 else self.bo[i]
            if s["side"] * (entry - s["stop"]) <= 0: continue
            if any(u["i"] == i and u["side"] == s["side"] for u in out): continue
            if any(u["j"] >= i and set(u["sig"]["members"]) & set(s["members"]) for u in out): continue
            out.append(self.ltrade(dict(s, mode=mode), "tp", hi))
        return out

    def check_cut_retest(self):
        n = 0
        for tf in L0.TFS:
            b = self.B[tf]
            for s in self.rt[tf]:
                cut = {k: v[:s["u"] + 1] for k, v in b.items()}
                st, info = retest(cut, self.ls[tf][s["k"]])
                assert st == "ok" and info["u"] == s["u"] and np.isclose(info["depth"], s["depth"]), (tf, s["k"])
                n += 1
        return n
