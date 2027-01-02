"""EXPERIMENT (study gate not passed). SMA-only riding. Shared engine."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/range_fix/code"))
import numpy as np, pandas as pd
from box import recognise, MAIN, load_bars   # box.py puts scene4/code on sys.path
import own

PIP, EXTRA = own.PIP, 0.5
T0, MID_Y, T1 = (np.datetime64(x, "ns") for x in ("2022-02-11", "2023-02-01", "2024-02-01"))
YEARS = {1: (T0, MID_Y), 2: (MID_Y, T1)}
FRAMES, RULES = ("M15", "H1", "H4"), ("A", "B", "C")


class World:
    def __init__(self):
        m = own.load(); m = m[m.t >= pd.Timestamp("2022-02-11")].reset_index(drop=True)
        assert m.t.max() < pd.Timestamp("2024-02-01")
        self.t = m.t.values.astype("datetime64[ns]")
        v = lambda s, k: m[s + k].values.astype(float)
        self.bo, self.bc = v("Bid", "Open"), v("Bid", "Close")
        self.ao = np.maximum(v("Ask", "Open"), self.bo + 0.4 * PIP)
        self.ac = np.maximum(v("Ask", "Close"), self.bc + 0.4 * PIP)
        self.B = load_bars(("D", "H4", "H1", "M15"))
        h4 = self.B["H4"]; self.boxes = recognise(h4, MAIN)
        self.boxed = np.zeros(len(self.t), bool)          # minute lies in known-box time
        for x in self.boxes:
            a = np.searchsorted(self.t, h4["end"][x["start"]])
            z = len(self.t) if x["end"] is None else np.searchsorted(self.t, h4["end"][x["end"]])
            self.boxed[a:z] = True
        self.S = {}
        for tf in FRAMES:
            b = self.B[tf]; c = pd.Series(b["c"])
            s20, s75 = c.rolling(20).mean().values, c.rolling(75).mean().values
            self.S[tf] = dict(c=b["c"], s20=s20, s75=s75, end=b["end"], start=b["start"])

    def side(self, tf, rule):
        """wanted side after each bar close: +1, -1, 0."""
        x = self.S[tf]; c, s20, s75 = x["c"], x["s20"], x["s75"]
        d = c - s20 if rule in "AC" else s20 - s75
        st = pd.Series(np.sign(np.round(np.nan_to_num(d), 8)))   # exact ties: rolling-mean float noise is not a side
        st = st.replace(0, np.nan).ffill().fillna(0).values.astype(int)
        if rule == "C":
            slope = np.sign(np.round(np.nan_to_num(np.r_[np.nan, np.diff(s75)]), 8)).astype(int)
            st = np.where(st == slope, st, 0)
        return st

    def fills(self, tf, y):
        """(bar indexes, fill minutes) usable in year y; and the year's last minute index + 1."""
        a, z = YEARS[y]; x = self.S[tf]
        lo, hi = np.searchsorted(self.t, a), np.searchsorted(self.t, z)
        first = np.flatnonzero(np.isfinite(x["s75"]))[1]           # slope exists
        J = np.arange(first, len(x["c"]))
        i = np.searchsorted(self.t, x["end"][J])
        ok = (i >= lo) & (i < hi)
        J, i = J[ok], i[ok]
        # the state already standing at the start of year 2 is taken at its first minute
        k = int(np.searchsorted(np.searchsorted(self.t, x["end"]), lo, side="right")) - 1
        if k >= first: J, i = np.r_[k, J], np.r_[lo, i]
        keep = np.r_[i[1:] != i[:-1], True]                        # several bars -> same minute: last wins
        return J[keep], i[keep], hi

    def rides(self, tf, rule, y, box):
        J, I, hi = self.fills(tf, y)
        want = self.side(tf, rule)[J]
        if box:
            # decided at the bar close: box status as of that close
            h4 = self.B["H4"]; when = self.S[tf]["end"][J]; inb = np.zeros(len(J), bool)
            for q in self.boxes:
                z = np.datetime64("2100-01-01") if q["end"] is None else h4["end"][q["end"]]
                inb |= (when >= h4["end"][q["start"]]) & (when < z)
            want = np.where(inb, 0, want)
        ch = np.flatnonzero(np.r_[True, want[1:] != want[:-1]])
        out = []
        for n, k in enumerate(ch):
            s = int(want[k])
            if s == 0: continue
            nxt = ch[n + 1] if n + 1 < len(ch) else None
            out.append((s, int(I[k]), None if nxt is None else int(I[nxt])))
        return self.table(out, hi)

    def table(self, rides, hi):
        """rides: (side, entry minute, exit minute or None = closed at the window end)."""
        s = np.array([r[0] for r in rides]); i = np.array([r[1] for r in rides])
        end = np.array([r[2] is None for r in rides]); j = np.array([hi - 1 if r[2] is None else r[2] for r in rides])
        xb = np.where(end, self.bc[j], self.bo[j]); xa = np.where(end, self.ac[j], self.ao[j])
        inn = np.where(s > 0, self.ao[i], self.bo[i]); out = np.where(s > 0, xb, xa)
        mi = (self.ao[i] + self.bo[i]) / 2; mo = (xa + xb) / 2
        net = s * (out - inn) / PIP - EXTRA; gross = s * (mo - mi) / PIP
        return pd.DataFrame(dict(side=s, i=i, j=j, at_end=end, entry=inn, exit=out, pips=net, gross=gross, cost=gross - net))

    def minute_pnl(self, d, lo, hi):
        """result change per minute (open + closed), costs at entry / exit minute."""
        mid = (self.ac + self.bc) / 2
        p = np.zeros(hi - lo)
        for r in d.itertuples():
            i, j = r.i, r.j
            mi = (self.ao[i] + self.bo[i]) / 2
            mo = mi + r.side * r.gross * PIP
            path = np.r_[mi, mid[i:j] if not r.at_end else mid[i:j + 1], mo]
            inc = r.side * np.diff(path) / PIP
            ein = r.side * (r.entry - mi) / PIP                 # cost at entry (positive)
            eout = r.cost - ein
            idx = np.arange(i, j + 1) - lo
            if r.at_end:                                        # last step (close -> mo) is zero
                inc = inc[:-1]
            p[idx] += inc
            p[i - lo] -= ein; p[j - lo] -= eout
        assert abs(p.sum() - d.pips.sum()) < 1e-6
        return p

    def random_totals(self, tf, y, n, rng, draws=1000):
        J, I, hi = self.fills(tf, y)
        mid_o = (self.ao + self.bo) / 2; half = (self.ao - self.bo) / 2
        last_mid = (self.ac[hi - 1] + self.bc[hi - 1]) / 2; last_half = (self.ac[hi - 1] - self.bc[hi - 1]) / 2
        tot = np.empty(draws)
        for k in range(draws):
            rest = 1 + rng.choice(len(I) - 1, n - 1, replace=False); rest.sort()
            p = I[np.r_[0, rest]]
            s = rng.choice((1, -1)) * np.where(np.arange(n) % 2 == 0, 1, -1)
            px = np.r_[mid_o[p], last_mid]; h = np.r_[half[p], last_half]
            tot[k] = (s * np.diff(px) / PIP - (h[:-1] + h[1:]) / PIP - EXTRA).sum()
        return tot
