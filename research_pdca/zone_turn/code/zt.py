"""EXPERIMENT (study gate not passed). H4 zone (place) + M15 swing break (turn). Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/pullback_entry/code"))
from pb import PBWorld, state, M, K, TOL, MID_Y, PIP   # noqa: E402
import own                                             # noqa: E402
import numpy as np, pandas as pd

NEAR, BUF = 0.25, 0.1
ZV = ("ZT-hold", "ZT-tp")


def signals(h, m):
    """h: H4 bars, m: M15 bars. Returns zones, entry signals, and counts of new H4 highs/lows that gave no zone."""
    a = h["a"]; n4 = len(h["c"])
    g4 = M["reversal"](h, K); g15 = M["reversal"](m, K)
    zones, sigs, skipped = [], [], []
    live = {1: None, -1: None}
    j = 0
    for i, P in enumerate(g15):
        while j < n4 and h["end"][j] <= m["end"][i]:
            Q = next(g4)
            t = h["end"][j]
            for sg, mk, ok in ((1, "H", "L"), (-1, "L", "H")):     # long: mine = highs, other = lows
                z = live[sg]
                new = bool(Q) and Q[-1][0] == mk and Q[-1][3] == j
                if z is not None:
                    why = "broken" if sg * (h["c"][j] - z["far"]) < 0 else "replaced" if new else None
                    if why:
                        z["t1"], z["why"] = t, why; live[sg] = None
                if not new: continue
                mine = [x for x in Q if x[0] == mk][-2:]; other = [x for x in Q if x[0] == ok][-2:]
                if len(mine) < 2 or len(other) < 2: continue
                rising = all(sg * (y[2] - x[2]) > TOL * a[y[1]] for x, y in (mine, other))
                edge, far = mine[-2][2], other[-1][2]
                why = ("flow" if not rising else "noband" if not sg * (edge - far) > 0 else
                       "already" if sg * (h["c"][j] - far) < 0 else None)
                if why:
                    skipped.append(dict(side=sg, t=t, why=why)); continue
                live[sg] = dict(side=sg, t0=t, t1=None, why="end", edge=edge, far=far, target=mine[-1][2], A=a[j],
                                arr=None, entered=False, ext=None)
                zones.append(live[sg])
            j += 1
        for sg in (1, -1):
            z = live[sg]
            if z is None or z["entered"] or m["start"][i] < z["t0"]: continue
            adverse = m["l"][i] if sg > 0 else m["h"][i]
            if z["arr"] is None:
                if sg * (adverse - (z["edge"] + sg * NEAR * z["A"])) <= 0:
                    z["arr"], z["ext"] = i, adverse
                continue
            if sg * (adverse - z["ext"]) < 0: z["ext"] = adverse
            mk = "H" if sg > 0 else "L"
            last = next((x for x in reversed(P) if x[0] == mk), None)
            if last is None or not sg * (m["c"][i] - last[2]) > 0: continue
            z["entered"] = True
            sigs.append(dict(side=sg, i=i, z=z, swing_bar=last[1], swing=last[2], ext=z["ext"],
                             stop=z["ext"] - sg * BUF * z["A"]))
    return zones, sigs, skipped


class ZTWorld(PBWorld):
    def __init__(self):
        super().__init__()
        m = own.load(); m = m[m.t >= pd.Timestamp("2022-02-11")].reset_index(drop=True)
        assert (m.t.values.astype("datetime64[ns]") == self.t).all()
        v = lambda c: m[c].values.astype(float)
        self.bl, self.bh = v("BidLow"), v("BidHigh")
        self.al = np.maximum(v("AskLow"), self.bl + 0.4 * PIP)
        self.ah = np.maximum(v("AskHigh"), self.bh + 0.4 * PIP)
        h, b = self.B["H4"], self.B["M15"]
        self.zones, self.sigs, self.skipped = signals(h, b)
        # K14 line history per H4 close
        self.P4 = []
        for P in M["reversal"](h, K):
            L = next((x[2] for x in reversed(P) if x[0] == "L"), None)
            H = next((x[2] for x in reversed(P) if x[0] == "H"), None)
            self.P4.append((H, L))
        self.full4 = [list(x) for x in P]

    def trade(self, s, v, hi):
        """one signal -> trade dict, or None if the entry minute is not before hi."""
        h, b = self.B["H4"], self.B["M15"]; z = s["z"]; sg = s["side"]; t = self.t
        i = int(np.searchsorted(t, b["end"][s["i"]]))
        if i >= hi: return None
        entry = self.ao[i] if sg > 0 else self.bo[i]
        stop, target = s["stop"], z["target"]
        # K14 exit minute
        lv, k14, line = z["far"], None, [(t[i], z["far"])]
        for j in range(int(np.searchsorted(h["end"], t[i], side="right")), len(h["c"])):
            new = self.P4[j][1] if sg > 0 else self.P4[j][0]
            if new is not None and sg * (new - lv) > 0: lv = new; line.append((h["end"][j], lv))
            if sg * (h["c"][j] - lv) < 0:
                k14 = int(np.searchsorted(t, h["end"][j])); break
        stop_at = k14 if k14 is not None and k14 < hi else hi          # minutes [i, stop_at) are touch-checked
        hitS = (self.bl[i:stop_at] <= stop) if sg > 0 else (self.ah[i:stop_at] >= stop)
        hitT = np.zeros_like(hitS)
        if v == "ZT-tp":
            hitT = (self.bh[i:stop_at] >= target) if sg > 0 else (self.al[i:stop_at] <= target)
        any_ = hitS | hitT
        if any_.any():
            k = int(np.argmax(any_)); j = i + k
            op = self.bo[j] if sg > 0 else self.ao[j]
            if hitS[k]: ex, how = (min(stop, op) if sg > 0 else max(stop, op)), "stop"
            else: ex, how = (max(target, op) if sg > 0 else min(target, op)), "tp"
        elif stop_at < hi:
            j, how = stop_at, "k14"; ex = self.bo[j] if sg > 0 else self.ao[j]
        else:
            j, how = hi - 1, "end"; ex = self.bc[j] if sg > 0 else self.ac[j]
        low_mark = [x for x in self.full4 if x[0] == ("L" if sg > 0 else "H")
                    and x[1] <= np.searchsorted(h["start"], t[i], side="right") - 1]
        return dict(side=sg, i=i, j=j, entry=entry, exit=ex, pips=sg * (ex - entry) / PIP - 0.5, how=how,
                    stop=stop, target=target, A=z["A"], stop_pips=sg * (entry - stop) / PIP,
                    dist=sg * (entry - s["ext"]) / z["A"],
                    dist_common=sg * (entry - low_mark[-1][2]) / z["A"] if low_mark else np.nan,
                    past_target=bool(sg * (entry - target) >= 0), line=line, sig=s)

    def trades(self, v, lo=0, hi=None):
        hi = len(self.t) if hi is None else hi
        out = []
        for s in self.sigs:
            i = int(np.searchsorted(self.t, self.B["M15"]["end"][s["i"]]))
            if lo <= i < hi: out.append(self.trade(s, v, hi))
        return out

    def check_no_lookahead_zt(self):
        h, m = self.B["H4"], self.B["M15"]
        full = [(s["side"], s["i"], round(s["stop"], 6), s["z"]["t0"]) for s in self.sigs]
        for frac in (.25, .5, .75):
            n = int(len(m["c"]) * frac)
            cm = {k: x[:n] for k, x in m.items()}
            ch = {k: x[h["end"] <= cm["end"][-1]] for k, x in h.items()}
            part = [(s["side"], s["i"], round(s["stop"], 6), s["z"]["t0"]) for s in signals(ch, cm)[1]]
            assert part == [x for x in full if x[1] < n], frac
