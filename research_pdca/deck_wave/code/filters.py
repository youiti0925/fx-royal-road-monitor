"""資料で決まる「入らない」3つと、記録だけの足の形。判断の時までの値だけ(発表の予定は前から決まっている)。成績は計算しない。"""
import numpy as np
import pandas as pd

from data import STUDY

# 数字の根拠は ../ASSUMPTIONS.csv
NEWS_MIN = 60              # CORE K03(所有者は未決 K04)
FALL_ATR = 3.0             # doctrine「ATR×3以上の急落/急騰検出」
FALL_BARS = 4              # 入る足の直近何本(AI)
FALL_HBARS = 6             # 上の足の直近何本(AI)
BAND = (158.0, 162.0)      # CORE K05
CAL_TYPES = dict(USD=("FOMC", "CPI", "PCE", "NFP", "GDP"), JPY=("BOJ",), EUR=("ECB",), GBP=("BOE",), AUD=())


def calendar(path=STUDY / "data/calendar.csv"):
    """時刻つきの発表(UTC)と、時刻が確かめられていない日。"""
    c = pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False)
    timed = c[c.time_utc != ""]
    when = pd.to_datetime(timed.date_utc + " " + timed.time_utc)
    return {e: np.sort(when[timed.event == e].values.astype("datetime64[ns]")) for e in timed.event.unique()}, \
        {r.date_utc: r.event for r in c[c.time_utc == ""].itertuples()}


class News:
    def __init__(self, pair):
        times, self.untimed = calendar()
        names = CAL_TYPES[pair[:3]] + CAL_TYPES[pair[3:]]
        self.t = np.sort(np.concatenate([times[n] for n in names if n in times] or [np.array([], "datetime64[ns]")]))

    def near(self, when, minutes=NEWS_MIN):  # CORE K03
        """前後 minutes 分以内に、この通貨の組の発表・会合があるか。"""
        w = np.datetime64(pd.Timestamp(when), "ns")
        d = np.timedelta64(int(minutes), "m")
        i = int(np.searchsorted(self.t, w - d))
        return bool(i < len(self.t) and self.t[i] <= w + d)

    def untimed_day(self, when):
        return str(pd.Timestamp(when).date()) in self.untimed


def sharp(b, i, n, s, mult=FALL_ATR, both=False):  # CORE K06
    """足 i を含む直近 n 本に、入る向き s と逆の向きの値幅 ATR×mult 以上の足があるか(both=True は向きを問わない)。
    ATR はその足の1本前。b はそのままの向きの足。"""
    a = max(1, i - n + 1)
    if i < a:
        return False
    big = (b.h[a:i + 1] - b.l[a:i + 1]) >= mult * b.a[a - 1:i]
    if not both:
        big &= s * (b.c[a:i + 1] - b.o[a:i + 1]) < 0
    return bool(big.any())


def in_band(pair, side, price):  # CORE K05
    """158〜162円では円売り(ドル円などの円の組の買い)をしない。要人発言の語は集めていない。"""
    return bool(pair == "USDJPY" and side > 0 and BAND[0] <= price <= BAND[1])


def candle(L, i):  # CORE K41, K42
    """反転を認める足(買いの向きに直した足)。ひげの比は AI の仮定。はらみ足は迷いの形なので数えない(AI)。"""
    o, h, l, c = L.o[i], L.h[i], L.l[i], L.c[i]
    body = c - o
    if not body > 0:
        return ""
    up, dn = h - c, o - l
    if dn >= 2 * body and up <= body:
        return "ピンバー"
    if L.c[i - 1] < L.o[i - 1] and c >= L.o[i - 1] and o <= L.c[i - 1]:
        return "包み足"
    if body >= 1.0 * L.a[i - 1] and up <= body:
        return "大陽線"
    return ""
