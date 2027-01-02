"""slant.py の試験。 python -m unittest test_slant (このフォルダで)
本物の1分足を使う(2025-07-01 の前だけ)。勝ち負けは計算しない。"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import ground as G
import slant as SL

SEED = 74


def scrambled(mk, T, rng):
    """時刻 T 以後の1分足を作り物にした Market。"""
    m = mk.m1.copy()
    late = (m.t >= T).values
    base = 100 + 80 * rng.random(int(late.sum()))
    wide = 5 * rng.random((2, int(late.sum())))
    m.loc[late, "o"], m.loc[late, "c"] = base, base
    m.loc[late, "h"], m.loc[late, "l"], m.loc[late, "ac"] = base + wide[0], base - wide[1], base + 0.01
    return D.Market(m1=m)


class Lines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()

    def test_same_lines_as_owner_settings_in_ground(self):
        g, rng, seen = G.Ground(self.mk), np.random.default_rng(SEED), 0
        for s in (1, -1):
            f = SL.Frame(D.mirror(self.mk.bars("H4"), s), 0.01)
            for n in rng.integers(300, 4000, 15):
                for p in SL.PERIODS:
                    x = g.owner_lines("H4", int(n), p)["HIGH" if s > 0 else "LOW"]["top"]
                    y = f.lines(int(n), p)["asis"]
                    self.assertEqual([(v["a"], v["b"]) for v in x], [(v["a"], v["b"]) for v in y])
                    seen += len(x)
        self.assertGreater(seen, 50)

    def test_no_bar_after_the_line_is_frozen_changes_it(self):
        B = self.mk.bars("H1")
        h, l, c = B.h.copy(), B.l.copy(), B.c.copy()
        n = 5000
        h[n:], l[n:], c[n:] = 999.0, 1.0, 500.0
        junk = D.Bars(B.t, B.end, B.o, h, l, c, B.a)
        for p in SL.PERIODS:
            a, b = SL.Frame(B, 0.01).lines(n, p), SL.Frame(junk, 0.01).lines(n, p)
            self.assertEqual(a, b)
            for ln in a["asis"] + a["strict"]:
                self.assertLess(ln["b"], n)
                self.assertLess(ln["pivots"], n)          # 山の右の確定の足も抜けの足より前


class Entries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()
        cls.d = {}
        for htf, ltf, frame in (("H4", "M15", "ltf"), ("H4", "M15", "htf"), ("H1", "M5", "ltf"), ("H1", "M5", "htf")):
            cls.d[htf, ltf, frame] = SL.job(None, cls.mk, htf, ltf, frame, save=False)[0]

    def test_first_reading_has_no_close_beyond_before_the_break(self):
        for (htf, ltf, frame), d in self.d.items():
            x = d[d.reading == "first"]
            self.assertTrue(len(x) or frame == "htf")
            self.assertTrue((x.closed_through == 0).all() and (x.closes_beyond == 0).all())
            A = self.mk.bars(ltf if frame == "ltf" else htf)
            for r in x.itertuples():
                s = 1 if r.side == "long" else -1
                i = np.arange(r.a_i + 1, r.brk_i)
                self.assertFalse((s * A.c[i] > s * (r.y0 + r.slope * (i - r.a_i)) + 1e-9).any())
                self.assertGreater(s * A.c[r.brk_i], s * (r.y0 + r.slope * (r.brk_i - r.a_i)))

    def test_no_pivot_after_the_break(self):
        for d in self.d.values():
            self.assertTrue((pd.to_datetime(d.line_pivot_last) < pd.to_datetime(d.break_bar)).all())
            self.assertTrue((pd.to_datetime(d.line_b) < pd.to_datetime(d.break_bar)).all())
            self.assertTrue((pd.to_datetime(d.break_time) < pd.to_datetime(d.time)).all())

    def test_six_decision_times(self):
        rng = np.random.default_rng(SEED)
        picks = [("H4", "M15", "ltf"), ("H4", "M15", "htf"), ("H1", "M5", "ltf"), ("H1", "M5", "htf")]
        picks += picks[:2]
        for htf, ltf, frame in picks:
            d = SL.passed(self.d[htf, ltf, frame], None)
            r = d.iloc[int(rng.integers(len(d)))]
            T, b = pd.Timestamp(r.time), int(r.brk_i)
            run = lambda mk: SL.job(None, mk, htf, ltf, frame, first_bar=b, last_bar=b + 1, save=False)[0]
            upto = lambda x: x[pd.to_datetime(x.time) <= T].reset_index(drop=True).dropna(axis=1, how="all")   # 後の行だけの列は除く
            full = upto(run(self.mk))
            self.assertTrue(((full.time == r.time) & (full.side == r.side)).any())
            for name, mk in (("cut", D.Market(cut=T)), ("random", scrambled(self.mk, T, rng))):
                with self.subTest(frame=f"{htf}>{ltf} {frame}", time=str(T), how=name):
                    pd.testing.assert_frame_equal(upto(run(mk)), full, check_dtype=False)


if __name__ == "__main__":
    unittest.main()
