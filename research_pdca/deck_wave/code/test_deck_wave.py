"""直した所と足した決まりを、作った小さい足で確かめる。 python -m unittest test_deck_wave (このフォルダで)"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import filters as F
import scan as S
import tables as T

t0 = pd.Timestamp("2023-03-01")


def bars(ohlc, step="15min", a=1.0):
    n = len(ohlc)
    t = pd.date_range(t0, periods=n, freq=step).values.astype("datetime64[ns]")
    o, h, l, c = (np.array([x[k] for x in ohlc], float) for k in range(4))
    return D.Bars(t, t + np.timedelta64(pd.Timedelta(step)), o, h, l, c, np.full(n, a))


class FakeMarket:
    """足を直接渡す。向きはいつも上。"""
    pair = "EURUSD"

    def __init__(self, ltf):
        self.b = dict(M15=ltf, H4=ltf, H1=ltf, D=ltf, W=ltf)

    def bars(self, tf):
        return self.b[tf]

    def state(self, tf, k):
        n = len(self.b[tf].c)
        return np.ones(n, int), np.zeros(n, int)

    def low_minute(self, b, i, s):
        return pd.Timestamp(b.t[i])

    def spread_at(self, end):
        return 0.0001


class NoNews:
    def near(self, when, minutes=60):
        return False

    def untimed_day(self, when):
        return False


def path(points, per=4):
    """値段の折れ線を足にする。"""
    xs = [points[0]]
    for a, b in zip(points, points[1:]):
        xs += list(np.linspace(a, b, per + 1)[1:])
    return [(p, max(p, q) + 0.05, min(p, q) - 0.05, q) for p, q in zip(xs, xs[1:])]


PARAMS = dict(S.P, lk=2, wait=200, depart=1.0)


def line_rows(after_break, **over):
    # 100 で3回止められて、抜ける
    base = path([95, 100, 97, 100, 97, 100, 97, 99.5]) + [(99.5, 100.9, 99.4, 100.8), (100.8, 101.3, 100.7, 101.2)]
    x = S.Lines(FakeMarket(bars(base + after_break)), "H4", "M15", 1, dict(PARAMS, **over), NoNews(), "ltf")
    return x, x.run()


class HeadIsLowest(unittest.TestCase):
    """本物の足で: 2つの首の間に頭より先の所がある三尊が、直した後は0件(直す前は0件ではない)。"""

    def test_real_bars(self):
        mk = D.Market()
        L = mk.bars("M15")

        def wrong(headmin):
            d = S.find(mk, "H4", "M15", dict(headmin=headmin), methods=("reversal",))
            d = d[d.pattern == "IHS"]
            self.assertGreater(len(d), 100)
            n = 0
            for r in d.itertuples():
                low = L.l if r.side == "long" else -L.h
                n += low[int(r.p_N):int(r.p_N2) + 1].min() < low[int(r.p_Hd)]
            return n
        self.assertGreater(wrong(0), 0)
        self.assertEqual(wrong(1), 0)


PIN = (100.8, 100.92, 100.0, 100.9)  # 長い下ひげの陽線


class LineReturn(unittest.TestCase):
    def setUp(self):
        self.count_from = D.COUNT_FROM
        D.COUNT_FROM = t0

    def tearDown(self):
        D.COUNT_FROM = self.count_from

    def test_return_after_move_away(self):
        x, rows = line_rows(path([101.2, 104.0, 100.8]) + [PIN])
        self.assertEqual([r["etype"] for r in rows], ["touch1"])
        r = rows[0]
        self.assertAlmostEqual(r["line"], 100.05)
        self.assertEqual(r["touches"], 3)
        self.assertAlmostEqual(r["stop"], 100.0 - 0.5)  # 線と戻りの安値の低い方 - 0.5ATR
        self.assertAlmostEqual(r["target"], 104.05)     # 押しが始まった高値
        self.assertEqual(r["pull_over"], 0)

    def test_no_real_move_away_no_entry(self):
        x, rows = line_rows([(101.2, 101.0, 100.7, 100.8), PIN], depart=3.0)
        self.assertEqual(rows, [])

    def test_second_touch_is_separate(self):
        x, rows = line_rows(path([101.2, 104.0, 100.8]) + [PIN] + path([100.9, 103.0, 100.8]) + [PIN])
        self.assertEqual([r["etype"] for r in rows], ["touch1", "touch2"])

    def test_two_touches_enough_k36(self):
        base = path([95, 100, 97, 100, 97, 99.5]) + [(99.5, 100.9, 99.4, 100.8), (100.8, 101.3, 100.7, 101.2)]
        x = S.Lines(FakeMarket(bars(base + path([101.2, 104.0, 100.8]) + [PIN])), "H4", "M15", 1, PARAMS, NoNews(), "ltf")
        r = x.run()
        self.assertEqual([(q["touches"], q["strong_line"]) for q in r], [(2, 0)])

    def test_three_touches_needed(self):
        x, rows = line_rows(path([101.2, 104.0, 100.8]) + [PIN], ltouch=4)
        self.assertEqual(rows, [])

    def test_candle_needed(self):
        x, rows = line_rows(path([101.2, 104.0, 100.8]) + [(100.8, 100.9, 100.0, 100.3)])
        self.assertEqual(rows, [])


class Repairs(unittest.TestCase):
    def frame(self):
        base = dict(side="long", time="2023-01-02 10:00:00", entry=1.0, stop=0.9, opp="a", pull_over=0, rr_top=2.5,
                    news=0, fall=0, band=0, method="reversal")
        return pd.DataFrame([dict(base, ladder="H4>M15"), dict(base, ladder="H1>M15"),
                             dict(base, ladder="H1>M15", time="2023-01-02 11:00:00", pull_over=1),
                             dict(base, ladder="H1>M15", time="2023-01-02 12:00:00", rr_top=1.9, opp="b")])

    def test_same_order_once(self):
        self.assertEqual(len(T.once(self.frame().iloc[:2])), 1)

    def test_pair_filter_before_dedupe(self):
        d = self.frame()
        self.assertEqual(len(T.once(d[d.ladder == "H1>M15"].iloc[:1])), 1)

    def test_pullback_over_and_rr(self):
        g = T.gate(self.frame())
        self.assertEqual(len(g), 2)
        self.assertEqual(len(T.once(g)), 1)

    def test_news_fall_band_gates(self):
        for col in ("news", "fall", "band"):
            d = self.frame().assign(**{col: 1})
            self.assertEqual(len(T.gate(d)), 0)
            self.assertEqual(len(T.gate(d, **{col: None if col != "band" else False})), 2)

    def test_stop_half_atr_outside_shape(self):
        x = S.Shapes.__new__(S.Shapes)
        x.p, x.s = dict(S.P), 1
        L = bars([(1, 1.2, 0.9, 1.0)] * 6, a=0.2)
        x.L, x.H = L, L
        got = {}
        x.row = lambda method, etype, pattern, e, stop_ref, *a: got.update(stop=stop_ref - x.p["buf"] * L.a[e])
        x.shape_records = lambda *a: {}
        x.shape_row("cont", "break", 5, dict(pattern="TRI", prior="below", pts=dict(R=1), stop_ref=0.8, height=None, bottom=0.8,
                                             line=lambda i: 1.0), 0, 1, 4)
        self.assertAlmostEqual(got["stop"], 0.7)

    def test_next_bar_k28(self):
        x = S.Shapes.__new__(S.Shapes)
        x.L = bars([(1, 2, 1, 1.5), (1.5, 2, 1.4, 1.8), (1.8, 1.9, 1.0, 1.2)])
        self.assertTrue(x.cont(0))
        self.assertFalse(x.cont(1))


class ShapeRepairs(unittest.TestCase):
    def shapes(self, lows, **over):
        x = S.Shapes.__new__(S.Shapes)
        x.p = dict(S.P, **over)
        x.L = bars([(l + 0.5, l + 1, l, l + 0.5) for l in lows])
        return x

    def test_last_bottom_confirmed_2_2(self):
        x = self.shapes([5, 4, 3, 4, 5, 6])
        self.assertTrue(x.confirmed(2, 3))       # 入る足 4 = 谷の2本後
        self.assertFalse(x.confirmed(2, 2))      # 入る足 3 では右が1本だけ
        self.assertFalse(self.shapes([5, 2, 3, 4, 5, 6]).confirmed(2, 3))   # 左に低い足がある

    def test_prior_move(self):
        x = self.shapes([1, 2, 3, 4, 10, 9, 10])
        self.assertEqual(x.prior(5, 11, 9), "below")   # 型の下 9 から高さ2 より下(7未満)から来た
        y = self.shapes([20, 18, 15, 12, 10, 9, 10])
        self.assertEqual(y.prior(5, 11, 9), "above")

    def test_opposite_move_goes_to_own_class_and_low_uses_entry_bar(self):
        x = self.shapes([5, 4, 3, 2, 3, 4])
        x.s, x.H = 1, x.L
        got = {}
        x.row = lambda method, etype, pattern, e, stop_ref, top, low, *a: got.update(method=method, low=low) or {}
        x.shape_records = lambda *a: {}
        hit = dict(pattern="FLAG", prior="above", pts=dict(R=1), stop_ref=0.0, height=None, bottom=2.0, line=lambda i: 1.0)
        x.shape_row("cont", "break", 3, hit, 0, 1, 2)
        self.assertEqual(got, dict(method="cont_pull", low=3))
        x.shape_row("cont", "break", 3, dict(hit, prior="below"), 0, 1, 2)
        self.assertEqual(got["method"], "cont")

    def test_continuation_has_no_reward_rule(self):
        d = pd.DataFrame([dict(side="long", time="2023-01-02 10:00:00", entry=1.0, stop=0.9, opp="a", pull_over=0, rr_top=0.5,
                               news=0, fall=0, band=0, method="cont", ladder="H4>M15")])

        class C:
            def get(self, *a):
                return d
        self.assertEqual(len(T.pick(C(), "USDJPY", ("H4>M15",), "cont")), 1)
        self.assertNotIn("cont", T.MAIN)


class Rules(unittest.TestCase):
    def test_news_window(self):
        n = F.News("USDJPY")
        nfp = pd.Timestamp("2022-01-07 13:30")
        self.assertTrue(n.near(nfp - pd.Timedelta("60min")))
        self.assertTrue(n.near(nfp + pd.Timedelta("60min")))
        self.assertFalse(n.near(nfp + pd.Timedelta("61min")))
        self.assertFalse(F.News("EURUSD").near(pd.Timestamp("2022-01-18 02:39")))  # 日銀はユーロドルに当てない

    def test_sharp_fall(self):
        b = bars([(10, 10.5, 9.5, 10)] * 3 + [(10, 10, 6.5, 7), (7, 7.2, 6.9, 7.1)], a=1.0)
        self.assertTrue(F.sharp(b, 4, 4, 1))        # 急落の後の買いは止める
        self.assertFalse(F.sharp(b, 4, 4, -1))      # 同じ向きの売りは止めない
        self.assertTrue(F.sharp(b, 4, 4, -1, both=True))
        self.assertFalse(F.sharp(b, 4, 1, 1))

    def test_band(self):
        self.assertTrue(F.in_band("USDJPY", 1, 159.0))
        self.assertFalse(F.in_band("USDJPY", -1, 159.0))
        self.assertFalse(F.in_band("EURJPY", 1, 159.0))

    def test_wick_only_keeps_trend(self):
        up = path([90, 100, 96, 108, 104, 112], per=6)
        st, _ = D.states(bars(up + [(112, 112.1, 103, 106)], "4h"), 5)
        self.assertEqual(st[-1], 1)                 # ひげだけが押し安値を割っても上のまま

    def test_direction_m166_and_m176(self):
        b = bars(path([90, 100, 96, 108, 104, 112, 103, 106], per=6), "4h")
        st, _ = D.states(b, 5)
        self.assertEqual(st[-1], -1)                # 押し安値(104)を終値で割った
        extra = D.m176_extra(b, st, 250, 0.786)
        self.assertTrue(extra[-1])                  # 例外: 波の戻りは浅いので買いを探し続ける
        self.assertFalse(D.m176_extra(b, st, 250, 0.1)[-1])


if __name__ == "__main__":
    unittest.main()
