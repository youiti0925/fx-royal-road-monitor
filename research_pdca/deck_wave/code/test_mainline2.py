import unittest

import numpy as np
import pandas as pd

import data as D
import mainline2 as M2
from test_slant import scrambled


class Mainline2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        read = lambda n: pd.read_csv(D.STUDY / "tables" / n, encoding="utf-8-sig")
        cls.depth, cls.size = read("mainline2_depth.csv"), read("mainline2_size.csv")
        cls.entries = read("mainline2_entries_big.csv")

    def test_a_tighter_reading_never_adds_scenes(self):
        for _, x in self.depth.groupby(["frame", "method"]):
            n = x.set_index("reading").scenes
            for tag in ("ひげ", "上の足の終値", "入る足の終値"):
                got = [n[f"最後の波の戻し {c}%以下({tag})"] for c in ("61.8", "78.6", "90")] + [n["本筋のまま"]]
                self.assertEqual(got, sorted(got))
        for _, x in self.size.groupby(["frame", "method"]):
            n = x.set_index("reading").scenes
            for tag in ("線の入りは残す", "型の入りだけ"):
                got = [n[f"型の高さが押しの{c}%以上({tag})"] for c in (30, 20, 10)] + [n["本筋のまま"]]
                self.assertEqual(got, sorted(got))

    def test_neck_readings_and_the_two_sides_add_up(self):
        t = pd.read_csv(D.STUDY / "tables" / "mainline2_neck.csv", encoding="utf-8-sig")
        for _, x in t.groupby(["frame", "method"]):
            n = x.set_index("reading").entries
            got = [n[f"首の傾き{c}以下(逆三尊・三尊だけ)"] for c in ("0.25", "0.5", "1")]
            self.assertEqual(got, sorted(got))

    def test_close_depth_is_never_deeper_than_wick_depth(self):
        e = self.entries.dropna(subset=["depth_wick"])
        self.assertTrue((e.depth_close_entry <= np.maximum(e.depth_wick, 0) + 1e-9).all())

    def test_nothing_after_the_decision_bar(self):
        mk = D.Market()
        e = self.entries[self.entries.source.str.startswith("三角") & self.entries.depth_wick.notna()]
        for r in e.iloc[np.random.default_rng(6).permutation(len(e))[:4]].itertuples():
            L = mk.bars(r.ladder.split(">")[1])
            i = int(np.searchsorted(L.t, np.datetime64(pd.Timestamp(r.time))))
            row = type("R", (), dict(ladder=r.ladder, side=r.side, i=i))
            fake = scrambled(mk, pd.Timestamp(L.end[i]), np.random.default_rng(7))
            a, b = M2.Measure(mk).depth(row), M2.Measure(fake).depth(row)
            for k in a:
                np.testing.assert_allclose(a[k], b[k], err_msg=f"{r.time} {k}")


if __name__ == "__main__":
    unittest.main()
