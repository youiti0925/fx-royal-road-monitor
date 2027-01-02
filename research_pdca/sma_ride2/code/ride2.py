"""EXPERIMENT (study gate not passed). Later-entry variants on top of sma_ride's engine. Rules: ../PREREG.md"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/sma_ride/code"))
from ride import *   # noqa: E402,F403  (rebinds ROOT/HERE to sma_ride's)
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parents[1]

FR = ("H1", "H4")
VARS = ("A0", "E1", "E2", "E3")
JP = {"A0": "A0 今まで(終値が20本平均をまたいだらすぐ乗る)",
      "E1": "E1 平均線から大きく離れたら乗る(値動きの平均幅1本分)",
      "E2": "E2 同じ側で3本続けて終わったら乗る",
      "E3": "E3 平均線そのものもその向きに傾いたら乗る"}


class World2(World):
    def want(self, tf, v):
        """wanted side after each bar close: +1, -1, 0."""
        a = self.side(tf, "A")
        if v == "A0": return a
        x = self.S[tf]; b = self.B[tf]; c, s20 = x["c"], x["s20"]
        d = np.round(np.nan_to_num(c - s20), 8)
        if v == "E1":
            pc = np.r_[np.nan, c[:-1]]
            tr = np.fmax(b["h"] - b["l"], np.fmax(abs(b["h"] - pc), abs(b["l"] - pc)))
            atr = pd.Series(tr).rolling(14).mean().values
            hit = (a != 0) & (d * a >= atr) & (d * a > 0)
        elif v == "E2":
            ok = pd.Series((a != 0) & (d * a > 0))
            hit = (ok & ok.shift(1, fill_value=False) & ok.shift(2, fill_value=False)).values
            seg0 = np.cumsum(np.r_[True, a[1:] != a[:-1]])      # all 3 closes inside the same segment
            hit = hit & np.r_[False, False, seg0[2:] == seg0[:-2]]
        else:
            slope = np.full(len(c), 0.0); slope[3:] = np.round(np.nan_to_num(s20[3:] - s20[:-3]), 8)
            hit = (a != 0) & (d * a > 0) & (slope * a > 0)
        seg = np.cumsum(np.r_[True, a[1:] != a[:-1]])
        on = pd.Series(hit.astype(int)).groupby(seg).cummax().values.astype(bool)
        return np.where(on, a, 0)

    def rides2(self, tf, v, y):
        J, I, hi = self.fills(tf, y)
        want = self.want(tf, v)[J]
        ch = np.flatnonzero(np.r_[True, want[1:] != want[:-1]])
        out, slots = [], []
        for n, k in enumerate(ch):
            s = int(want[k])
            if s == 0: continue
            nxt = ch[n + 1] if n + 1 < len(ch) else None
            out.append((s, int(I[k]), None if nxt is None else int(I[nxt])))
            slots.append((k, len(I) if nxt is None else nxt))
        d = self.table(out, hi)
        d["k0"] = [a for a, _ in slots]; d["k1"] = [b for _, b in slots]
        return d
