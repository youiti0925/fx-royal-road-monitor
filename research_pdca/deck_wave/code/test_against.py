import unittest

import numpy as np
import pandas as pd

import against as A
import data as D
from test_slant import scrambled


class Against(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mk = D.Market()
        cls.t = pd.read_csv(D.STUDY / "tables" / "against_entries_big.csv", encoding="utf-8-sig", parse_dates=["time"])

    def rows(self, n, seed):
        x = self.t.iloc[np.random.default_rng(seed).permutation(len(self.t))[:n]]
        for r in x.itertuples():
            L = self.mk.bars(r.ladder.split(">")[1])
            yield r, L, int(np.searchsorted(L.t, np.datetime64(r.time)))

    def test_leg_is_the_one_that_decides_the_direction(self):
        fr = A.Frames(self.mk)
        for r, L, i in self.rows(60, 1):
            htf = r.ladder.split(">")[0]
            row = type("R", (), dict(ladder=r.ladder, side=r.side, i=i))
            a = A.record(fr, row)
            if a[f"dir_{htf}_same"] != 1:
                self.assertTrue(np.isnan(a["depth"]))
                continue
            H = self.mk.bars(htf)
            n = int(np.searchsorted(H.end, L.end[i], side="right"))
            s = 1 if r.side == "long" else -1
            since = H.t[:n] >= np.datetime64(pd.Timestamp(a["leg_start_time"]))
            far = H.h[:n][since].max() if s > 0 else H.l[:n][since].min()
            self.assertGreaterEqual(s * (a["leg_end"] - a["leg_start"]), 0)
            self.assertLessEqual(s * (a["leg_end"] - far), 1e-9)
            # 線を終値で抜けていれば向きは変わっている
            last = H.c[n - 1]
            self.assertGreaterEqual(s * (last - a["leg_start"]), 0)

    def test_nothing_after_the_decision_bar(self):
        keys = ("depth", "depth_now", "time_ratio", "leg_start", "leg_end", "htf_ema_side", "dir_H1_same", "dir_H4_same",
                "dir_D_same", "dir_W_same", "ema_D_side")
        for r, L, i in self.rows(6, 2):
            row = type("R", (), dict(ladder=r.ladder, side=r.side, i=i))
            fake = scrambled(self.mk, pd.Timestamp(L.end[i]), np.random.default_rng(3))
            a, b = A.record(A.Frames(self.mk), row), A.record(A.Frames(fake), row)
            for k in keys:
                np.testing.assert_allclose(a[k], b[k], err_msg=f"{r.time} {k}")
            for tf in ("D", r.ladder.split(">")[0], "M15"):
                got = []
                for m in (self.mk, fake):
                    bars = m.bars(tf)
                    n = int(np.searchsorted(bars.end, L.end[i], side="right"))
                    v, _, value, _ = A.deciding(bars, A.trace(bars), n)
                    got.append((v, value))
                self.assertEqual(got[0], got[1], f"{r.time} {tf}")


if __name__ == "__main__":
    unittest.main()
