"""EXPERIMENT 実験 (study gate not passed). Signs of a fading move on dow_ride's rides. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/dow_ride/code"))
from dow import DowWorld, M, PIP, np, pd   # noqa: E402
import own   # noqa: E402

SIGNS = ("F1", "F2", "F3", "F4", "F5", "F6", "F7")
EXPECT = {("H1", 1): -1321, ("H1", 2): -254, ("H4", 1): 767, ("H4", 2): 317}
EXTRA = 0.5


def snapshots(b, k):
    return [[tuple(x) for x in P] for P in M["reversal"](b, k)]


class Fade:
    def __init__(self):
        W = self.W = DowWorld()
        m = own.load(); m = m[m.t >= pd.Timestamp("2022-02-11")].reset_index(drop=True)
        assert (m.t.values.astype("datetime64[ns]") == W.t).all() and m.t.max() < pd.Timestamp("2024-02-01")
        self.bh, self.bl = m.BidHigh.values.astype(float), m.BidLow.values.astype(float)
        self.al = np.maximum(m.AskLow.values.astype(float), self.bl + 0.4 * PIP)
        self.C, self.A = {}, {}
        for tf in ("H1", "H4"):
            b = W.B[tf]
            self.C[tf], self.A[tf] = snapshots(b, 1.5), snapshots(b, 3.0)
        self.rides = {(tf, y): self.build(tf, y) for tf in ("H1", "H4") for y in (1, 2)}
        for key, rs in self.rides.items():
            assert round(sum(r["pips"] for r in rs)) == EXPECT[key], (key, sum(r["pips"] for r in rs))

    def state(self, tf, side):
        """per-bar events that do not depend on the ride (F1, F4, F5, F6, F7), mirrored for short."""
        b = self.W.B[tf]; n = len(b["c"])
        c = b["c"] * side; h = (b["h"] if side > 0 else -b["l"]); a = b["a"]
        s20 = self.W.S[tf]["s20"] * side
        ser = pd.Series(b["c"])
        macd = (ser.ewm(span=12, adjust=False).mean() - ser.ewm(span=26, adjust=False).mean()).values * side
        sig = pd.Series(macd).ewm(span=9, adjust=False).mean().values
        typC, typA = ("H", "L") if side > 0 else ("L", "H")
        f1, f4, f6 = np.zeros(n, bool), np.zeros(n, bool), np.zeros(n, bool)
        prev = None
        for i in range(n):
            H = [x for x in self.C[tf][i] if x[0] == typC][-2:]
            if len(H) == 2:
                key = H[-1][1]
                if key != prev:
                    d = side * (H[-1][2] - H[-2][2])
                    f1[i] = d < 0
                    f6[i] = d > 0 and macd[H[-1][1]] < macd[H[-2][1]]
                prev = key
            if i and np.isfinite(a[i]):
                above = [side * x[2] for x in self.A[tf][i - 1] if x[0] == typA and side * x[2] > c[i]]
                R = np.floor(c[i] / 0.5) * 0.5 + 0.5
                lv = min([R] + above)          # the lowest level above the close is the only one the high can reach first
                f4[i] = h[i] >= lv - 0.2 * a[i] - 1e-9
        onset = lambda x: x & ~np.r_[False, x[:-1]]
        below = c < s20
        f5 = np.r_[False, below[1:] & ~below[:-1] & np.isfinite(s20[:-1])]
        under = macd < sig
        f7 = np.r_[False, under[1:] & ~under[:-1]]
        f7[:35] = False
        return dict(F1=f1, F4=onset(f4), F5=f5, F6=f6, F7=f7)

    def build(self, tf, y):
        W = self.W; b = W.B[tf]; n = len(b["c"])
        d = W.dow(tf, y); J, I, hi = W.fills(tf, y)
        st = {s: self.state(tf, s) for s in (1, -1)}
        endm = np.searchsorted(W.t, b["end"])           # first minute after each bar
        out = []
        for r in d.itertuples():
            side = int(r.side)
            first = int(J[r.k0]) + 1
            last = int(J[-1]) if r.at_end else int(J[r.k1])
            o, c = b["o"] * side, b["c"] * side
            h = b["h"] if side > 0 else -b["l"]
            l = b["l"] if side > 0 else -b["h"]
            a = b["a"]
            span = slice(r.i, r.j + 1 if r.at_end else r.j)
            px = self.bh[span] if side > 0 else self.al[span]
            prof = side * (px - r.entry) / PIP - EXTRA
            best = max(float(prof.max()) if len(prof) else r.pips, r.pips)
            bestm = r.i + int(prof.argmax()) if len(prof) and prof.max() >= r.pips else r.j
            cond2, cond3 = [], []
            bars = list(range(first, last + 1))
            for i in bars:
                age = i - first + 1
                two = False
                if age >= 7 and h[i - 5:i + 1].max() <= h[first:i - 5].max():
                    body = np.abs(c[i - 5:i + 1] - o[i - 5:i + 1])
                    two = body[3:].mean() < 0.5 * body[:3].mean()
                body = abs(c[i] - o[i]); wick = h[i] - max(o[i], c[i])
                three = c[i] < o[i] and body >= 1.5 * a[i]
                if age >= 2 and h[i] > h[first:i].max():
                    three = three or (wick > 0 and wick >= 2 * body and c[i] < (h[i] + l[i]) / 2)
                cond2.append(bool(two)); cond3.append(bool(three))
            fire = {s: [bool(st[side][s][i]) for i in bars] for s in ("F1", "F4", "F5", "F6", "F7")}
            for name, cond in (("F2", cond2), ("F3", cond3)):
                fire[name] = [v and not (k and cond[k - 1]) for k, v in enumerate(cond)]
            rows = []
            for k, i in enumerate(bars):
                fm = int(endm[i])                       # fill minute after this close
                if fm >= (hi if r.at_end else r.j + 1) or fm <= r.i: continue
                q = (self.W.bc if side > 0 else self.W.ac)[fm - 1]
                open_ = side * (q - r.entry) / PIP - EXTRA
                rows.append(dict(bar=i, fm=fm, open=open_, fire={s: fire[s][k] for s in SIGNS}))
            out.append(dict(side=side, i=r.i, j=r.j, at_end=r.at_end, entry=r.entry, pips=r.pips, best=best, bestm=bestm,
                            first=first, last=last, bars=bars, fire=fire, rows=rows))
        return out
