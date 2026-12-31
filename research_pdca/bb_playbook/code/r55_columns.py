"""r55: pre-entry columns only for the r53 scenes. Experiment only / not traded / AI-assumed. No outcomes are read."""
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "research_pdca/bb_playbook/tables/r55_columns.csv"
PIC = ROOT / "docs/research/bb_playbook/r55"
CUT = pd.Timestamp("2024-02-01")
H1, H4 = pd.Timedelta("1h"), pd.Timedelta("4h")
NY = ZoneInfo("America/New_York")
PICK = [0, 20, 40, 60, 80, 98]

HEADER = (
    "# experiment only / not traded / AI-assumed. Pre-entry columns for r53_stops.csv scenes; no outcomes. "
    "Bid; data before 2024-02-01; times UTC; only 60m/4h clock-aligned bars complete at late_utc and 1m bars opened before late_utc. "
    "sg=+1 buy/-1 sell, e=late_price, pips=price*100. ma60_side=sg*(last 60m close-SMA20); ma60_slope=sg*(SMA20 now-SMA20 5 bars earlier); "
    "ma4h_side/slope=same on 4h (slope over 3 bars); bb60_width=upper-lower 2sigma, 20 bars 60m closes, population std; "
    "range24=max High-min Low of last 24 60m bars; pos24=buy (e-low)/(high-low), sell (high-e)/(high-low) of that range; "
    "hh_ll_60=of last 6 60m bars, buy count Low<previous Low, sell count High>previous High; "
    "chase30=buy e-min 1m Low of prior 30 min, sell max 1m High-e; m1_run10=sg*(last 1m close - last 1m close 10 min earlier); "
    "news_next24h=event kinds in (late,late+24h] joined by +, _hours=hours to the first; news_prev6h=kinds in [late-6h,late]; "
    "events from news_surprise/data/events.csv (NY time -> UTC); its 2022-11 FOMC row is dated one day early and is moved +1 day in memory; "
    "hour_utc and weekday (0=Mon) of late_utc."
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


def events():
    ev = pd.read_csv(ROOT / "research_pdca/news_surprise/data/events.csv")
    day = pd.to_datetime(ev.date)
    fix = (ev.kind == "FOMC") & (day.dt.year == 2022) & (day.dt.month == 11)
    assert ev[fix].date.nunique() == 1
    day = day + pd.to_timedelta(fix.astype(int), unit="D")
    ev["utc"] = [pd.Timestamp(f"{a:%Y-%m-%d} {t}").tz_localize(NY).tz_convert("UTC").tz_localize(None)
                 for a, t in zip(day, ev.ny_time)]
    return ev[["utc", "kind"]].drop_duplicates().sort_values(["utc", "kind"])


def kinds(sel):
    return "+".join(sel.kind)


def columns(s, m1, h1, h4, ev):
    t = pd.Timestamp(s.late_utc)
    e, sg = float(s.late_price), {"buy": 1, "sell": -1}[s.side.lower()]
    a = h1[h1.index + H1 <= t]
    b = h4[h4.index + H4 <= t]
    r = {}
    for name, x, k in (("ma60", a, 5), ("ma4h", b, 3)):
        r[f"{name}_side_pips"] = sg * (x.c.iloc[-1] - x.sma.iloc[-1]) * 100 if len(x) >= 20 else np.nan
        r[f"{name}_slope_pips"] = sg * (x.sma.iloc[-1] - x.sma.iloc[-1 - k]) * 100 if len(x) >= 20 + k else np.nan
    r["bb60_width_pips"] = (a.up.iloc[-1] - a.dn.iloc[-1]) * 100 if len(a) >= 20 else np.nan
    w = a.iloc[-24:]
    hi, lo = (w.h.max(), w.l.min()) if len(w) == 24 else (np.nan, np.nan)
    r["range24_pips"] = (hi - lo) * 100
    r["pos24"] = ((e - lo) if sg == 1 else (hi - e)) / (hi - lo)
    z = a.iloc[-7:]
    r["hh_ll_60"] = int(((z.l.diff() < 0) if sg == 1 else (z.h.diff() > 0)).sum()) if len(z) == 7 else np.nan
    m = m1[(m1.index >= t - pd.Timedelta("30min")) & (m1.index < t)]
    r["chase30_pips"] = ((e - m.l.min()) if sg == 1 else (m.h.max() - e)) * 100 if len(m) else np.nan
    now = m1[(m1.index < t) & (m1.index >= t - pd.Timedelta("10min"))].c
    old = m1[(m1.index < t - pd.Timedelta("10min")) & (m1.index >= t - pd.Timedelta("20min"))].c
    r["m1_run10_pips"] = sg * (now.iloc[-1] - old.iloc[-1]) * 100 if len(now) and len(old) else np.nan
    nx = ev[(ev.utc > t) & (ev.utc <= t + pd.Timedelta("24h"))]
    r["news_next24h"] = kinds(nx)
    r["news_next24h_hours"] = (nx.utc.iloc[0] - t).total_seconds() / 3600 if len(nx) else np.nan
    r["news_prev6h"] = kinds(ev[(ev.utc >= t - pd.Timedelta("6h")) & (ev.utc <= t)])
    r["hour_utc"], r["weekday"] = t.hour, t.weekday()
    info = {"n30": len(m), "span24h": (t - w.index[0]) / H1, "bars72": int((a.index >= t - pd.Timedelta("72h")).sum())}
    return r, info


def fmt(k, v):
    if isinstance(v, str):
        return v
    if pd.isna(v):
        return ""
    if k in ("hour_utc", "weekday", "hh_ll_60"):
        return str(int(v))
    return f"{v:.3f}" if k == "pos24" else f"{v:.1f}"


def picture(i, s, r, h1, path):
    t, e = pd.Timestamp(s.late_utc), float(s.late_price)
    a = h1[h1.index + H1 <= t]
    w24 = a.iloc[-24:]
    d = a[a.index >= t - pd.Timedelta("72h")]
    x = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(14, 7.5), dpi=100)
    col = np.where(d.c >= d.o, "#1a9850", "#d73027")
    ax.vlines(x, d.l, d.h, color=col, lw=1)
    ax.bar(x, np.maximum((d.c - d.o).abs(), 0.003), bottom=np.minimum(d.o, d.c), color=col, width=0.6)
    ax.plot(x, d.sma, color="#2b5fab", lw=1.4, label="SMA20 (60m)")
    ax.plot(x, d.up, color="#999999", lw=1, label="BB 2 sigma")
    ax.plot(x, d.dn, color="#999999", lw=1)
    first = max(len(d) - len(w24), 0)
    for y, lab in ((w24.h.max(), "24-bar high"), (w24.l.min(), "24-bar low")):
        ax.hlines(y, first - 0.5, len(d) - 0.5, color="black", lw=0.7)
        ax.text(first, y, lab, fontsize=8, va="bottom")
    buy = s.side.lower() == "buy"
    ax.plot(len(d), e, marker="^" if buy else "v", ms=12, color="black", ls="none")
    ax.annotate(f"{s.side.lower()} {e:.3f}", (len(d), e), textcoords="offset points",
                xytext=(6, -14 if buy else 8), fontsize=10)
    step = max(len(d) // 8, 1)
    ax.set_xticks(x[::step], [f"{v:%m-%d %H:%M}" for v in d.index[::step]], fontsize=8)
    ax.set_xlim(-1, len(d) + 6)
    ax.grid(alpha=0.25)
    ax.legend(loc="best", fontsize=8)
    items = [f"{k}={fmt(k, v) or '-'}" for k, v in r.items()]
    title = f"pos {i} | row {s.row} N {s.N} {s.side} late_utc {s.late_utc} UTC | experiment only, future hidden\n"
    title += "\n".join("  ".join(items[j:j + 6]) for j in range(0, len(items), 6))
    ax.set_title(title, fontsize=9, loc="left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    sc = pd.read_csv(ROOT / "research_pdca/bb_playbook/tables/r53_stops.csv", comment="#",
                     usecols=["row", "N", "side", "late_utc", "late_price", "stop_pips_orig", "a60_pips"])
    m1 = load()
    h1, h4 = bars(m1, "1h"), bars(m1, "4h")
    ev = events()
    PIC.mkdir(parents=True, exist_ok=True)
    out, infos = [], []
    for i, s in enumerate(sc.itertuples(index=False)):
        r, info = columns(s, m1, h1, h4, ev)
        out.append({"row": s.row, "N": s.N, "side": s.side, "late_utc": s.late_utc, **{k: fmt(k, v) for k, v in r.items()}})
        infos.append({"pos": i, "row": s.row, "N": s.N, "late_utc": s.late_utc, **info})
        if i in PICK:
            picture(i, s, r, h1, PIC / f"C{PICK.index(i) + 1:02d}.png")
    res = pd.DataFrame(out)
    with open(OUT, "w") as f:
        f.write(HEADER + "\n")
        res.to_csv(f, index=False)
    print("rows", len(res))
    print("blanks", {k: int((res[k].astype(str) == "").sum()) for k in res.columns if (res[k].astype(str) == "").any()})
    q = pd.DataFrame(infos)
    print("1m bars in 30min <30:", q[q.n30 < 30][["pos", "row", "late_utc", "n30"]].to_string(index=False))
    print("24 bars span >25h:", len(q[q.span24h > 25]))
    print(q[q.span24h > 25][["pos", "late_utc", "span24h", "bars72"]].to_string(index=False))
    print(q.iloc[PICK].to_string(index=False))
    # weekday holes: missing 60m bars outside the weekend, within the 72h before each scene
    miss = set()
    for s in sc.itertuples(index=False):
        t = pd.Timestamp(s.late_utc)
        for h in pd.date_range((t - pd.Timedelta("72h")).ceil("h"), t - H1, freq="h"):
            weekend = (h.weekday() == 4 and h.hour >= 21) or h.weekday() == 5 or (h.weekday() == 6 and h.hour < 23)
            if not weekend and h not in h1.index:
                miss.add(h)
    print("missing weekday hours", len(miss), [str(v) for v in sorted(miss)][:40])


if __name__ == "__main__":
    main()
