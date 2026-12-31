"""experiment only / Bollinger route (観測専用 / READY通知不可 / 売買未使用; AI-assumed): r46, dride19 context columns at the late entry time (record only)."""
import csv
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
TABLES = ROOT / "research_pdca/bb_playbook/tables"
CUT = pd.Timestamp("2024-02-01")
PIP = 0.01
MIN = pd.Timedelta("1min")


def load(path):
    d = pd.read_csv(path, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
    d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    d.columns = ["o", "h", "l", "c"]
    return d[d.index < CUT]


def bars(m, rule):
    return m.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()


def closed(b, length, t):
    return b.iloc[:b.index.searchsorted(t - pd.Timedelta(length), side="right")]


main = pd.concat([load(p) for y in (2022, 2023, 2024)
                  for p in sorted((ROOT / "data/ohlc/fxcm_m1").glob(f"USDJPY_m1_{y}*.csv.gz"))]).sort_index()
old = load(ROOT / "data/ohlc/fxcm_m1_old/USDJPY_m1_2021.csv.gz")
warm = pd.concat([old[old.index < main.index[0]], main]).sort_index()
H1 = bars(main, "60min")
H4 = bars(warm, "4h")
D = bars(warm, "1D")
width = 4 * H1.c.rolling(20).std(ddof=0) / PIP

COLS = ["row", "side", "N", "source", "late_utc", "late_price", "R_pips", "bw60", "bw60_pct", "squeeze_h", "flat_h",
        "d_slope20", "h4_slope20", "h1_slope75", "d_pos", "h4_pos", "dist_20d_hi_R", "dist_20d_lo_R",
        "run24_R", "run72_R", "hour_utc", "weekday", "atr14d_pips", "d_atr", "h4_atr", "bb60_pos", "stop_per_range24", "pos_in_range24"]


def context(r):
    t = pd.Timestamp(r.late_utc)
    assert t < CUT and r.side.upper() in ("BUY", "SELL")
    px, k = r.late_price, 1 if r.side.upper() == "BUY" else -1
    R = r.stop_pips_A * PIP  # NaN when stop_pips_A is blank
    h1, h4, d = closed(H1, "60min", t), closed(H4, "4h", t), closed(D, "1D", t)
    m = closed(main, "1min", t)

    w = width.iloc[:len(h1)]
    now, prev = w.iloc[-1], w.iloc[-241:-1]
    assert len(prev) == 240 and prev.notna().all()
    med = prev.median()
    squeeze = 0
    for v in w.values[::-1]:
        if not v < med:
            break
        squeeze += 1

    def slope(b, n, lag):
        s = b.c.iloc[-(n + lag):].rolling(n).mean()
        assert not np.isnan(s.iloc[-1 - lag])
        return int(np.sign(round(s.iloc[-1] - s.iloc[-1 - lag], 9))) * k

    def sma20(b):
        assert len(b) >= 20
        return b.c.iloc[-20:].mean()

    tail = d.iloc[-15:]
    pc = tail.c.shift(1)
    tr = pd.concat([tail.h - tail.l, (tail.h - pc).abs(), (tail.l - pc).abs()], axis=1).max(axis=1)
    atr = tr.iloc[-14:].mean()
    last20 = h1.c.iloc[-20:]

    out = {
        "row": r.row, "side": r.side, "N": r.N, "source": r.source, "late_utc": r.late_utc, "late_price": px,
        "bw60": round(now, 1), "bw60_pct": round((prev <= now).mean(), 3), "squeeze_h": squeeze,
        "d_slope20": slope(d, 20, 5), "h4_slope20": slope(h4, 20, 5), "h1_slope75": slope(h1, 75, 10),
        "hour_utc": t.hour, "weekday": t.weekday(), "atr14d_pips": round(atr / PIP, 1),
        "d_atr": round(k * (px - sma20(d)) / atr, 3), "h4_atr": round(k * (px - sma20(h4)) / atr, 3),
        "bb60_pos": round(k * (px - last20.mean()) / last20.std(ddof=0), 3),
    }
    day = m.iloc[-1440:]
    assert len(day) == 1440
    hi, lo = day.h.max(), day.l.min()
    out["pos_in_range24"] = round(((px - lo) if k == 1 else (hi - px)) / (hi - lo), 3)
    if not np.isnan(R):
        assert R > 0
        out["stop_per_range24"] = round(R / (hi - lo), 3)
        recent = m.iloc[m.index.searchsorted(t - pd.Timedelta("241h")):]
        beyond = recent[(recent.h > px + 0.5 * R) | (recent.l < px - 0.5 * R)]
        flat = 240.0 if beyond.empty else min(240.0, (t - beyond.index[-1] - MIN).total_seconds() / 3600)

        def run(hours):
            c = closed(main, "1min", t - pd.Timedelta(hours=hours)).c.iloc[-1]
            return (px - c) * k / R

        out.update({
            "R_pips": round(R / PIP, 1), "flat_h": round(flat, 2),
            "d_pos": round(k * (px - sma20(d)) / R, 3), "h4_pos": round(k * (px - sma20(h4)) / R, 3),
            "dist_20d_hi_R": round(abs(d.h.iloc[-20:].max() - px) / R, 3),
            "dist_20d_lo_R": round(abs(px - d.l.iloc[-20:].min()) / R, 3),
            "run24_R": round(run(24), 3), "run72_R": round(run(72), 3),
        })
    return out


late = []
for src in ("r33_late", "r35_late"):
    x = pd.read_csv(TABLES / f"{src}.csv", comment="#",
                    usecols=["row", "side", "N", "alive", "late_utc", "late_price", "stop_pips_A"])
    late.append(x[x.alive == 1].assign(source=src))
late = pd.concat(late)
assert not late.duplicated(["row", "N"]).any()
late = late.sort_values(["row", "N"])

rows = [context(r) for r in late.itertuples(index=False)]
NOTE = ("# experiment only / alt route / not traded / record only / ALL columns and definitions AI-assumed. One line per (row, N) with alive=1 in "
        "r33_late.csv / r35_late.csv (source says which). Reference time = late_utc, reference price = late_price (BUY Ask, SELL Bid); main data fxcm_m1 2022-2024, rows >= 2024-02-01 discarded at load; "
        "Bid bars closed at or before late_utc, UTC clock (daily bars include short Sunday bars; 2021 file used only to warm up daily/4h bars). "
        "direction: BUY +1, SELL -1. R_pips = stop_pips_A; blank stop_pips_A leaves R_pips, flat_h, d_pos, h4_pos, dist_20d_*, run24_R, run72_R blank. "
        "bw60: 60-min SMA20 +-2sigma (population) band width, pips. bw60_pct: share of the previous 240 closed 60-min widths <= bw60. "
        "squeeze_h: consecutive closed 60-min bars, back from the last, with width below the median of those 240. "
        "flat_h: clock hours (weekends included) since a 1-min bar went outside late_price+-0.5R, cap 240. "
        "d_slope20/h4_slope20: sign of SMA20 change over 5 daily/4h bars x direction. h1_slope75: same, 60-min SMA75 over 10 bars. "
        "d_pos/h4_pos: (late_price - daily/4h SMA20)/R x direction. dist_20d_hi_R/lo_R: absolute distance to highest high / lowest low "
        "of previous 20 daily bars, in R. run24_R/run72_R: (late_price - last 1-min close at or before 24/72 h earlier) x direction / R. "
        "hour_utc; weekday 0=Monday (of late_utc). atr14d_pips: simple mean true range of last 14 daily bars. "
        "d_atr/h4_atr: (late_price - daily/4h SMA20) x direction / that 14-day ATR. "
        "bb60_pos: (late_price - mean of last 20 closed 60-min closes) x direction / their population standard deviation. "
        "stop_per_range24: (stop_pips_A/100) / (max high - min low) of the last 1440 one-minute Bid bars closed at or before late_utc "
        "(bars, not clock hours). pos_in_range24: (late_price - low)/(high - low) for BUY, (high - late_price)/(high - low) for SELL, "
        "same bars; may fall outside 0..1.")
with open(TABLES / "r46_context_late.csv", "w", newline="") as f:
    f.write(NOTE + "\n")
    wr = csv.DictWriter(f, fieldnames=COLS, restval="", lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
print("rows", len(rows), "by source", late.source.value_counts().to_dict(), "blank_R", int(late.stop_pips_A.isna().sum()),
      "N", sorted(late.N.unique().tolist()))
