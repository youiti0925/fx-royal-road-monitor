"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride29_stops.csv の全場面に、入る時点までに出来上がった足だけで ○× 用の列を付ける。記録だけ。絞らない・合計しない。結果は読まない。
  python3 -B research_pdca/v9_maride/code/dride34_columns.py"""
import glob
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
TAB = ROOT / "research_pdca/v9_maride/tables"
END = pd.Timestamp("2024-02-01")
H1, H4 = pd.Timedelta("1h"), pd.Timedelta("4h")
COLS = ["h4_side_pips", "h4_slope_pips", "h4_last3", "h4_range20_pips", "h4_pos20",
        "m60_band_pips", "stop_over_band", "m60_sma_slope_abs_pips"]
NOTE = ("# EXPERIMENT ONLY / AI-assumed (観測専用, 売買未使用). Records only, no filtering. rows = dride29_stops.csv. FXCM Bid 1m, "
        "<2024-02-01. Clock-aligned 4h (00/04/..UTC) and 60m bars; only bars with label+length<=late_utc. sg=+1 BUY/-1 SELL, "
        "price=late_price, pips=*100. h4_side=sg*(price-SMA20 of 4h closes); h4_slope=sg*(SMA20 now-SMA20 5 bars earlier); "
        "h4_last3=of last 3 4h bars, number with sg*(close-previous close)>0; h4_range20=max High-min Low of last 20 4h bars; "
        "h4_pos20 BUY (price-low)/(high-low), SELL (high-price)/(high-low), not clipped; m60_band=upper-lower of 60m Bollinger(20, "
        "2 sigma, population sd ddof=0); stop_over_band=stop_pips_orig/m60_band_pips(unrounded); m60_sma_slope_abs="
        "|SMA20(60m) now-SMA20 5 bars earlier|. Blank = not enough bars.")


def load():
    parts = []
    for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
        d = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.index < END])
    m1 = pd.concat(parts).sort_index()
    m1 = m1[~m1.index.duplicated()]
    return m1.set_axis(["o", "h", "l", "c"], axis=1)


def bars(m1, rule):
    b = m1.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    b["sma"] = b.c.rolling(20).mean()
    sd = b.c.rolling(20).std(ddof=0)
    b["up"], b["dn"] = b.sma + 2 * sd, b.sma - 2 * sd
    return b


def scenes():
    return pd.read_csv(TAB / "dride29_stops.csv", comment="#", parse_dates=["late_utc"])


def columns(q, b4, b60):
    t, e, sg = q.late_utc, q.late_price, 1 if q.side == "BUY" else -1
    f, h = b4[b4.index + H4 <= t], b60[b60.index + H1 <= t]
    v = dict.fromkeys(COLS)
    if len(f) >= 20:
        v["h4_side_pips"] = round(sg * (e - f.sma.iloc[-1]) * 100, 1) + 0.0
        w = f.iloc[-20:]
        hi, lo = w.h.max(), w.l.min()
        v["h4_range20_pips"] = round((hi - lo) * 100, 1)
        if hi > lo:
            v["h4_pos20"] = round(((e - lo) if sg > 0 else (hi - e)) / (hi - lo), 3) + 0.0
    if len(f) >= 25:
        v["h4_slope_pips"] = round(sg * (f.sma.iloc[-1] - f.sma.iloc[-6]) * 100, 1) + 0.0
    if len(f) >= 4:
        v["h4_last3"] = int((sg * f.c.iloc[-4:].diff().iloc[1:] > 1e-9).sum())
    if len(h) >= 20:
        band = (h.up.iloc[-1] - h.dn.iloc[-1]) * 100
        v["m60_band_pips"] = round(band, 1)
        if band > 0:
            v["stop_over_band"] = round(q.stop_pips_orig / band, 3)
    if len(h) >= 25:
        v["m60_sma_slope_abs_pips"] = round(abs(h.sma.iloc[-1] - h.sma.iloc[-6]) * 100, 1)
    return v


def main():
    sc, m1 = scenes(), load()
    b4, b60 = bars(m1, "4h"), bars(m1, "1h")
    res = pd.DataFrame([{"row": q.row, "N": q.N, "side": q.side, "late_utc": q.late_utc, "late_price": q.late_price,
                         **columns(q, b4, b60)} for q in sc.itertuples()])
    res["h4_last3"] = res.h4_last3.astype("Int64")
    with open(TAB / "dride34_columns.csv", "w", encoding="utf-8") as f:
        f.write(NOTE + "\n")
        res.to_csv(f, index=False, date_format="%Y-%m-%d %H:%M:%S")
    print("rows", len(res), "dup row/N", int(res.duplicated(["row", "N"]).sum()))
    print("blanks", res[COLS].isna().sum().to_dict())
    print(res[COLS].astype(float).describe().loc[["min", "50%", "max"]].T.to_string())
    print("data max", m1.index.max(), "scenes", sc.late_utc.min(), sc.late_utc.max())


if __name__ == "__main__":
    main()
