"""experiment only: context columns per signal (record only, nothing filtered; all AI-assumed)."""
import csv
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
BB = ROOT / "research_pdca/bb_playbook"
CUT = pd.Timestamp("2024-02-01")
PIP = 0.01


def load(path):
    d = pd.read_csv(path, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
    d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    d.columns = ["o", "h", "l", "c"]
    return d[d.index < CUT]


def bars(m, rule):
    return m.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()


def closed(b, length, t):
    return b[b.index + pd.Timedelta(length) <= t]


main = pd.concat([load(p) for y in (2022, 2023, 2024)
                  for p in sorted((ROOT / "data/ohlc/fxcm_m1").glob(f"USDJPY_m1_{y}.csv.gz"))]).sort_index()
old = load(ROOT / "data/ohlc/fxcm_m1_old/USDJPY_m1_2021.csv.gz")
warm = pd.concat([old[old.index < main.index[0]], main]).sort_index()
H1 = bars(main, "60min")
H4 = bars(warm, "4h")
D = bars(warm, "1D")
width = 4 * H1.c.rolling(20).std(ddof=0) / PIP

sig = pd.read_csv(BB / "tables/r33_late.csv", comment="#", usecols=["row", "side", "signal_utc", "signal_price", "s4"])
sig = sig.drop_duplicates()
assert sig.row.is_unique


def context(r):
    t = pd.Timestamp(r.signal_utc)
    px, k = r.signal_price, 1 if r.side == "buy" else -1
    R = abs(px - r.s4)
    h1, h4, d = closed(H1, "60min", t), closed(H4, "4h", t), closed(D, "1D", t)
    m = main[main.index + pd.Timedelta("1min") <= t]

    w = width.loc[h1.index]
    now, prev = w.iloc[-1], w.iloc[-241:-1]
    assert len(prev) == 240 and prev.notna().all()
    med = prev.median()
    squeeze = 0
    for v in w.values[::-1]:
        if not v < med:
            break
        squeeze += 1

    recent = m[m.index >= t - pd.Timedelta("241h")]
    out = recent[(recent.h > px + 0.5 * R) | (recent.l < px - 0.5 * R)]
    flat = 240.0 if out.empty else min(240.0, (t - out.index[-1] - pd.Timedelta("1min")).total_seconds() / 3600)

    def slope(b, n, lag):
        s = b.c.rolling(n).mean()
        assert not np.isnan(s.iloc[-1 - lag])
        return int(np.sign(round(s.iloc[-1] - s.iloc[-1 - lag], 9))) * k

    def run(hours):
        c = m.c[m.index + pd.Timedelta("1min") <= t - pd.Timedelta(hours=hours)].iloc[-1]
        return (px - c) * k / R

    pc = d.c.shift(1)
    tr = pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1)
    return {
        "row": r.row, "side": r.side, "signal_utc": r.signal_utc, "R_pips": round(R / PIP, 1),
        "bw60": round(now, 1), "bw60_pct": round((prev <= now).mean(), 3), "squeeze_h": squeeze,
        "flat_h": round(flat, 2),
        "d_slope20": slope(d, 20, 5), "h4_slope20": slope(h4, 20, 5), "h1_slope75": slope(h1, 75, 10),
        "d_pos": round(k * (px - d.c.iloc[-20:].mean()) / R, 3),
        "h4_pos": round(k * (px - h4.c.iloc[-20:].mean()) / R, 3),
        "dist_20d_hi_R": round(abs(d.h.iloc[-20:].max() - px) / R, 3),
        "dist_20d_lo_R": round(abs(px - d.l.iloc[-20:].min()) / R, 3),
        "run24_R": round(run(24), 3), "run72_R": round(run(72), 3),
        "hour_utc": t.hour, "weekday": t.weekday(), "atr14d_pips": round(tr.iloc[-14:].mean() / PIP, 1),
    }


rows = [context(r) for r in sig.itertuples(index=False)]
NOTE = ("# experiment only / not traded / record only / ALL columns and definitions AI-assumed. Bid bars closed at or before signal_utc, UTC clock "
        "(daily bars include short Sunday bars). row,side,signal_utc: signal id from r33_late. R_pips: |signal_price-s4| in pips. "
        "bw60: 60-min SMA20 +-2sigma (population) band width, pips. bw60_pct: share of the previous 240 closed 60-min widths <= bw60. "
        "squeeze_h: consecutive closed 60-min bars, back from the last, with width below the median of those 240. "
        "flat_h: clock hours (weekends included) since a 1-min bar went outside signal_price+-0.5R, cap 240. "
        "d_slope20/h4_slope20: sign of SMA20 change over 5 daily/4h bars x trade direction. h1_slope75: same, 60-min SMA75 over 10 bars. "
        "d_pos/h4_pos: (signal_price - daily/4h SMA20)/R x direction. dist_20d_hi_R/lo_R: absolute distance to highest high / lowest low "
        "of previous 20 daily bars, in R. run24_R/run72_R: (signal_price - last 1-min close at or before 24/72 h earlier) x direction / R. "
        "hour_utc; weekday 0=Monday (of signal_utc). atr14d_pips: simple mean true range of last 14 daily bars.")
with open(BB / "tables/r38_context.csv", "w", newline="") as f:
    f.write(NOTE + "\n")
    wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
beyond_hi = sum(D[D.index + pd.Timedelta("1D") <= pd.Timestamp(r.signal_utc)].h.iloc[-20:].max() < r.signal_price for r in sig.itertuples())
beyond_lo = sum(D[D.index + pd.Timedelta("1D") <= pd.Timestamp(r.signal_utc)].l.iloc[-20:].min() > r.signal_price for r in sig.itertuples())
print("rows", len(rows), "first", sig.signal_utc.min(), "beyond_hi", beyond_hi, "beyond_lo", beyond_lo,
      "sunday_daily", int((D.index.weekday == 6).sum()), "daily", len(D))
