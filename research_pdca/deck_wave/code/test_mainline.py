import unittest

import numpy as np
import pandas as pd

import data as D
import mainline as ML
from test_slant import scrambled


class Mainline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        read = lambda n: pd.read_csv(D.STUDY / "tables" / n, encoding="utf-8-sig")
        cls.entries, cls.counts = read("mainline_entries_big.csv"), read("mainline_counts.csv")
        cls.k27, cls.both = read("mainline_k27.csv"), read("mainline_both_sides.csv")

    def test_no_entry_against_the_daily_or_the_4_hour(self):
        anti = self.entries.side.map(dict(long="下", short="上"))
        self.assertFalse((self.entries.dir_D == anti).any())
        self.assertFalse((self.entries.dir_H4 == anti).any())

    def test_counts_start_after_the_directions_exist(self):
        self.assertTrue((pd.to_datetime(self.entries.time) >= ML.START).all())
        self.assertTrue(self.entries.dir_D.isin(["上", "下"]).all())
        self.assertTrue(self.entries.dir_H4.isin(["上", "下"]).all())

    def test_all_line_is_at_least_each_method_and_at_most_their_sum(self):
        for _, x in self.counts.groupby(["row", "frame"]):
            one = x[~x.method.str.startswith("全部")]
            all_ = x[x.method.str.startswith("全部")].entries.iloc[0]
            self.assertGreaterEqual(all_, one.entries.max())
            self.assertLessEqual(all_, one.entries.sum())
            for r in x.itertuples():
                self.assertLessEqual(r.one_per_leg, r.entries)
                self.assertLessEqual(r.first_per_pullback, r.entries)

    def test_signs_add_up_and_cut_never_adds(self):
        k = self.k27
        self.assertTrue((k["break_3つそろう"] + k["break_2つ"] + k["break_1つ以下"] == k.break_entries).all())
        self.assertTrue((k["3つ未満の抜けは入らない(戻りだけ): 場面"] <= k["今のまま: 場面"]).all())

    def test_stricter_both_sides_filter_has_fewer_scenes(self):
        for _, x in self.both.groupby(["frame", "shape", "order_line", "news"]):
            n = x.set_index("filter").scenes
            self.assertLessEqual(n["ためが両側+間隔10倍以上"], n["ためが片側以上+間隔10倍以上"])
            self.assertLessEqual(n["ためが片側以上+間隔10倍以上"], n["形だけ(ため・間隔を見ない)"])


class NothingAfter(unittest.TestCase):
    def test_big_wave_depth_uses_nothing_after_the_decision_bar(self):
        mk = D.Market()
        t = pd.read_csv(D.STUDY / "tables" / "mainline_entries_big.csv", encoding="utf-8-sig")
        for r in t.iloc[np.random.default_rng(4).permutation(len(t))[:5]].itertuples():
            L = mk.bars(r.ladder.split(">")[1])
            at = lambda when: int(np.searchsorted(L.t, np.datetime64(pd.Timestamp(when))))
            i, top = at(r.time), at(r.top_time)
            s = 1 if r.side == "long" else -1
            seg = D.mirror(L, s).l[top:i + 1]
            row = type("R", (), dict(ladder=r.ladder, side=r.side, i=i, top_i=top, low_i=top + int(np.argmin(seg))))
            fake = scrambled(mk, pd.Timestamp(L.end[i]), np.random.default_rng(5))
            self.assertEqual(ML.Big(mk).record(row), ML.Big(fake).record(row), r.time)


if __name__ == "__main__":
    unittest.main()
