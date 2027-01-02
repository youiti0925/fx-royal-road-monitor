"""値段・足・向き。data/ohlc/fxcm_m1 の 2022-01-01 から 2025-07-01 の前だけを読む(読んですぐ日付で切る)。
fxcm_m1_holdout と fxcm_m1_old は開かない。cut を渡すと、その時刻より前の1分足だけで作る(打ち切り試験)。
m1 を渡すと、ファイルの代わりにその1分足で作る(後ろを作り物にする試験)。成績は計算しない。"""
import os
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
REPO = STUDY.parents[1]
DATA = REPO / "data/ohlc/fxcm_m1"
FIRST, LIMIT = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-07-01")
COUNT_FROM = pd.Timestamp("2022-01-07")          # 最初の1週間は助走(AI)
OTHERS = ("EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
NOTE_OTHER = "所有者に確認中(ほかの通貨を見てよいか)"


def pip_size(pair):
    return 0.01 if pair.endswith("JPY") else 0.0001


def read_m1(pair="USDJPY", cut=None):
    end = LIMIT if cut is None else min(LIMIT, pd.Timestamp(cut))
    cols = ["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose", "AskClose"]
    parts = []
    for y in range(FIRST.year, 2026):
        d = pd.read_csv(DATA / f"{pair}_m1_{y}.csv.gz", usecols=cols)
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= FIRST) & (d.t < end)])
    m = pd.concat(parts).sort_values("t").reset_index(drop=True)
    m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))
    return m[["t", "o", "h", "l", "c", "ac"]]


def atr(h, l, c, n=14):
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().values      # Wilder


class Bars:
    def __init__(self, t, end, o, h, l, c, a=None):
        self.t, self.end, self.o, self.h, self.l, self.c = t, end, o, h, l, c
        self.a = atr(h, l, c) if a is None else a


def mirror(b, s):
    """s=-1 は上下を逆にする(売りを買いと同じ式で扱う)。"""
    return b if s > 0 else Bars(b.t, b.end, -b.o, -b.l, -b.h, -b.c, b.a)


def _ny_to_utc(shifted):
    x = pd.DatetimeIndex(shifted) - pd.Timedelta(hours=7)
    return x.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)


def make(m1, tf):
    """4時間足・日足・週足はニューヨーク17時区切り(AI)。"""
    if tf == "M1":
        key, dur = m1.t, pd.Timedelta("1min")
    elif tf in ("H4", "D", "W"):
        ny = m1.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
        if tf == "W":
            key, dur = ny.dt.floor("1D") - pd.to_timedelta(ny.dt.weekday, unit="D"), pd.Timedelta("5D")
        else:
            dur = pd.Timedelta("4h" if tf == "H4" else "1D")
            key = ny.dt.floor(dur)
    else:
        freq = dict(M5="5min", M15="15min", H1="1h")[tf]
        key, dur = m1.t.dt.floor(freq), pd.Timedelta(freq)
    g = m1.groupby(key, sort=True).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    if tf in ("H4", "D", "W"):
        t, end = _ny_to_utc(g.index), _ny_to_utc(g.index + dur)
    else:
        t, end = pd.DatetimeIndex(g.index), pd.DatetimeIndex(g.index) + dur
    return Bars(t.values.astype("datetime64[ns]"), end.values.astype("datetime64[ns]"),
                *(g[x].values.astype(float) for x in "ohlc"))


def pivots(h, l, k):
    """(山の位置, 谷の位置)。位置 c の山谷は c+k の足が閉じてから使う。同じ高さは先の足。"""
    n = len(h)
    hi, lo = np.ones(n, bool), np.ones(n, bool)
    hi[:k] = lo[:k] = False
    hi[n - k:] = lo[n - k:] = False
    for j in range(1, k + 1):
        hi[j:] &= h[j:] > h[:-j]
        lo[j:] &= l[j:] < l[:-j]
        hi[:-j] &= h[:-j] >= h[j:]
        lo[:-j] &= l[:-j] <= l[j:]
    return np.nonzero(hi)[0], np.nonzero(lo)[0]


def states(b, k):  # CORE K14, K15
    """向き: 押し安値(戻り高値)を終値で割るまで同じ(所有者 M166、スライド6)。
    戻り値: (向き +1/-1/0, 向きが変わった足)。"""
    ph, pl = pivots(b.h, b.l, k)
    n = len(b.c)
    out, since = np.zeros(n, int), np.zeros(n, int)
    st, ext, flip, nh, nl = 0, 0, 0, 0, 0
    for i in range(n):
        while nh < len(ph) and ph[nh] + k <= i:
            nh += 1
        while nl < len(pl) and pl[nl] + k <= i:
            nl += 1
        if st == 0:
            if nh and b.c[i] > b.h[ph[nh - 1]]:
                st, ext, flip = 1, i, i
            elif nl and b.c[i] < b.l[pl[nl - 1]]:
                st, ext, flip = -1, i, i
        elif st == 1:
            if b.h[i] > b.h[ext]:
                ext = i
            x = np.searchsorted(pl[:nl], ext) - 1
            if x >= 0 and b.c[i] < b.l[pl[x]]:
                st, ext, flip = -1, ext + int(np.argmin(b.l[ext:i + 1])), i
        else:
            if b.l[i] < b.l[ext]:
                ext = i
            x = np.searchsorted(ph[:nh], ext) - 1
            if x >= 0 and b.c[i] > b.h[ph[x]]:
                st, ext, flip = 1, ext + int(np.argmax(b.h[ext:i + 1])), i
        out[i], since[i] = st, flip
    return out, since


def m176_extra(b, st, wave, limit):
    """M176「買いを探す」の切り替え用(s の向きに直した足と向き)。上向きが終値で下向きに変わった後も、
    波の戻りが limit(78.6%。資料では損切りの場所。「波の終わり」と読んだのは AI)以内で、高値を超えていない間は True。"""
    n = len(b.c)
    out = np.zeros(n, bool)
    alive = False
    peak = start = 0.0
    for i in range(1, n):
        if st[i] == 1:
            alive = False
            continue
        if st[i - 1] == 1:  # この足で向きが変わった。直前の上げの高値と、その前 wave 本の一番安い値
            j = i - 1
            while j > 0 and st[j - 1] == 1:
                j -= 1
            p = j + int(np.argmax(b.h[j:i + 1]))
            peak = b.h[p]
            start = b.l[max(0, p - wave + 1):p + 1].min()
            alive = peak > start
        if alive:
            if b.h[i] > peak or (peak - b.l[i]) / (peak - start) > limit:
                alive = False
        out[i] = alive
    return out


class Market:
    """1通貨の足。足と向きは一度だけ作る。"""

    def __init__(self, pair="USDJPY", cut=None, m1=None):
        self.pair = pair
        self.m1 = read_m1(pair, cut) if m1 is None else m1
        self.m1t = self.m1.t.values.astype("datetime64[ns]")
        self.m1h, self.m1l = self.m1.h.values, self.m1.l.values
        self.spread = self.m1.ac.values - self.m1.c.values
        self._bars, self._st = {}, {}

    def bars(self, tf):
        if tf not in self._bars:
            self._bars[tf] = make(self.m1, tf)
        return self._bars[tf]

    def state(self, tf, k):
        if (tf, k) not in self._st:
            self._st[tf, k] = states(self.bars(tf), k)
        return self._st[tf, k]

    def span(self):
        """数える期間の (平日の日数, 週の数)。データのある日だけ。"""
        d = pd.DatetimeIndex(self.bars("M15").t)
        d = d[d >= COUNT_FROM]
        ny = d.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
        day = pd.Series(ny.floor("1D")).drop_duplicates()
        day = day[day.dt.weekday < 5]
        return len(day), int((day - pd.to_timedelta(day.dt.weekday, unit="D")).nunique())

    def low_minute(self, b, i, s):
        """足 i の中で底(売りは天井)を付けた1分足の時刻。足の組と方法をまたいで同じ機会を1つにする。"""
        x, y = np.searchsorted(self.m1t, [b.t[i], b.end[i]])
        k = np.argmin(self.m1l[x:y]) if s > 0 else np.argmax(self.m1h[x:y])
        return pd.Timestamp(self.m1t[x + int(k)])

    def spread_at(self, end):
        """判断の時の直前の1分足の 売値-買値 の差(終値)。データに入っている値だけ。"""
        x = int(np.searchsorted(self.m1t, end)) - 1
        return float(self.spread[x])
