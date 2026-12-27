"""ground.py の試験。 python -m unittest test_ground (このフォルダで)
先を見ていないかの試験は本物の1分足を使う(2025-07-01 の前だけ)。勝ち負けは計算しない。"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import ground as G
import scan as S

SEED = 6


def bars(h, l, c=None):
    n = len(h)
    t = pd.date_range("2023-03-01", periods=n, freq="1D").values.astype("datetime64[ns]")
    h, l = np.array(h, float), np.array(l, float)
    c = (h + l) / 2 if c is None else np.array(c, float)
    return D.Bars(t, t + np.timedelta64(1, "D"), c, h, l, c, np.ones(n))


class Label(unittest.TestCase):
    def test_hh_hl_and_waits_for_confirmation(self):
        x = np.r_[np.arange(10, 20), np.arange(19, 14, -1), np.arange(15, 26), np.arange(25, 20, -1), np.arange(21, 32)]
        b = bars(x + 1.0, x - 1.0)
        ph, pl = D.pivots(b.h, b.l, G.KD)
        self.assertEqual(G.label(b, ph, pl, len(x))[2], 1)
        second_low = int(pl[1])
        self.assertIsNone(G.label(b, ph, pl, second_low + G.KD)[2])      # 右に5本そろう前は使わない


class OwnerLines(unittest.TestCase):
    def test_reused_function_and_closed_bars_only(self):
        mk = D.Market()
        g, n = G.Ground(mk), 1500
        x = g.owner_lines("H4", n, 60)
        later = mk.bars("H4")
        for k in ("o", "h", "l", "c"):
            getattr(later, k)[n:] = 1.0                        # 閉じていない足を壊しても同じ
        self.assertEqual(G.Ground(mk).owner_lines("H4", n, 60), x)
        lines = x["LOW"]["top"] + x["HIGH"]["top"]
        self.assertTrue(lines)
        for kind in ("LOW", "HIGH"):
            self.assertLessEqual(len(x[kind]["top"]), 3)       # M047
        for v in lines:
            self.assertGreaterEqual(v["b"] - v["a"], 20)       # K17
            self.assertGreaterEqual(len(v["touches"]) - 2, 2)  # 端を除いて2回
            self.assertTrue(all(v["a"] <= t <= v["b"] < n for t in v["touches"]))


class NoLookAhead(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()

    def columns(self, mk, rows):
        return G.Ground(mk).table(rows.reset_index(drop=True), set(zip(rows.side, rows.time)))

    def test_six_decision_times(self):
        rng = np.random.default_rng(SEED)
        for htf, ltf in (("H4", "M15"), ("H1", "M5")):
            d = S.find(self.mk, htf, ltf, methods=("reversal", "cont", "line_htf"))
            d = d.sort_values("time", kind="stable").reset_index(drop=True)
            for k in sorted(rng.choice(np.arange(20, len(d)), 3, replace=False)):
                T = pd.Timestamp(d.time.iloc[int(k)])
                rows = d[d.time <= str(T)].tail(5)
                full = self.columns(self.mk, rows)
                m = self.mk.m1.copy()
                late = (m.t >= T).values
                base = 100 + 80 * rng.random(int(late.sum()))
                wide = 5 * rng.random((2, int(late.sum())))
                m.loc[late, "o"], m.loc[late, "c"] = base, base
                m.loc[late, "h"], m.loc[late, "l"], m.loc[late, "ac"] = base + wide[0], base - wide[1], base + 0.01
                for name, mk in (("cut", D.Market(cut=T)), ("random", D.Market(m1=m))):
                    with self.subTest(frame=f"{htf}>{ltf}", time=str(T), how=name):
                        pd.testing.assert_frame_equal(self.columns(mk, rows), full)


if __name__ == "__main__":
    unittest.main()
