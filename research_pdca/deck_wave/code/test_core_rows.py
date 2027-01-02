"""core_rows.py の列の試し。行ごとに1つ: 値が決まりの通りか + 判断の時より後の値段を作り物にしても変わらないか。"""
import os
import unittest

import numpy as np
import pandas as pd

import core_rows as C
import data as D
from test_slant import scrambled

LOOK = ["against_higher", "pair_htf_dir", "line_type", "htf_reached", "fib_zone_lo", "fib_zone_hi", "zone_then_candle",
        "axis_a", "axis_b", "axis_c", "axes", "neck_close", "triple", "setup", "candle_types", "confirm_type",
        "confirm_in_zone", "confirm_body_atr", "calendar_covered", "fundamental", "struct_W", "struct_D", "struct_H4",
        "struct_H1", "struct_ltf", "swing_D", "swing_H4", "wall_r1_atrE", "wall_r1_atrD", "wall_line_atrE",
        "converging_htf", "converging_ltf", "e_disagree", "e_agree", "five", "six_block", "ret_past_neck_atr",
        "ret_from_high_atr", "ln60_htf_lost_filter", "ln60_ltf_lost_top3", "ln60_htf_body", "slant_htf", "ind_ma"]


class CoreRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mk = D.Market()
        cls.mk = mk
        path = os.environ.get("CORE_ROWS_PKL")
        if not path:
            raise unittest.SkipTest("CORE_ROWS_PKL = core_rows_lists.pkl の場所")
        lists = pd.read_pickle(path)
        cls.all = pd.concat(lists.values(), ignore_index=True)
        cls.shapes = set(zip(*[cls.all[cls.all.pattern.isin(C.PATTERNS)][c] for c in ("side", "time")]))
        d = cls.all[cls.all.ladder.isin(C.BIG)]
        picks = [d[(d.pattern == p) & (d.side == s)].iloc[3] for p, s in
                 (("IHS", "long"), ("DB", "short"), ("LINE", "long"), ("SLANT", "short"), ("WEDGE", "long"))]
        picks.append(d[(d.etype != "break") & (d.pattern == "IHS")].iloc[7])
        cls.full = pd.DataFrame(picks).reset_index(drop=True)
        base = list(cls.all.columns[:cls.all.columns.get_loc("atr_ltf")])
        old = []
        for k in range(len(cls.full)):
            r = cls.full.iloc[[k]][base]
            end = mk.bars(r.ladder.iloc[0].split(">")[1]).end[int(r.i.iloc[0])]
            old.append(C.add(scrambled(mk, pd.Timestamp(end), np.random.default_rng(k)), r.reset_index(drop=True),
                             cls.shapes))
        cls.cut = pd.concat(old, ignore_index=True)

    def same(self, *cols):
        """後の値段を作り物にしても同じ。"""
        for c in cols:
            a, b = self.full[c], self.cut[c]
            if a.dtype.kind in "fi":
                np.testing.assert_allclose(a.to_numpy(float), b.to_numpy(float), rtol=1e-9, err_msg=c)
            else:
                self.assertEqual(a.fillna("").tolist(), b.fillna("").tolist(), c)

    def test_all_new_columns_have_no_look_ahead(self):
        self.same(*[c for c in LOOK if c in self.full])

    def test_K01(self):
        self.assertEqual(set(self.all.fundamental), {"未収集"})
        self.same("fundamental")

    def test_K02(self):
        lo, hi = C.calendar_range()
        self.assertTrue((self.all.calendar_covered == self.all.time.str[:10].between(lo, hi)).all())
        self.same("calendar_covered")

    def test_K08(self):
        self.assertEqual(int(self.all.against_higher.sum()), 0)
        self.same("against_higher", "pair_htf_dir")

    def test_K09(self):
        d = self.all
        self.assertTrue((d.htf_reached_any == ((d.axis_a_reached == 1) | (d.axis_c == 1))).all())
        self.same("htf_reached")

    def test_K10(self):
        d = self.all
        self.assertTrue((d[d.wall_line_atrE == 1].wall_r1_atrE == 1).all())
        self.same("wall_r1_atrE", "wall_r1_atrD", "wall_line_atrE")

    def test_K13(self):
        for tf in ("W", "D", "H4", "H1", "ltf"):
            self.assertTrue(self.all[f"struct_{tf}"].isin(["上", "下", "レンジ", "不明"]).all())
        self.same("struct_W", "struct_D", "struct_H4", "struct_H1", "struct_ltf", "swing_D", "swing_H4")

    def test_K17_to_K21_lines(self):
        self.same("ln60_htf_lost_filter", "ln60_ltf_lost_top3", "ln60_htf_body", "slant_htf")

    def test_K22(self):
        d = self.all
        self.assertFalse(d.line_type.isna().any())
        self.assertEqual(set(d[d.pattern == "SLANT"].line_type), {"斜めの線"})
        self.same("line_type")

    def test_K24(self):
        d = self.all
        self.assertTrue((d.fib_zone_lo <= d.fib_zone_hi).all())
        self.same("fib_zone_lo", "fib_zone_hi", "zone_then_candle")

    def test_K25(self):
        self.same("converging_htf", "converging_ltf")

    def test_K29_K30(self):
        d = self.all
        self.assertTrue((d["axes"] == d.axis_a + d.axis_b + d.axis_c).all())
        self.same("axis_a", "axis_b", "axis_c", "axes")

    def test_K33(self):
        d = self.all[self.all.pattern.isin(C.PATTERNS) & (self.all.method == "reversal")]
        self.assertTrue((d.neck_close == 1).all())
        self.assertTrue((self.all[self.all.triple == 1].pattern == "DB").all())
        self.same("neck_close", "triple")

    def test_K38(self):
        self.assertFalse(self.all.setup.isna().any())
        self.assertTrue((C.SETUPS.state != "").all())
        self.same("setup")

    def test_K40(self):
        d = self.all
        self.assertTrue((d[d.confirm_in_zone == 1].confirm_type != "").all())
        self.same("confirm_type", "confirm_in_zone")

    def test_K41(self):
        L = D.Bars(None, None, np.array([10.0, 9.0]), np.array([10.2, 9.9]), np.array([8.8, 9.1]),
                   np.array([9.0, 9.5]), np.array([1.0, 1.0]))
        self.assertEqual(C.candle_types(L, 1), ["はらみ足"])
        self.same("candle_types")

    def test_K42(self):
        d = self.all
        self.assertTrue((d.confirm_body_ok == (d.confirm_body_atr >= 1.0)).mean() > 0.999)   # 列は3桁で丸めてある
        self.same("confirm_body_atr")

    def test_K43(self):
        self.same("ret_past_neck_atr", "ret_from_high_atr")

    def test_K47_K48(self):
        d = self.all
        self.assertTrue((d.e_agree + d.e_disagree + d.e_unknown == 8).all())
        self.same("e_agree", "e_disagree")

    def test_K49(self):
        self.assertTrue(self.all.five.between(0, 5).all())
        self.same("five", "ind_ma")

    def test_K50(self):
        d = self.all
        need = d[["q1_trend", "q2_line", "q3_agree", "q5_action", "q6_stop"]].min(axis=1)
        self.assertTrue((d.six_block == 1 - need).all())
        self.same("six_block")


if __name__ == "__main__":
    unittest.main()
