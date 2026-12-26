"""Documented fixing flows, windows fixed before looking at any result.
Literature: USD appreciates before the Tokyo (09:55 JST), ECB (14:15 Frankfurt) and London (16:00) fixes, then reverts
(Krohn, Mueller, Whelan). Japan: importers buy USD into 09:55 JST, more on gotobi days (5,10,15,20,25,30/month end,
moved to the previous business day on weekends).
Trades: PRE = buy USD at fix-120min, close at fix; POST = sell USD at fix, close at fix+120min. No stop, no filter.
Fill = real bid/ask at the minute open, plus 0.3 pip."""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
FIX = {"TOKYO": ("Asia/Tokyo", "09:55"), "ECB": ("Europe/Berlin", "14:15"), "LONDON": ("Europe/London", "16:00")}
DEV = ["USDJPY", "EURUSD", "GBPUSD", "AUDUSD"]
SPANS = [("TRAIN", "2022-01-01", "2024-01-01"), ("TEST", "2024-01-01", "2025-07-01"), ("LATE", "2025-07-01", "2027-01-01")]


def gotobi(days):
    out = set()
    for m in pd.period_range(days.min(), days.max(), freq="M"):
        for d in {5, 10, 15, 20, 25, min(30, m.days_in_month), m.days_in_month}:
            t = pd.Timestamp(m.year, m.month, d)
            while t.weekday() > 4:
                t -= pd.Timedelta(days=1)
            out.add(t)
    return days.isin(out)


def trades(pair, folder="fxcm_m1"):
    d = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(str(ROOT / f"data/ohlc/{folder}/{pair}_m1_*.csv.gz"))))
    d.index = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    d = d[~d.index.duplicated()].sort_index()
    pip = 0.01 if pair.endswith("JPY") else 0.0001
    usd = 1 if pair.startswith("USD") else -1
    days = pd.date_range("2022-01-03", "2026-12-18", freq="B")
    out = []
    for name, (tz, hm) in FIX.items():
        loc = pd.DatetimeIndex([pd.Timestamp(f"{x.date()} {hm}") for x in days])
        fx = loc.tz_localize(tz).tz_convert("UTC").tz_localize(None)
        for leg, a, b, side in (("PRE", -120, 0, usd), ("POST", 0, 120, -usd)):
            px = []
            for off in (a, b):
                t = fx + pd.Timedelta(minutes=off)
                i = d.index.searchsorted(t)
                ok = i < len(d)
                i = np.minimum(i, len(d) - 1)
                ok &= (d.index[i] - t) <= pd.Timedelta(minutes=5)
                px.append((d.BidOpen.values[i], d.AskOpen.values[i], ok))
            (b0, a0, k0), (b1, a1, k1) = px
            pnl = ((b1 - a0) if side > 0 else (b0 - a1)) / pip - 0.3
            mid = side * ((b1 + a1) - (b0 + a0)) / 2 / pip
            out.append(pd.DataFrame({"pair": pair, "fix": name, "leg": leg, "day": days, "gotobi": gotobi(days),
                                     "pnl": pnl, "gross": mid, "ok": k0 & k1}))
    r = pd.concat(out)
    return r[r.ok].drop(columns="ok")


def stat(x):
    n = len(x)
    if n < 20:
        return {"n": n}
    w, l = x.pnl[x.pnl > 0].mean(), -x.pnl[x.pnl <= 0].mean()
    se = x.groupby("day").pnl.mean()
    return {"n": n, "win": 100 * (x.pnl > 0).mean(), "BE": 100 * l / (l + w), "net_pips": x.pnl.mean(), "gross": x.gross.mean(),
            "t": se.mean() / (se.std() / len(se) ** .5), "worst": x.pnl.min()}


if __name__ == "__main__":
    r = pd.concat(trades(p) for p in DEV)
    r.to_csv(ROOT / "research_pdca/fix/out/dev_trades.csv.gz", index=False)
    rows = []
    for (f, g), x in r.groupby(["fix", "leg"]):
        sets = {"4pairs": x} | {p: x[x.pair == p] for p in DEV}
        if f == "TOKYO":
            j = x[x.pair == "USDJPY"]
            sets |= {"USDJPY gotobi": j[j.gotobi], "USDJPY other": j[~j.gotobi]}
        for s, y in sets.items():
            for nm, a, b in SPANS:
                rows.append({"fix": f, "leg": g, "set": s, "span": nm} | stat(y[(y.day >= a) & (y.day < b)]))
    t = pd.DataFrame(rows).round(2)
    t.to_csv(ROOT / "research_pdca/fix/out/dev_table.csv", index=False)
    print(t.to_string())
