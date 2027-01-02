"""r58: ○× 用の列だけ(記録のみ。絞らない・合計しない)。実験 / 観測専用 / 売買未使用 / AI の仮定。王道の検証ではない。
  python -B research_pdca/bb_playbook/code/r58_columns.py"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
TAB = ROOT / "research_pdca/bb_playbook/tables"
OUT = TAB / "r58_columns.csv"
CUT = pd.Timestamp("2024-02-01")
H1, H4 = pd.Timedelta("1h"), pd.Timedelta("4h")
KEYS = ["h4_side_pips", "h4_slope_pips", "h4_last3", "h4_range20_pips", "h4_pos20", "m60_band_pips", "stopx_over_band"]

HEADER = (
    "# experiment only / not traded / AI-assumed. Record-only columns for r53_stops.csv scenes; no filtering, no outcomes. "
    "Suffix _a: at late_utc with late_price and stop_pips_orig; _b: at r57_turn entry_utc with entry_price and r57 stop_pips "
    "(blank if r57 has no entry). Bid; only clock-aligned 4h (00/04/.. UTC) and 60m bars complete at that time; data before 2024-02-01. "
    "sign=+1 buy/-1 sell, pips=price*100. h4_side_pips=sign*(price-SMA20 of 4h closes); h4_slope_pips=sign*(SMA20 now-SMA20 5 bars earlier); "
    "h4_last3=count of last 3 4h bars whose close moved in trade direction vs previous close (unchanged close not counted); "
    "h4_range20_pips=high-low of last 20 4h bars; h4_pos20=buy (price-low)/(high-low), sell (high-price)/(high-low) "
    "(below 0 or above 1 = price outside that range); m60_band_pips=upper-lower of 60m Bollinger(20, 2 sigma, population std); "
    "stopx_over_band=stop pips/m60_band_pips."
)


def load():
    parts = []
    for y in (2022, 2023, 2024):
        d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz",
                        usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.index < CUT])
    d = pd.concat(parts).sort_index()
    d = d[~d.index.duplicated()]
    d.columns = ["o", "h", "l", "c"]
    return d


def bars(m1, rule):
    b = m1.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    b["sma"] = b.c.rolling(20).mean()
    sd = b.c.rolling(20).std(ddof=0)
    b["up"], b["dn"] = b.sma + 2 * sd, b.sma - 2 * sd
    return b


def columns(t, price, sg, stop_pips, h1, h4):
    a, b = h1[h1.index + H1 <= t], h4[h4.index + H4 <= t]
    r = dict.fromkeys(KEYS, np.nan)
    if len(b) >= 20:
        w = b.iloc[-20:]
        hi, lo = w.h.max(), w.l.min()
        r["h4_side_pips"] = sg * (price - b.sma.iloc[-1]) * 100
        r["h4_range20_pips"] = (hi - lo) * 100
        r["h4_pos20"] = ((price - lo) if sg > 0 else (hi - price)) / (hi - lo)
    if len(b) >= 25:
        r["h4_slope_pips"] = sg * (b.sma.iloc[-1] - b.sma.iloc[-6]) * 100
    if len(b) >= 4:
        r["h4_last3"] = int((sg * b.c.iloc[-4:].diff().iloc[1:].round(6) > 0).sum())
    if len(a) >= 20:
        r["m60_band_pips"] = (a.up.iloc[-1] - a.dn.iloc[-1]) * 100
        r["stopx_over_band"] = stop_pips / r["m60_band_pips"]
    return r


def fmt(k, v):
    if pd.isna(v):
        return ""
    if k == "h4_last3":
        return str(int(v))
    return f"{v:.3f}" if k in ("h4_pos20", "stopx_over_band") else f"{v:.1f}"


def scenes():
    a = pd.read_csv(TAB / "r53_stops.csv", comment="#",
                    usecols=["row", "N", "side", "late_utc", "late_price", "target", "stop_price_orig", "stop_pips_orig"])
    b = pd.read_csv(TAB / "r57_turn.csv", comment="#", usecols=["row", "N", "entry_utc", "entry_price", "stop_pips"])
    return a.merge(b, on=["row", "N"], how="left", validate="1:1")


def main():
    m1 = load()
    h1, h4 = bars(m1, "1h"), bars(m1, "4h")
    out = []
    for s in scenes().itertuples(index=False):
        sg = {"buy": 1, "sell": -1}[s.side.lower()]
        line = {"row": s.row, "N": s.N, "side": s.side, "late_utc": s.late_utc,
                "entry_utc": "" if pd.isna(s.entry_utc) else s.entry_utc}
        for suf, t, price, stop in (("_a", s.late_utc, s.late_price, s.stop_pips_orig),
                                    ("_b", s.entry_utc, s.entry_price, s.stop_pips)):
            r = dict.fromkeys(KEYS, np.nan) if pd.isna(t) else columns(pd.Timestamp(t), float(price), sg, float(stop), h1, h4)
            line.update({k + suf: fmt(k, v) for k, v in r.items()})
        out.append(line)
    res = pd.DataFrame(out)
    with open(OUT, "w") as f:
        f.write(HEADER + "\n")
        res.to_csv(f, index=False)
    print("rows", len(res), "no r57 entry", int((res.entry_utc == "").sum()))
    print("blanks", {k: int((res[k] == "").sum()) for k in res.columns[4:] if (res[k] == "").any()})


if __name__ == "__main__":
    main()
