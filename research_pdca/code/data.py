"""Loader for FXCM 1-minute bid/ask candles with the CONFIRM lock, cleaning, H1 resampling, gap audit.

`python data.py` writes out/gap_audit.md.  All times are tz-naive UTC.
"""
import os
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "ohlc" / "fxcm_m1"
OUT = ROOT / "research_pdca" / "out"
FETCHED = OUT / "fetched"
PIP = 0.0001
LOCK = pd.Timestamp("2025-07-01")
PERIODS = {"TRAIN": (pd.Timestamp("2022-01-01"), pd.Timestamp("2024-01-01")),
           "TEST": (pd.Timestamp("2024-01-01"), LOCK)}
NY = ZoneInfo("America/New_York")
COLS = ["BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen", "AskHigh", "AskLow", "AskClose"]
SHORT = ["bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"]


def confirm_open() -> bool:
    return os.environ.get("PDCA_OPEN_CONFIRM") == "1"


def guard(df_index):
    """Raise if any locked timestamp is present while the lock is closed."""
    if not confirm_open() and len(df_index) and df_index.max() >= LOCK:
        raise RuntimeError("CONFIRM period is locked")


@lru_cache(maxsize=None)
def _load(opened: bool):
    files = sorted(RAW.glob("EURUSD_m1_*.csv.gz")) + sorted(FETCHED.glob("EURUSD_*.csv.gz"))
    parts, stats = [], {"files": [], "rows_read": 0}
    for f in files:
        year = int([p for p in f.name.replace(".csv.gz", "").split("_") if len(p) == 4 and p.isdigit()][0])
        if not opened and year > LOCK.year:
            continue  # locked years are never read
        d = pd.read_csv(f)
        d["ts"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        if not opened:
            d = d[d.ts < LOCK]
        stats["rows_read"] += len(d)
        stats["files"].append((f.name, len(d), bool(d.ts.is_monotonic_increasing)))
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    n = len(d)
    d = d.dropna(subset=COLS)
    stats["dropped_nan"] = n - len(d)
    d = d.sort_values("ts", kind="stable")
    n = len(d)
    d = d.drop_duplicates("ts", keep="first")
    stats["dropped_duplicate_ts"] = n - len(d)
    d = d.set_index("ts")[COLS]
    d.columns = SHORT
    bad = ((d <= 0).any(axis=1) | (d.bh < d[["bo", "bc", "bl"]].max(axis=1) - 1e-9)
           | (d.bl > d[["bo", "bc"]].min(axis=1) + 1e-9) | (d.ah < d[["ao", "ac", "al"]].max(axis=1) - 1e-9)
           | (d.al > d[["ao", "ac"]].min(axis=1) + 1e-9))
    stats["dropped_inconsistent_ohlc"] = int(bad.sum())
    d = d[~bad]
    loc = d.index.tz_localize("UTC").tz_convert(NY)
    weekend = np.asarray((loc.weekday == 5) | ((loc.weekday == 4) & (loc.hour >= 17))
                         | ((loc.weekday == 6) & (loc.hour < 17)))
    stats["dropped_weekend_rows"] = int(weekend.sum())
    d = d[~weekend]
    crossed_o, crossed_c = d.ao < d.bo - 1e-9, d.ac < d.bc - 1e-9
    stats["crossed_open_quotes"] = int(crossed_o.sum())
    stats["crossed_close_quotes"] = int(crossed_c.sum())
    # crossed quotes are kept, but ask is never allowed below bid (conservative: zero spread floor)
    for a, b in (("ao", "bo"), ("ah", "bh"), ("al", "bl"), ("ac", "bc")):
        d[a] = np.maximum(d[a].values, d[b].values)
    return d, stats


def load_m1() -> pd.DataFrame:
    d = _load(confirm_open())[0]
    guard(d.index)
    return d


def load_stats() -> dict:
    return _load(confirm_open())[1]


def trading_day(idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Day boundary 17:00 New York; the label is the date on which that day ends."""
    local = idx.tz_localize("UTC").tz_convert(NY).tz_localize(None)
    return (local + pd.Timedelta(hours=7)).normalize()


def week_bounds(day: pd.Timestamp):
    """Nominal (UTC) open Sunday 17:00 NY and close Friday 17:00 NY of the week containing trading day `day`."""
    monday = day - pd.Timedelta(days=day.weekday())

    def utc(x):
        return x.tz_localize(NY).tz_convert("UTC").tz_localize(None)
    return (utc(monday - pd.Timedelta(days=1) + pd.Timedelta(hours=17)),
            utc(monday + pd.Timedelta(days=4, hours=17)))


def resample(m1: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Bars labelled by their open time, UTC boundaries, both bid and ask."""
    how = {"bo": "first", "bh": "max", "bl": "min", "bc": "last",
           "ao": "first", "ah": "max", "al": "min", "ac": "last"}
    g = m1.resample(rule, label="left", closed="left")
    out = g.agg(how)
    out["n_min"] = g["bo"].count()
    return out[out.n_min > 0]


def load_events():
    e = pd.read_csv(ROOT / "owner_inputs" / "history_events_long.csv")
    ts = pd.to_datetime(e.ts_utc, utc=True).dt.tz_localize(None)
    return pd.DatetimeIndex(sorted(set(ts)))


def gap_audit() -> str:
    m1 = load_m1()
    st = load_stats()
    day = trading_day(m1.index)
    lines = ["# Gap audit, EURUSD 1-minute (FXCM bid/ask)", "",
             f"Rows used: {len(m1):,}; first {m1.index[0]}; last {m1.index[-1]} (CONFIRM locked: nothing >= 2025-07-01).", "",
             "## Cleaning", ""]
    for k, v in st.items():
        if k == "files":
            lines += [f"- file {n}: rows {r:,}, already sorted={s}" for n, r, s in v]
        else:
            lines.append(f"- {k}: {v:,}")
    lines += ["", "Fetch attempt for the missing weeks (2026-12-23, candledata.fxcorporate.com): 2023/27 returns a header only;",
              "2024/35, 2024/51, 2024/52, 2024/53, 2025/1, 2025/2 return HTTP 404. They are not published at the source;",
              "nothing was added. Spread note: crossed quotes (ask < bid) were raised to ask = bid."]
    # weeks
    have = set(day - pd.to_timedelta(day.weekday, unit="D"))
    exp = pd.date_range("2022-01-03", "2025-06-30", freq="W-MON")
    miss = [w for w in exp if w not in have]
    lines += ["", "## Missing weeks (Monday of trading week, no rows at all)", "",
              ", ".join(str(w.date()) for w in miss) or "none"]
    wk = m1.groupby(day - pd.to_timedelta(day.weekday, unit="D")).size()
    thin = wk[(wk < 3000) & (wk.index < pd.Timestamp("2025-06-30"))]
    lines += ["", "## Near-empty weeks (under 3000 of about 7200 minutes; treat as missing)", "",
              ", ".join(f"{w.date()} ({v} min)" for w, v in thin.items()) or "none"]
    per = m1.groupby(day).size()
    per = per[per.index.weekday < 5]
    lines += ["", "## Minutes per trading day (17:00 NY boundary; full day = 1440, a minute without ticks has no row)", "",
              "| year | days | median | p10 | min | days < 1200 | weekdays absent |", "|---|---|---|---|---|---|---|"]
    for y, g in per.groupby(per.index.year):
        bd = pd.bdate_range(f"{y}-01-01", min(pd.Timestamp(f"{y}-12-31"), pd.Timestamp("2025-06-30")))
        absent = len(bd.difference(g.index))
        lines.append(f"| {y} | {len(g)} | {g.median():.0f} | {g.quantile(.1):.0f} | {g.min()} | {(g < 1200).sum()} | {absent} |")
    short = per[per < 1200]
    lines += ["", "Short days (< 1200 min): " + ", ".join(f"{d.date()}({v})" for d, v in short.items())]
    gaps = m1.index.to_series().diff()
    wk_of = pd.Series(np.asarray(day - pd.to_timedelta(day.weekday, unit="D")), index=m1.index)
    big = gaps[(gaps > pd.Timedelta(minutes=15)) & (wk_of == wk_of.shift()).values]
    lines += ["", f"Holes over 15 min inside a trading week (any length): {len(big)}. Longest 20:"]
    lines += [f"- {t - g} -> {t} ({g})" for t, g in big.sort_values(ascending=False).head(20).items()]
    spread = (m1.ac - m1.bc) / PIP
    lines += ["", "## Spread by UTC hour, pips (1-minute close quotes): median / p90 / p99", ""]
    years = sorted(set(m1.index.year))
    lines += ["| hour | " + " | ".join(map(str, years)) + " |", "|---|" + "---|" * len(years)]
    q = spread.groupby([m1.index.hour, m1.index.year]).quantile([.5, .9, .99]).unstack()
    for h in range(24):
        cells = ["{:.2f} / {:.2f} / {:.2f}".format(*q.loc[(h, y)]) if (h, y) in q.index else "-" for y in years]
        lines.append(f"| {h:02d} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    txt = gap_audit()
    (OUT / "gap_audit.md").write_text(txt)
    print(txt)
