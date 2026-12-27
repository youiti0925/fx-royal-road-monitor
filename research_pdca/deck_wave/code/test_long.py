"""long.py の試験。 python -m unittest test_long (このフォルダで)
本物の1分足を使う(2025-07-01 の前だけ)。勝ち負けは計算しない。"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import filters as F
import long as G
import scan as S
from test_slant import scrambled

SEED = 78


def slow_touches(c, a, val, x1, x2, width):
    """1本ずつ数え直す(終値の判定はしない)。"""
    g = (val[x2] - val[x1]) / (x2 - x1)
    groups, last = [], None
    for k in range(x1, x2 + 1):
        if val[k] >= val[x1] + g * (k - x1) - width * a[k]:
            if last is None or k - last >= G.GAP:
                groups.append([k])
            else:
                groups[-1].append(k)
            last = k
    return sum(1 for grp in groups if x1 not in grp and x2 not in grp)


class Lines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()
        cls.sh = G.Long(cls.mk, "H4", "M15", 1, dict(S.P), F.News(cls.mk.pair))

    def test_lines_match_a_one_by_one_count(self):
        L, up = self.sh.L, self.sh.lines(0.6)[0]
        ph = self.sh.ph.tolist()
        for r in up.sample(400, random_state=SEED).itertuples():
            x1, x2 = int(r.x1), int(r.x2)
            self.assertTrue(1 <= ph.index(x2) - ph.index(x1) <= G.SWINGS - 1)
            g = (L.h[x2] - L.h[x1]) / (x2 - x1)
            line = L.h[x1] + g * (np.arange(len(L.c)) - x1)
            over = np.nonzero(L.c[x1 + 1:int(r.end) + 1] > line[x1 + 1:int(r.end) + 1])[0]
            self.assertEqual(int(r.death), int(x1 + 1 + over[0]) if len(over) else int(r.end) + 1)
            self.assertEqual(int(r.touches), slow_touches(L.c, L.a, L.h, x1, x2, 0.6))

    def test_window_is_the_last_six_swings(self):
        up, ph, kp = self.sh.lines(0.6)[0], self.sh.ph, self.sh.p["kp"]
        for r in up.sample(200, random_state=SEED).itertuples():
            for b in (int(r.start), int(r.end)):
                last = ph[ph <= b - 1 - kp][-G.SWINGS:]
                self.assertTrue(int(r.x1) in last and int(r.x2) in last, (r, b))


class FunnelCountedOnce(unittest.TestCase):
    """段の1〜5は入る足だけで決まる。2つの足の組を足しても、同じ入る足は1回。"""

    def test_same_entry_frame_is_not_added_twice(self):
        per = {"H4>M15": {"a": 5}, "H1>M15": {"a": 5}, "H1>M5": {"a": 7}}
        row = dict(side="long", time="2024-01-01", etype="break")
        rows = pd.DataFrame([dict(row, ladder="H4>M15"), dict(row, ladder="H1>M15")])
        got = G.funnel_once(per, {"rows": rows})
        self.assertEqual([(r["entry_frame"], r["a"], r["rows"]) for r in got], [("M15", 5, 1), ("M5", 7, 0)])

    def test_the_saved_table_has_each_entry_frame_once(self):
        t = pd.read_csv(D.STUDY / "tables" / "long_funnel.csv", encoding="utf-8-sig")
        self.assertFalse(t.duplicated(["touch_width", "need", "entry_frame"]).any())


class Entries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()

    def test_every_entry_obeys_the_reading(self):
        for need in G.NEEDS:
            d, _ = G.find(self.mk, "H4", "M15", "06", need)
            self.assertTrue(len(d))
            L = self.mk.bars("M15")
            for r in d.itertuples():
                s = 1 if r.side == "long" else -1
                A = D.mirror(L, s)
                q = (r.q_h1, r.q_h2, r.q_l1, r.q_l2)
                for (x1, x2), val, c, strict in (((q[0], q[1]), A.h, A.c, True), ((q[2], q[3]), -A.l, -A.c, need == "both")):
                    g = (val[x2] - val[x1]) / (x2 - x1)
                    i = np.arange(x1 + 1, r.brk_i)
                    self.assertFalse((c[i] > val[x1] + g * (i - x1) + 1e-9).any())
                    if strict:
                        self.assertGreaterEqual(x2 - x1, G.MIN_SPAN)
                        self.assertGreaterEqual(slow_touches(c, A.a, val, x1, x2, 0.6), G.MIN_TOUCH)
                    self.assertLess(x2 + 3, r.brk_i)

    def test_four_decision_times(self):
        rng = np.random.default_rng(SEED)
        picks = [("H4", "M15", "06", "one"), ("H1", "M15", "06", "both"), ("H1", "M5", "03", "one"),
                 ("H1", "M5", "06", "both")]
        for htf, ltf, w, need in picks:
            d = G.passed(G.find(self.mk, htf, ltf, w, need)[0])
            r = d.iloc[int(rng.integers(len(d)))]
            T, b = pd.Timestamp(r.time), int(r.brk_i)
            run = lambda mk: G.find(mk, htf, ltf, w, need, first_bar=b, last_bar=b + 1)[0]
            upto = lambda x: x[pd.to_datetime(x.time) <= T].reset_index(drop=True).dropna(axis=1, how="all")
            full = upto(run(self.mk))
            self.assertTrue(((full.time == r.time) & (full.side == r.side)).any())
            both = lambda mk: G.find_both(mk, htf, ltf, w, need, first_bar=b - 3000, last_bar=b + 1)
            scenes = both(self.mk)
            early = lambda x: x[pd.to_datetime(x.time) <= T].reset_index(drop=True) if len(x) else x
            scenes = early(scenes)
            self.assertTrue(len(scenes))
            for name, mk in (("cut", D.Market(cut=T)), ("random", scrambled(self.mk, T, rng))):
                with self.subTest(frame=f"{htf}>{ltf}", time=str(T), how=name):
                    pd.testing.assert_frame_equal(upto(run(mk)), full, check_dtype=False)
                    got = early(both(mk))
                    pd.testing.assert_frame_equal(got, scenes, check_dtype=False)


if __name__ == "__main__":
    unittest.main()
