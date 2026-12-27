"""signs.py の試験: 判断の時より後の1分足を切っても作り物にしても、印が同じ。 python -m unittest test_signs
本物の1分足を使う(2025-07-01 の前だけ)。勝ち負けは計算しない。"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import signs as G
import test_slant as X
import tri_slant as TS


class Signs(unittest.TestCase):
    def test_six_decision_times(self):
        rng = np.random.default_rng(77)
        full = G.Ctx()
        L = full.mk.bars("M15")
        d = TS.find(full.mk, "H4", "M15")
        for n, k in enumerate(rng.choice(len(d), 6, replace=False)):
            r = d.iloc[int(k)]
            s = 1 if r.side == "long" else -1
            e, b = int(r.i), int(r.brk_i)
            pending = n >= 4                                   # 予約の形(抜ける前)
            if pending:
                e = b = b - 1
            A = full.bars("M15", s)[0]
            up = G.through(r.q_h1, A.h[r.q_h1], r.q_h2, A.h[r.q_h2])
            dn = G.through(r.q_l1, A.l[r.q_l1], r.q_l2, A.l[r.q_l2])
            frame = "H1" if n == 3 else "M15"                  # 上の足の線の場合も見る
            if frame == "H1":
                A = full.bars("H1", s)[0]
                b = int(np.searchsorted(A.end, L.end[e], side="right")) - 2
                up, dn = G.flat(A.h[b - 1]), None
            start = max(b - 40, 0) if frame == "H1" else min(r.q_h1, r.q_l1)
            call = lambda c: G.measure(c, "H4>M15" if frame == "M15" else "H1>M15", s, frame, e, b, start, up, dn,
                                       pending=pending, etype="break")
            T = pd.Timestamp(L.end[e])
            want = pd.Series(call(full))
            for name, mk in (("cut", D.Market(cut=T)), ("random", X.scrambled(full.mk, T, rng))):
                c = G.Ctx()
                c.mk, c.mem = mk, {}
                with self.subTest(time=str(T), how=name, frame=frame, pending=pending):
                    pd.testing.assert_series_equal(pd.Series(call(c)), want)


if __name__ == "__main__":
    unittest.main()
