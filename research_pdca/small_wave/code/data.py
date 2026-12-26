"""値段の読み込み。data/ohlc/fxcm_m1 の USDJPY だけを、A02 の期間(2022-01-01 から 2025-07-01 の前)で読んですぐ切る。
fxcm_m1_holdout と fxcm_m1_old は開かない。SW_CUT があれば、その時刻より前の1分足だけ(打ち切り試験)。"""
import hashlib
import json
import os
import pickle
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import arith
import values as V

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
REPO = HERE.parents[2]
DATA = REPO / "data/ohlc/fxcm_m1"
LIMIT = pd.Timestamp("2025-07-01")          # これより後はこの調査では開かない
FIRST = pd.Timestamp("2022-01-01")
CUT = os.environ.get("SW_CUT") or None
PAIR = os.environ.get("SW_PAIR") or "USDJPY"        # ほかの通貨は回数を数えるだけ(所有者に確認中)。report.py は付けると止まる
assert PAIR in ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
JPY = PAIR.endswith("JPY")
PIP = 0.01 if JPY else 0.0001               # 1pip
DIGITS = 3 if JPY else 5                    # 行に書く値段の桁
TFS = ("M1", "M5", "M15", "M30", "H1", "H4", "D", "W")


def period():
    start, end = (pd.Timestamp(x) for x in V.text("A02").split(","))
    assert FIRST <= start and end <= LIMIT, "A02 の期間が許された範囲の外"
    if CUT:
        end = min(end, pd.Timestamp(CUT))
    return start, end


def cache_dir(*extra):
    """足・候補のキャッシュ。期間・区切り・ATR・コード・値が違えば別の場所。"""
    start, end = period()
    key = hashlib.sha1("|".join([str(start), str(end), V.text("A05"), V.text("A07"), V.text("A08"), str(REPO),
                                 (HERE / "data.py").read_text(encoding="utf-8"), PAIR, *extra]).encode()).hexdigest()[:12]
    base = Path(os.environ.get("SW_CACHE") or Path(tempfile.gettempdir()) / "small_wave_cache")
    d = base / key
    d.mkdir(parents=True, exist_ok=True)
    return d


def _read(columns):
    start, end = period()
    parts = []
    for year in range(start.year, end.year + 1):
        path = DATA / f"{PAIR}_m1_{year}.csv.gz"
        d = pd.read_csv(path, usecols=["DateTime", *columns])[["DateTime", *columns]]
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= start) & (d.t < end)].sort_values("t"))
    return pd.concat(parts).reset_index(drop=True)


def atr(d):
    """ATR(A07 本)。A08 = wilder / simple。"""
    n = V.whole("A07")
    h, l, c = d.h.values, d.l.values, d.c.values
    pc = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    if V.text("A08") == "simple":
        return pd.Series(tr).rolling(n).mean().values
    out = np.full(len(d), np.nan)
    if len(d) >= n:
        out[n - 1] = tr[:n].mean()
        for i in range(n, len(d)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def _agg(d, key):
    g = d.groupby(key, sort=True)
    return pd.DataFrame({"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()})


def _to_utc(local_shifted):
    t = pd.DatetimeIndex(local_shifted) - pd.Timedelta(hours=7)
    return t.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)


def _finish(d, t, end):
    d = d.reset_index(drop=True)
    d.insert(0, "t", t.values)
    d["end"] = end.values
    for x in "ohlc":
        d[x] = d[x].astype(float)
    d["atr"] = atr(d)
    return d


def build_bars():
    """M1..W。t = 足の始まり、end = 足が確定する時刻(どちらも世界標準時)。FXCM の時刻は世界標準時とみなす(A04)。"""
    m1 = _read(["BidOpen", "BidHigh", "BidLow", "BidClose"])
    m1 = m1.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))
    ny = V.text("A05") == "ny17"
    local = m1.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7) if ny else m1.t
    out = {}
    g = _agg(m1, m1.t)
    out["M1"] = _finish(g, g.index, g.index + pd.Timedelta("1min"))
    for tf, freq in (("M5", "5min"), ("H1", "1h")):
        g = _agg(m1, m1.t.dt.floor(freq))
        out[tf] = _finish(g, g.index, g.index + pd.Timedelta(freq))
    m5 = out["M5"]
    for tf, freq in (("M15", "15min"), ("M30", "30min")):
        g = _agg(m5, m5.t.dt.floor(freq))
        out[tf] = _finish(g, g.index, g.index + pd.Timedelta(freq))
    h4 = _agg(m1, local.dt.floor("4h"))                  # A05: ニューヨーク17時から4時間ごと
    day = _agg(m1, local.dt.floor("1D"))
    week = day.groupby(day.index - pd.to_timedelta(day.index.weekday, unit="D")).agg({"o": "first", "h": "max", "l": "min", "c": "last"})
    for tf, g, dur in (("H4", h4, "4h"), ("D", day, "1D"), ("W", week, "5D")):
        s = g.index
        t, end = (_to_utc(s), _to_utc(s + pd.Timedelta(dur))) if ny else (s, s + pd.Timedelta(dur))
        out[tf] = _finish(g, pd.DatetimeIndex(t), pd.DatetimeIndex(end))
    return out


def load_bars():
    f = cache_dir() / "bars.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    bars = build_bars()
    start, end = period()
    assert bars["M1"].t.min() >= start and bars["M1"].t.max() < end
    tmp = f.with_suffix(f".{os.getpid()}")
    tmp.write_bytes(pickle.dumps(bars))
    tmp.replace(f)
    return bars


def spread_table():
    """(1分足の始まりの時刻, 売値と買値の差 pips)。"""
    d = _read(["BidClose", "AskClose"])
    return d.t.values, ((d.AskClose - d.BidClose) / PIP).values


def calendar():
    """A40 の指標の発表時刻(世界標準時)。表は data/calendar.csv。表が調べる期間をおおっていなければ止まる(A101)。
    日付だけで時刻の無い CPI は A102 の時刻(ニューヨーク)とみなす。ほかの指標に時刻が無ければ止まる。"""
    cal = pd.read_csv(STUDY / "data/calendar.csv", encoding="utf-8-sig", keep_default_na=False)
    cal = cal[cal.event.isin(V.words("A40"))]
    blank = cal.time_utc == ""
    assert set(cal[blank].event) <= {"CPI"}, "時刻の無い指標がある"
    when = pd.to_datetime(cal.date_utc + " " + cal.time_utc.where(~blank, "00:00"))
    ny = pd.to_datetime(cal.date_utc[blank] + " " + V.text("A102")).dt.tz_localize("America/New_York").dt.tz_convert("UTC").dt.tz_localize(None)
    when[blank] = ny
    start, end = period()
    if not CUT:                                                  # 打ち切り試験の時は、切る前の期間で確かめてある
        gaps = {k: int(d) for k, d in (x.split(":") for x in V.text("A103").split(","))}
        arith.check_calendar(list(zip(cal.event, when.values)), V.words("A40"), start, end, V.text("A101").split(","), gaps)
    return np.sort(when.values)
