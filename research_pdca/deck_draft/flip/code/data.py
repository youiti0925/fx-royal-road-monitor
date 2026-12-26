"""値段の読み込み。data/ohlc/fxcm_m1 だけ。2022-01-01 から 2025-07-01 の前を、読んですぐ日付で切る。
fxcm_m1_holdout と fxcm_m1_old は開かない。作り方は research_pdca/small_wave/code/data.py(HEAD)と同じ。
cut を渡すと、その時刻より前の1分足だけで作る(打ち切り試験)。"""
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[4]
DATA = REPO / "data/ohlc/fxcm_m1"
FIRST, LIMIT = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-07-01")
PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
FREQ = {"M1": "1min", "M5": "5min", "M15": "15min", "H1": "1h"}


def read_m1(pair, cut=None):
    end = LIMIT if cut is None else min(LIMIT, pd.Timestamp(cut))
    parts = []
    for year in range(FIRST.year, 2026):
        cols = ["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"]
        d = pd.read_csv(DATA / f"{pair}_m1_{year}.csv.gz", usecols=cols)[cols]
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= FIRST) & (d.t < end)].sort_values("t"))
    m = pd.concat(parts).reset_index(drop=True)
    return m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))


def atr(d, n=14):
    h, l, c = d.h.values, d.l.values, d.c.values
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    out = np.full(len(d), np.nan)
    if len(d) >= n:
        out[n - 1] = tr[:n].mean()
        for i in range(n, len(d)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def _agg(d, key):
    g = d.groupby(key, sort=True)
    return pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()})


def _to_utc(shifted):
    t = pd.DatetimeIndex(shifted) - pd.Timedelta(hours=7)
    return t.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)


def _finish(g, t, end):
    d = g.reset_index(drop=True)
    d.insert(0, "t", t.values)
    d["end"] = end.values
    d["atr"] = atr(d)
    return d


def build(pair, tfs, cut=None):
    """{足: 表}。t = 足の始まり、end = 足が確定する時刻(世界標準時)。4時間足と日足はニューヨーク17時区切り。"""
    m1 = read_m1(pair, cut)
    local = m1.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    out = {}
    for tf in tfs:
        if tf in FREQ:
            key = m1.t if tf == "M1" else m1.t.dt.floor(FREQ[tf])
            g = _agg(m1, key)
            out[tf] = _finish(g, g.index, g.index + pd.Timedelta(FREQ[tf]))
        else:
            dur = "4h" if tf == "H4" else "1D"
            g = _agg(m1, local.dt.floor(dur))
            out[tf] = _finish(g, _to_utc(g.index), _to_utc(g.index + pd.Timedelta(dur)))
    days = local.dt.floor("1D")
    out["days"] = int(days[days.dt.weekday < 5].nunique())
    out["weeks"] = int((days - pd.to_timedelta(days.dt.weekday, unit="D")).nunique())
    out["M1"] = out.get("M1", m1)
    return out
