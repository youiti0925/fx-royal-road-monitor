"""long2.py の試験。 python -m unittest test_long2 (このフォルダで)
本物の1分足を使う(2025-07-01 の前だけ)。勝ち負けは計算しない。"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import long as G
import long2 as N
from test_long import slow_touches
from test_slant import scrambled

SEED = 79


class Entries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()

    def test_every_entry_obeys_the_reading(self):
        for need in N.NEEDS:
            d, _ = N.find(self.mk, "H4", "M15", need, "m039", "07")
            self.assertTrue(len(d))
            L = self.mk.bars("M15")
            for r in d.itertuples():
                A = D.mirror(L, 1 if r.side == "long" else -1)
                a1, a2, c1, c2 = r.q_h1, r.q_h2, r.q_l1, r.q_l2
                gu, gd = (A.h[a2] - A.h[a1]) / (a2 - a1), (A.l[c2] - A.l[c1]) / (c2 - c1)
                up = lambda i: A.h[a1] + gu * (i - a1)
                dn = lambda i: A.l[c1] + gd * (i - c1)
                i = np.arange(a1 + 1, r.brk_i)
                self.assertFalse((A.c[i] > up(i) + 1e-9).any())                       # 抜ける側は1回も越えない
                j = np.arange(c1 + 1, r.brk_i + 1)
                self.assertFalse((A.c[j] < dn(j) - 0.3 * A.a[j] - 1e-9).any())        # 相手は ATR×0.3 まで
                x0, xe = max(a1, c1), max(a2, c2)                                    # 2本ともある所で幅を測る
                self.assertLessEqual(up(xe) - dn(xe), 0.7 * (up(x0) - dn(x0)) + 1e-9)
                self.assertGreaterEqual(a2 - a1, G.MIN_SPAN)
                self.assertGreaterEqual(touches(A.a, A.h, a1, a2), G.MIN_TOUCH)
                if need == "both":
                    self.assertGreaterEqual(c2 - c1, G.MIN_SPAN)
                    self.assertGreaterEqual(touches(A.a, -A.l, c1, c2), G.MIN_TOUCH)

    def test_four_decision_times(self):
        rng = np.random.default_rng(SEED)
        for htf, ltf, need, rank, ratio in (("H4", "M15", "one", "m039", "07"), ("H1", "M15", "both", "m039", "05"),
                                            ("H1", "M5", "one", "touch", "07"), ("H1", "M5", "both", "touch", "07")):
            d = G.passed(N.find(self.mk, htf, ltf, need, rank, ratio)[0])
            r = d.iloc[int(rng.integers(len(d)))]
            T, b = pd.Timestamp(r.time), int(r.brk_i)
            run = lambda mk: N.find(mk, htf, ltf, need, rank, ratio, first_bar=b, last_bar=b + 1)[0]
            upto = lambda x: x[pd.to_datetime(x.time) <= T].reset_index(drop=True).dropna(axis=1, how="all")
            full = upto(run(self.mk))
            self.assertTrue(((full.time == r.time) & (full.side == r.side)).any())
            for name, mk in (("cut", D.Market(cut=T)), ("random", scrambled(self.mk, T, rng))):
                with self.subTest(frame=f"{htf}>{ltf}", time=str(T), how=name):
                    pd.testing.assert_frame_equal(upto(run(mk)), full, check_dtype=False)


class SavedList(unittest.TestCase):
    def test_big_entry_list_is_not_empty(self):
        t = pd.read_csv(D.STUDY / "tables" / "long2_entries_big.csv", encoding="utf-8-sig")
        self.assertGreater(len(t), 0)


def touches(a, val, x1, x2):
    """触れどうしを2本離す読みで1本ずつ数える。"""
    old, G.GAP = G.GAP, N.GAP
    try:
        return slow_touches(None, a, val, x1, x2, N.WIDTH)
    finally:
        G.GAP = old


if __name__ == "__main__":
    unittest.main()
