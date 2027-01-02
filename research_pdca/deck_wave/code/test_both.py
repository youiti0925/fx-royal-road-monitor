"""tri_slant.py と both.py の試験。 python -m unittest test_both (このフォルダで)
本物の1分足を使う(2025-07-01 の前だけ)。勝ち負けは計算しない。"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import both as B
import data as D
import test_slant as X
import tri_slant as TS

SEED = 75
FRAMES = (("H4", "M15"), ("H1", "M5"))


class Tri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()
        cls.d = {f: TS.find(cls.mk, *f) for f in FRAMES}

    def test_entries_are_outside_the_broken_line_and_pivots_are_confirmed(self):
        for (htf, ltf), d in self.d.items():
            L = self.mk.bars(ltf)
            for r in d.itertuples():
                s = 1 if r.side == "long" else -1
                h = (L.h, L.l)[s < 0]                                                  # 抜けた側の線を作る山(売りは谷)
                x1, x2 = r.q_h1, r.q_h2                                    # 買いの向きの山(売りは元の谷)
                now = h[x1] + (h[x2] - h[x1]) / (x2 - x1) * (int(r.i) - x1)
                self.assertGreater(s * (r.entry - now), 0)                             # 入る足の線の外(K25)
                last = max(r.q_h1, r.q_h2, r.q_l1, r.q_l2)
                self.assertLessEqual(last + TS.S.P["kp"], r.brk_i - 1)                 # 抜けの前に確定
                self.assertLess(pd.Timestamp(L.end[int(r.brk_i)]), pd.Timestamp(r.time))

    def test_six_decision_times(self):
        rng = np.random.default_rng(SEED)
        for f in FRAMES * 3:
            d = TS.passed(self.d[f], False)
            r = d.iloc[int(rng.integers(len(d)))]
            T, b = pd.Timestamp(r.time), int(r.brk_i)
            upto = lambda x: x[pd.to_datetime(x.time) <= T].reset_index(drop=True).dropna(axis=1, how="all")   # 後の行だけの列は除く
            run = lambda mk: upto(TS.find(mk, *f, first_bar=b, last_bar=b + 1))
            full = run(self.mk)
            self.assertTrue(len(full))
            for name, mk in (("cut", D.Market(cut=T)), ("random", X.scrambled(self.mk, T, rng))):
                with self.subTest(frame=f, time=str(T), how=name):
                    pd.testing.assert_frame_equal(run(mk), full, check_dtype=False)


class Both(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()
        cls.d = {f: B.find(cls.mk, *f) for f in FRAMES}

    def test_price_is_inside_at_the_decision_bar(self):
        for (htf, ltf), d in self.d.items():
            c = self.mk.bars(ltf).c[d.b.astype(int)]
            self.assertTrue(((c <= d.upper) & (c >= d.lower)).all())
            self.assertTrue((d.spread_buy_trigger >= d.upper).all() and (d.spread_sell_trigger <= d.lower).all())
            tri = d[d.kind.isin(B.TRIANGLES)]
            for k in ("q_h1", "q_h2", "q_l1", "q_l2"):
                self.assertTrue((tri[k] + TS.S.P["kp"] <= tri.b).all())

    def test_six_decision_times(self):
        rng = np.random.default_rng(76)
        for n, f in enumerate(FRAMES * 3):
            d = self.d[f]
            d = d[(d.kind == "SQUEEZE") == (n >= 4)]
            r = d.iloc[int(rng.integers(len(d)))]
            T, b = pd.Timestamp(r.time), int(r.b)
            run = lambda mk: B.find(mk, *f, first_bar=b, last_bar=b + 1).dropna(axis=1, how="all")
            full = run(self.mk)
            self.assertTrue(len(full))
            for name, mk in (("cut", D.Market(cut=T)), ("random", X.scrambled(self.mk, T, rng))):
                with self.subTest(frame=f, time=str(T), how=name):
                    pd.testing.assert_frame_equal(run(mk), full, check_dtype=False)


class TestSceneCountedOnce(unittest.TestCase):
    """両側の場面は上の足に関係しない。2つの足の組を足しても、同じ場面は1回。"""

    def test_identical_scenes_are_not_added_twice(self):
        one = pd.DataFrame([dict(b=10, kind="SYM", time="2024-01-01 00:00:00", news=0, shape_start="2023-12-31"),
                            dict(b=20, kind="WEDGE", time="2024-01-02 00:00:00", news=0, shape_start="2024-01-01")])
        two = pd.concat([one.assign(ladder="H4>M15"), one.assign(ladder="H1>M15")], ignore_index=True)
        self.assertEqual(len(B.pick(two, list(B.SL.FRAME_SETS["大: 2組を合わせて"][0]))), 2)
        with self.assertRaises(AssertionError):
            B.stats(two, (873, 177), "big", {})

    def test_the_saved_list_has_no_scene_twice(self):
        t = pd.read_csv(B.D.STUDY / "tables" / "both_scenes_big.csv", encoding="utf-8-sig")
        self.assertFalse(t.duplicated(["time", "kind"]).any())


if __name__ == "__main__":
    unittest.main()
