"""Scene detection only (no outcomes). Buy form: price * side. Data 2022-01..2024-01 via own.load()."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/zone_year2/check"))
import numpy as np, pandas as pd
import own

MID = dict(kind="basic", slope=1.0, order=False, near=0.25, window=3, body=0.5, broke="sma", cl_n=6, cl_h=2.0)


class H1:
    def __init__(self):
        self.D = own.Data(own.load())
        assert self.D.m.t.max() < pd.Timestamp("2024-02-01")
        b = self.D.B["H1"]
        self.n = len(b["c"]); self.a = b["a"]; self.start, self.end = b["start"], b["end"]
        c = pd.Series(b["c"])
        s20, s75 = c.rolling(20).mean().values, c.rolling(75).mean().values
        self.S = {}
        for s in (1, -1):
            m = own.mirror(b, s)
            slope = np.r_[np.full(24, np.nan), s * (s75[24:] - s75[:-24])] / self.a
            self.S[s] = dict(o=m["o"], h=m["h"], l=m["l"], c=m["c"], s20=s * s20, s75=s * s75, slope=slope)
        self.year = np.zeros(self.n, int)
        for y, (p, q) in own.YEARS.items():
            self.year[(self.end >= np.datetime64(p)) & (self.end < np.datetime64(q))] = y

    def dir_ok(self, s, slope, order=False):
        """slope None/0 = flat filter off (sign of the slope only)."""
        x = self.S[s]
        ok = (x["slope"] >= slope) if slope else (x["slope"] > 0)
        return ok & (x["s20"] > x["s75"]) if order else ok

    def signals(self, **kw):
        P = dict(MID, **kw); out = []
        for s in (1, -1):
            x = self.S[s]; o, h, l, c, s20 = x["o"], x["h"], x["l"], x["c"], x["s20"]; a = self.a
            ok = self.dir_ok(s, P["slope"], P["order"])
            body = c - o
            candle = (body > 0) & (body >= P["body"] * a)
            armed = active = False; start = last = 0; low = 0.0; block = -1
            for i in range(100, self.n):
                if P["kind"] == "cluster":
                    N = P["cl_n"]; hi, lo = h[i-N:i].max(), l[i-N:i].min()
                    if (i > block and ok[i] and candle[i] and self.year[i] and hi - lo <= P["cl_h"] * a[i-1]
                            and (l[i-N:i] <= s20[i-N:i] + P["near"] * a[i-N:i]).any()
                            and (hi - s20[i-1]) <= P["cl_h"] * a[i-1] and c[i] > hi and c[i] > s20[i]):
                        out.append(dict(s=s, i=i, low=min(lo, l[i]), L=N + 1, start=i - N, ref=hi, year=self.year[i]))
                        block = i + N
                    continue
                away = l[i] > s20[i] + P["near"] * a[i]
                if away:
                    armed = True
                elif armed:
                    if not active: active, start, low = True, i, l[i]
                    low = min(low, l[i]); last = i
                if not active: continue
                if P["broke"] == "swing":
                    if i - start > 24: active = False; continue
                    ref = h[start-24:start].max(); broke = c[i] > ref
                else:
                    if i - last > P["window"]: active = False; continue
                    ref = s20[i] if P["broke"] == "sma" else h[i-1]; broke = c[i] > ref
                low = min(low, l[i])
                if candle[i] and broke and ok[i]:
                    if self.year[i]:
                        out.append(dict(s=s, i=i, low=low, L=min(i - start + 1, 48), start=start, ref=ref, year=self.year[i]))
                    active = armed = False
        return sorted(out, key=lambda e: (e["i"], e["s"]))

    def f_state(self, s):
        """PREREG addendum F, conditions 2, 3, 5 (bar state)."""
        x = self.S[s]; s20, s75 = x["s20"], x["s75"]
        rising = np.r_[np.zeros(3, bool), s20[3:] >= s20[:-3]]
        side = pd.Series(x["c"] > s75)
        flips = (side != side.shift()).astype(float).rolling(35).sum().values      # changes inside 36 bars
        return (s20 > s75) & rising & (flips <= 2)

    def f_low_ok(self, s, j, L):
        """condition 4: the last L lows all above the 75 SMA."""
        x = self.S[s]
        return bool((x["l"][j-L+1:j+1] > x["s75"][j-L+1:j+1]).all())

    def fill_minute(self, i):
        """First 1m bar at/after the close of 1H bar i = next bar's open."""
        return int(np.searchsorted(self.D.t, self.end[i]))
