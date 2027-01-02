"""zonefirst.py の試験。先を見ていないこと(打ち切り・後ろを作り物にする)と、帯の順序。勝ち負けは見ない。"""
import unittest

import numpy as np
import pandas as pd

import data as D
import zonefirst as Z
from test_slant import scrambled

CUT = pd.Timestamp("2023-09-01")
COLS = ["side", "wave", "zone", "margin", "dead_on", "time", "pattern", "inzone", "entry", "stop", "target", "blocked",
        "flip", "flip_noreact", "zone_lo", "zone_hi", "wave_start"]


def run(mk, lad):
    V, E = [], []
    for s in (1, -1):
        v, e = Z.one(mk, *lad.split(">"), s, None)          # 三角・ウェッジの保存物は読まない(今の足だけで作る型)
        V += v
        E += e
    return pd.DataFrame(V), pd.DataFrame(E)


def before(E, t):
    x = E[pd.to_datetime(E.time) < t]
    return x[COLS].sort_values(COLS[:6], kind="stable").reset_index(drop=True)


class ZoneFirst(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()
        cls.full = {lad: run(cls.mk, lad) for lad in ("H4>M15", "M15>M5")}

    def check(self, other, margin=pd.Timedelta("3D")):
        for lad, (V, E) in self.full.items():
            v2, e2 = run(other, lad)
            a, b = before(E, CUT - margin), before(e2, CUT - margin)
            self.assertGreater(len(a), 20)
            pd.testing.assert_frame_equal(a, b)
            key = ["side", "wave", "zone", "margin", "dead_on", "from_time"]
            x = V[V.from_time < CUT - margin][key].sort_values(key).reset_index(drop=True)
            y = v2[v2.from_time < CUT - margin][key].sort_values(key).reset_index(drop=True)
            pd.testing.assert_frame_equal(x, y)

    def test_cutting_the_future_changes_nothing_before_it(self):
        self.check(D.Market(cut=CUT))

    def test_scrambling_the_future_changes_nothing_before_it(self):
        self.check(scrambled(self.mk, CUT, np.random.default_rng(0)))

    def test_every_entry_follows_the_zone_touch_and_keeps_the_rules(self):
        for V, E in self.full.values():
            self.assertTrue((E.t >= 0).all() and (E.i == E.t + 1).all())
            first = E.pts.map(lambda x: min(int(y.split(":")[1]) for y in x.split(";")))
            self.assertTrue((first >= E.top_i).all())
            ok = E[E.blocked == ""]
            self.assertTrue((ok.rr >= 2).all())
            s = np.where(ok.side == "long", 1, -1)
            self.assertTrue((s * (ok.entry - ok.stop) > 0).all())
            self.assertTrue((s * (ok.target - ok.wave_start) > 0).all())
            self.assertTrue((s * (ok.zone_hi - ok.zone_lo) >= 0).all())
            merged = E.merge(V[["ladder", "side", "wave", "zone", "margin", "dead_on", "visit", "from_time", "to_time"]],
                             on=["ladder", "side", "wave", "zone", "margin", "dead_on", "visit"])
            self.assertEqual(len(merged), len(E))
            self.assertTrue((pd.to_datetime(merged.time) > merged.from_time).all())


if __name__ == "__main__":
    unittest.main()
