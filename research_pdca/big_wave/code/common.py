"""足・ATR・山と谷・ダウ。数字は全部この調査の ASSUMPTIONS.csv から読む(values.py)。
どの値も、足 i の値は足 i までのデータだけで決まる。成績は計算しない。
データは data/ohlc/fxcm_m1 の USDJPY だけ。読む時に D02 の期間で切る。"""
import hashlib
import os
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import values as V

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "data/ohlc/fxcm_m1"
PAIR = os.environ.get("BW_PAIR") or "USDJPY"      # ほかの通貨は回数を数えるだけ(所有者に確認中)
assert PAIR in ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
DIGITS = 3 if PAIR.endswith("JPY") else 5


class Params:
    def __init__(self, end=None, entry=None):
        self.entry = entry or V.entry_tf("D07")      # 入る足(所有者 M162: 5分足)。M15 は切り替え
        self.start, self.end = V.dates("D02")
        if end:
            self.end = end
        self.atr_n = V.whole("D08")
        self.k_h4 = V.whole("W01", r"左右(\d+)本")
        self.k_htf = V.whole("W03", r"左右(\d+)本")
        self.lookback = V.whole("W09", r"(\d+)本")
        self.fib_end = V.num("W11", r"([\d.]+)%") / 100


def cache_dir():
    """足のキャッシュ。値・読み方のコードが変われば別の場所になる。"""
    key = hashlib.sha1(V.PATH.read_bytes() + Path(__file__).read_bytes() + str(REPO).encode() + PAIR.encode()).hexdigest()[:10]
    return Path(os.environ.get("TRIPLE2_CACHE") or Path(tempfile.gettempdir()) / f"big_wave_{key}")


def atr(d, n):
    """ワイルダーの ATR。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    out = np.full(len(d), np.nan)
    if len(d) >= n:
        out[n - 1] = tr[:n].mean()
        for i in range(n, len(d)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def _frame(P, g, freq):
    d = pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()})
    t = d.index
    d = d.reset_index(drop=True)
    d.insert(0, "t", t.values)
    d["end"] = (t + pd.Timedelta(freq)).values
    d["atr"] = atr(d, P.atr_n)
    return d


def read_m1(year, P):
    """1年分の1分足(bid と ask の終値)。読んですぐ期間で切る。"""
    df = pd.read_csv(DATA / f"{PAIR}_m1_{year}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
    df = df[["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"]]
    df.columns = ["t", "o", "h", "l", "c"]
    df["t"] = pd.to_datetime(df["t"], format="%m/%d/%Y %H:%M:%S.%f")
    return df[(df.t >= P.start) & (df.t < P.end)].sort_values("t").reset_index(drop=True)


def _to_utc(local_shifted):
    t = pd.DatetimeIndex(local_shifted) - pd.Timedelta(hours=7)
    return t.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)


def load_bars(P):  # CORE K70
    """M1/M5/M15/H1/H4/D/W。t = 足の始まり(世界標準時)、end = 足が確定する時刻。
    日足と4時間足はニューヨーク17時で区切る。通貨の組は D01、値段は D03。"""
    cache = cache_dir() / f"bars_{str(P.end).replace(' ', '_').replace(':', '')}.pkl"
    if cache.exists():
        return with_entry(P, pd.read_pickle(cache))
    m1 = pd.concat([read_m1(y, P) for y in range(int(str(P.start)[:4]), int(str(P.end)[:4]) + 1)])
    assert len(m1) and m1.t.min() >= pd.Timestamp(P.start) and m1.t.max() < pd.Timestamp(P.end) <= pd.Timestamp("2025-07-01")
    local = m1.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    agg = lambda key: m1.groupby(key, sort=True).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    raw = {"M5": agg(m1.t.dt.floor("5min")), "H1": agg(m1.t.dt.floor("1h")),
           "H4": agg(local.dt.floor("4h")), "D": agg(local.dt.floor("1D"))}
    d = raw["D"]
    raw["W"] = d.groupby(d.index - pd.to_timedelta(d.index.weekday, unit="D")).agg({"o": "first", "h": "max", "l": "min", "c": "last"})
    dur = {"M5": "5min", "H1": "1h", "H4": "4h", "D": "1D", "W": "5D"}
    bars = {}
    for tf, d in raw.items():
        start = d.index
        if tf in ("M5", "H1"):
            t, end = start, start + pd.Timedelta(dur[tf])
        else:
            t, end = _to_utc(start), _to_utc(start + pd.Timedelta(dur[tf]))
        d = d.reset_index(drop=True)
        d.insert(0, "t", t.values)
        d["end"] = end.values
        d["atr"] = atr(d, P.atr_n)
        bars[tf] = d
    bars["M15"] = _frame(P, bars["M5"].groupby(bars["M5"].t.dt.floor("15min"), sort=True), "15min")
    bars["M1"] = _frame(P, m1.groupby("t", sort=True), "1min")
    for x in bars.values():
        for col in ("o", "h", "l", "c", "atr"):
            x[col] = x[col].astype(float)
    cache.parent.mkdir(parents=True, exist_ok=True)
    pd.to_pickle(bars, cache)
    return with_entry(P, bars)


def with_entry(P, bars):
    """E = 入る足。"""
    bars["E"] = bars[P.entry]
    return bars


def pivot_flags(h, l, k):  # CORE K16
    """(山, 谷): 位置 c が左右 k 本の端なら True。使えるのは c+k の足が確定してから。同じ高さは先の足。ヒゲの先。"""
    n = len(h)
    hi = np.ones(n, bool)
    lo = np.ones(n, bool)
    hi[:k] = lo[:k] = False
    hi[n - k:] = lo[n - k:] = False
    for j in range(1, k + 1):
        hi[j:] &= h[j:] > h[:-j]
        lo[j:] &= l[j:] < l[:-j]
        hi[:-j] &= h[:-j] >= h[j:]
        lo[:-j] &= l[:-j] <= l[j:]
    return hi, lo


def push_pivot(seq, kind, idx, price):
    """山と谷を交互にする。同じ種類が続いたら端の物を残す。変わったら True。"""
    if seq and seq[-1][0] == kind:
        better = price > seq[-1][2] if kind == "H" else price < seq[-1][2]
        if not better:
            return False
        seq[-1] = (kind, idx, price)
    else:
        seq.append((kind, idx, price))
    return True


def _last_stepped(seq, kind, sign):
    prices = [p[2] for p in seq[-24:] if p[0] == kind]
    for n in range(len(prices) - 1, 0, -1):
        if sign * (prices[n] - prices[n - 1]) > 0:
            return prices[n]
    return None


def dow_states(d, k, lowfirst=frozenset()):  # CORE K13
    """足ごとの向き(up/down/range/unknown)と、その時点の山谷の並び。押し安値(戻り高値)の終値割れで反対。
    lowfirst: 山でも谷でもある足のうち、1分足で安値が先に付いた足(谷を先に並べる)。"""
    h, l, c = d.h.values, d.l.values, d.c.values
    hi, lo = pivot_flags(h, l, k)
    seq, states, snaps = [], [], []
    override = None
    snap = ()
    for i in range(len(d)):
        j = i - k
        changed = False
        if j >= 0:
            todo = [("H", hi, h), ("L", lo, l)]
            if j in lowfirst:
                todo.reverse()
            for kind, flag, price in todo:
                if flag[j]:
                    changed |= push_pivot(seq, kind, j, price[j])
        if changed:
            snap = tuple(seq[-200:])
        highs = [p[2] for p in seq[-6:] if p[0] == "H"][-2:]
        lows = [p[2] for p in seq[-6:] if p[0] == "L"][-2:]
        if len(highs) < 2 or len(lows) < 2:
            base = "unknown"
        elif highs[1] > highs[0] and lows[1] > lows[0]:
            base = "up"
        elif highs[1] < highs[0] and lows[1] < lows[0]:
            base = "down"
        else:
            base = "range"
        if override == base:
            override = None
        cur = override or base
        if cur == "up" and i > 0:
            level = _last_stepped(seq, "L", +1)
            if level is not None and c[i] < level <= c[i - 1]:
                override = "down"
        elif cur == "down" and i > 0:
            level = _last_stepped(seq, "H", -1)
            if level is not None and c[i] > level >= c[i - 1]:
                override = "up"
        if override == base:
            override = None
        states.append(override or base)
        snaps.append(snap)
    return np.array(states), snaps


def mirror(d):
    """売りは、値段の符号を反対にして買いと同じ決まりを当てる。"""
    m = d.copy()
    m["o"], m["h"], m["l"], m["c"] = -d.o, -d.l, -d.h, -d.c
    return m
