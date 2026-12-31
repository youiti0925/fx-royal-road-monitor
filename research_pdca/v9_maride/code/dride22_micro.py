"""experiment only / alt route: one-minute behaviour just before the late entry (record only, no sums; all AI-assumed)."""
import csv
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
TABLES = ROOT / "research_pdca/v9_maride/tables"
CUT = pd.Timestamp("2024-02-01")
PIP = 0.01
MIN = pd.Timedelta("1min")
GAP = pd.Timedelta("30min")


def load(path):
    d = pd.read_csv(path, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
    d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    d.columns = ["o", "h", "l", "c"]
    return d[d.index < CUT]


M = pd.concat([load(p) for y in (2022, 2023, 2024)
               for p in sorted((ROOT / "data/ohlc/fxcm_m1").glob(f"USDJPY_m1_{y}.csv.gz"))]).sort_index()
assert M.index.is_unique and M.index.max() < CUT
F = M.resample("5min", label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()


def closed(b, length, t):
    return b.iloc[:b.index.searchsorted(t - pd.Timedelta(length), side="right")]


def gapless(index, t):
    """no step > 30 min between consecutive 1m bar opens, nor from the last bar's close to t."""
    return bool((index[1:] - index[:-1] <= GAP).all()) and t - (index[-1] + MIN) <= GAP


def window(m, t, minutes):
    """anchor = last bar closed at or before t - minutes; returns anchor + later bars, or None if incomplete."""
    i = m.index.searchsorted(t - pd.Timedelta(minutes=minutes) - MIN, side="right") - 1
    if i < 0:
        return None
    w = m.iloc[i:]
    return w if len(w) > 1 and gapless(w.index, t) else None


def ma20(t):
    f = closed(F, "5min", t)
    assert len(f) >= 20
    return f.c.iloc[-20:]


COLS = ["row", "side", "N", "source", "late_utc", "m15_move_R", "m30_move_R", "m60_move_R", "m180_move_R", "m60_range_R",
        "m60_eff", "m60_up_share", "m60_maxdd_R", "pos_in_m60", "pos_in_m240", "dist_ma5m20_R", "ma5m20_slope_R",
        "since_fav_extreme_min", "pullback_from_extreme_R", "last5m_body_R", "vol_ratio_60_240"]


def micro(r):
    t, t0 = pd.Timestamp(r.late_utc), pd.Timestamp(r.time_utc)
    assert t < CUT and t0 < t and r.side in ("BUY", "SELL")
    d = 1 if r.side == "BUY" else -1
    R = r.stop_pips_C * PIP  # NaN when blank
    assert np.isnan(R) or R > 0
    m = closed(M, "1min", t)
    last = m.c.iloc[-1]
    out = {"row": r.row, "side": r.side, "N": r.N, "source": r.source, "late_utc": r.late_utc}

    def put(name, value, digits=3):
        if not np.isnan(value):
            out[name] = round(float(value), digits) + 0.0

    w = {n: window(m, t, n) for n in (15, 30, 60, 180, 240)}
    for n in (15, 30, 60, 180):
        if w[n] is not None:
            put(f"m{n}_move_R", (last - w[n].c.iloc[0]) * d / R)

    def pos(b):
        hi, lo = b.h.max(), b.l.min()
        return ((last - lo) if d == 1 else (hi - last)) / (hi - lo) if hi > lo else np.nan

    if w[60] is not None:
        c, b = w[60].c.values, w[60].iloc[1:]
        step = np.diff(c)
        put("m60_range_R", (b.h.max() - b.l.min()) / R)
        total = np.abs(step).sum()
        put("m60_eff", abs(c[-1] - c[0]) / total if total > 0 else np.nan)
        put("m60_up_share", (np.round(step * d, 9) > 0).mean())
        x = c * d
        put("m60_maxdd_R", (np.maximum.accumulate(x) - x).max() / R)
        put("pos_in_m60", pos(b))
    if w[240] is not None:
        put("pos_in_m240", pos(w[240].iloc[1:]))
        if w[60] is not None:
            a, b = w[60].iloc[1:], w[240].iloc[1:]
            put("vol_ratio_60_240", (a.h - a.l).mean() / (b.h - b.l).mean())

    now, before = ma20(t), ma20(t - GAP)
    if gapless(m.index[m.index.searchsorted(now.index[0]):], t):
        put("dist_ma5m20_R", (last - now.mean()) * d / R)
    if gapless(m.index[m.index.searchsorted(before.index[0]):], t):
        put("ma5m20_slope_R", (now.mean() - before.mean()) * d / R)
    f = closed(F, "5min", t).iloc[-1]
    if t - (f.name + 5 * MIN) <= GAP:
        put("last5m_body_R", (f.c - f.o) * d / R)

    since = m.iloc[m.index.searchsorted(t0):]
    if len(since):
        fav = since.h if d == 1 else -since.l
        when = fav[fav == fav.max()].index[-1]
        extreme = fav.max() * d
        out["since_fav_extreme_min"] = int((t - when) / MIN)
        put("pullback_from_extreme_R", (extreme - last) * d / R)
    return out


late = []
for src in ("dride10_late", "dride11_late"):
    x = pd.read_csv(TABLES / f"{src}.csv", comment="#",
                    usecols=["row", "side", "N", "time_utc", "alive", "late_utc", "stop_pips_C"])
    late.append(x[x.alive == 1].assign(source=src))
late = pd.concat(late)
assert not late.duplicated(["row", "N"]).any()
late = late.sort_values(["row", "N"])

rows = [micro(r) for r in late.itertuples(index=False)]
NOTE = ("# experiment only / alt route / not traded / record only / ALL columns and definitions AI-assumed. One line per (row, N) with alive=1 in "
        "dride10_late.csv / dride11_late.csv (source says which). USDJPY 1m Bid bars closed at or before late_utc only; data before 2024-02-01. "
        "d: BUY +1, SELL -1. R = stop_pips_C/100 (blank stop_pips_C leaves all *_R columns blank). last close = close of the last closed 1m bar. "
        "An X-minute window = bars closed after late_utc - X min; its anchor = last bar closed at or before late_utc - X min. The window is incomplete "
        "(columns blank) if consecutive bar opens from the anchor, or last bar close to late_utc, are more than 30 min apart. "
        "m15/m30/m60/m180_move_R: (last close - anchor close) x d / R. m60_range_R: (high - low of the 60 min window) / R. "
        "m60_eff: |last close - anchor close| / sum of |close-to-close moves| (anchor onward), 0..1; blank if the sum is 0. "
        "m60_up_share: share of the window's bars whose close minus previous close has sign d (unchanged counts as not). "
        "m60_maxdd_R: largest fall against d of a close from the running best close (starting at the anchor close) / R. "
        "pos_in_m60/m240: position of last close in the window's high-low range, 1 = favourable extreme (outside window high/low impossible). "
        "5m bars: clock-aligned, completed at or before late_utc. dist_ma5m20_R: (last close - mean of last 20 5m closes) x d / R. "
        "ma5m20_slope_R: (that mean - the same mean as of late_utc - 30 min) x d / R. last5m_body_R: (close - open of last completed 5m bar) x d / R. "
        "since_fav_extreme_min: late_utc minus the open time of the 1m bar (opened in [time_utc, late_utc)) with the highest Bid high (BUY) / lowest "
        "Bid low (SELL), latest if tied; no gap rule. pullback_from_extreme_R: (that extreme - last close) x d / R. "
        "vol_ratio_60_240: mean 1m high-low of the 60 min window / that of the 240 min window. "
        "No column duplicates one in dride12_path.csv (its rng90_R/move90_R use 90 bars; its hours_since_mfe uses entry-side prices incl. late_price).")
with open(TABLES / "dride22_micro.csv", "w", newline="") as f:
    f.write(NOTE + "\n")
    wr = csv.DictWriter(f, fieldnames=COLS, restval="", lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
print("rows", len(rows), "blank_R", int(late.stop_pips_C.isna().sum()))
print("blank per column", {c: n for c in COLS if (n := sum(c not in r for r in rows))})
