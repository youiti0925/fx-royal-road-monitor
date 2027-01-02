"""Experiment only (AI-assumed). PRE-ENTRY columns for the dride29 scenes. No outcome is read or computed."""
from pathlib import Path
from zoneinfo import ZoneInfo
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[3]
TAB = ROOT / "research_pdca/v9_maride/tables"
PIC = ROOT / "docs/research/v9_maride/dride31"
CUT = pd.Timestamp("2024-02-01")
H1, H4, M1 = pd.Timedelta("1h"), pd.Timedelta("4h"), pd.Timedelta("1min")

sc = pd.read_csv(TAB / "dride29_stops.csv", comment="#",
                 usecols=["row", "N", "side", "late_utc", "late_price", "stop_pips_orig", "a60_pips"],
                 parse_dates=["late_utc"])
parts = []
for y in (2022, 2023, 2024):
    d = pd.read_csv(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz",
                    usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
    d.index = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    parts.append(d[d.index < CUT])
m1 = pd.concat(parts).sort_index()
m1 = m1[~m1.index.duplicated()]
m1.columns = ["o", "h", "l", "c"]

def bars(rule):
    return m1.resample(rule, label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()

b60, b4 = bars("1h"), bars("4h")
for b in (b60, b4):
    b["sma"] = b["c"].rolling(20).mean()

ev = pd.read_csv(ROOT / "research_pdca/news_surprise/data/events.csv", usecols=["date", "ny_time", "kind"])
fix = (ev.kind == "FOMC") & ev.date.str.startswith("2022-11")
assert fix.sum() == 1
ev.loc[fix, "date"] = (pd.to_datetime(ev.loc[fix, "date"]) + pd.Timedelta("1D")).dt.strftime("%Y-%m-%d")
NY = ZoneInfo("America/New_York")
ev["utc"] = [pd.Timestamp(f"{d} {t}").tz_localize(NY).tz_convert("UTC").tz_localize(None)
             for d, t in zip(ev.date, ev.ny_time)]
ev = ev[["utc", "kind"]].drop_duplicates().sort_values(["utc", "kind"])

def kinds(e):
    return "+".join(dict.fromkeys(e.kind))

COLS = ["ma60_side_pips", "ma60_slope_pips", "ma4h_side_pips", "ma4h_slope_pips", "range24_pips", "pos24",
        "hh_ll_60", "chase30_pips", "m1_run10_pips", "news_next24h", "news_next24h_hours", "news_prev6h",
        "hour_utc", "weekday"]
out, notes = [], []
for r in sc.itertuples():
    t, e, sg = r.late_utc, r.late_price, 1 if r.side == "BUY" else -1
    v = dict.fromkeys(COLS)
    h = b60[b60.index + H1 <= t]
    f = b4[b4.index + H4 <= t]
    for name, b, k in (("ma60", h, 5), ("ma4h", f, 3)):
        if len(b) >= 20:
            v[f"{name}_side_pips"] = round(sg * (b.c.iloc[-1] - b.sma.iloc[-1]) * 100, 1)
        if len(b) >= 20 + k:
            v[f"{name}_slope_pips"] = round(sg * (b.sma.iloc[-1] - b.sma.iloc[-1 - k]) * 100, 1)
    if len(h) >= 24:
        w = h.iloc[-24:]
        hi, lo = w.h.max(), w.l.min()
        v["range24_pips"] = round((hi - lo) * 100, 1)
        if hi > lo:
            v["pos24"] = round(((e - lo) if sg > 0 else (hi - e)) / (hi - lo), 3)
    if len(h) >= 7:
        s = h.iloc[-7:]
        diff = (s.l if sg > 0 else s.h).diff().iloc[1:]
        v["hh_ll_60"] = int((diff < 0).sum() if sg > 0 else (diff > 0).sum())
    a = m1.loc[t - pd.Timedelta("30min"): t - M1]
    if len(a):
        v["chase30_pips"] = round(((e - a.l.min()) if sg > 0 else (a.h.max() - e)) * 100, 1)
    now = m1.loc[t - pd.Timedelta("1D"): t - M1]
    old = now.loc[:t - pd.Timedelta("10min") - M1]
    if len(old):
        v["m1_run10_pips"] = round(sg * (now.c.iloc[-1] - old.c.iloc[-1]) * 100, 1)
    nx = ev[(ev.utc > t) & (ev.utc <= t + pd.Timedelta("24h"))]
    v["news_next24h"] = kinds(nx)
    if len(nx):
        v["news_next24h_hours"] = round((nx.utc.iloc[0] - t).total_seconds() / 3600, 2)
    v["news_prev6h"] = kinds(ev[(ev.utc >= t - pd.Timedelta("6h")) & (ev.utc <= t)])
    v["hour_utc"], v["weekday"] = t.hour, t.weekday()
    out.append({"row": r.row, "N": r.N, "side": r.side, "late_utc": t, **v})
    # data-hole checks (notes only)
    span = (h.index[-1] - h.index[-24]) / H1 if len(h) >= 24 else None
    gap = (t - (h.index[-1] + H1)) / H1
    last = (t - now.index[-1]) / M1 if len(now) else None
    notes.append((r.row, r.N, len(a), span, gap, last))

res = pd.DataFrame(out)
for c in ("hh_ll_60", "hour_utc", "weekday"):
    res[c] = res[c].astype("Int64")
head = ("# EXPERIMENT ONLY / AI-assumed (観測専用). Pre-entry columns; rows = dride29_stops.csv. FXCM Bid, <2024-02-01. "
        "sg=+1 BUY/-1 SELL, e=late_price. Only bars complete at late_utc (1m: label<late_utc). "
        "ma60/ma4h_side=sg*(last close-SMA20)*100; slope=sg*(SMA20 now-SMA20 5 bars(60m)/3 bars(4h) earlier)*100; "
        "range24=(maxHigh-minLow of last 24 60m bars)*100; pos24 BUY (e-low)/(high-low), SELL (high-e)/(high-low); "
        "hh_ll_60=of last 6 60m bars, BUY count Low<prev Low, SELL High>prev High; "
        "chase30 BUY (e-min Low)*100 / SELL (max High-e)*100 over 1m bars in [late-30m,late); "
        "m1_run10=sg*(close of last 1m<late - close of last 1m<late-10m)*100; "
        "news_next24h=US event kinds in (late,late+24h] (+ joined, each kind once), _hours=to first; "
        "news_prev6h=kinds in [late-6h,late]; events.csv NY time->UTC; "
        "2022-11 FOMC date moved +1 day in memory (file dates it one day early). weekday 0=Mon.\n")
with open(TAB / "dride31_columns.csv", "w") as fh:
    fh.write(head)
    res.to_csv(fh, index=False, date_format="%Y-%m-%d %H:%M:%S")

for k, i in enumerate((0, 30, 60, 90, 120, 148), 1):
    x, r, s = res.iloc[i], sc.iloc[i], None
    t, e = r.late_utc, r.late_price
    h = b60[b60.index + H1 <= t]
    s = h.iloc[-72:]
    fig, ax = plt.subplots(figsize=(13, 7), dpi=90)
    for j, b in enumerate(s.itertuples()):
        col = "#2a7f3f" if b.c >= b.o else "#c0392b"
        ax.vlines(j, b.l, b.h, color=col, lw=0.8)
        ax.add_patch(plt.Rectangle((j - 0.35, min(b.o, b.c)), 0.7, max(abs(b.c - b.o), 0.003), color=col))
    ax.plot(range(len(s)), s.sma, color="#1f5fbf", lw=1.3, label="SMA20 (60m)")
    ax.axhline(h.h.iloc[-24:].max(), color="gray", lw=0.7, ls="--", label="24-bar high / low")
    ax.axhline(h.l.iloc[-24:].min(), color="gray", lw=0.7, ls="--")
    ax.scatter([len(s)], [e], marker="^" if r.side == "BUY" else "v", s=110, color="black", zorder=5)
    ax.annotate(f"{r.side} {e:.3f}", (len(s), e), textcoords="offset points", xytext=(8, -3), fontsize=9)
    ax.set_xlim(-1, len(s) + 8)
    ticks = list(range(0, len(s), 12))
    ax.set_xticks(ticks, [s.index[j].strftime("%m-%d %H:00") for j in ticks], fontsize=8)
    vals = [f"{c}={'' if pd.isna(x[c]) else x[c]}" for c in COLS]
    title = f"C{k:02d} row={r.row} N={r.N} {r.side} late_utc={t:%Y-%m-%d %H:%M}\n" + "\n".join(
        "  ".join(vals[a:a + 5]) for a in range(0, len(vals), 5))
    ax.set_title(title, fontsize=9, loc="left")
    ax.grid(alpha=0.2)
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    fig.savefig(PIC / f"C{k:02d}.png")
    plt.close(fig)

print("rows", len(res))
print("blanks", {c: int((res[c].isna() | (res[c].astype(str) == "")).sum()) for c in COLS})
n = pd.DataFrame(notes, columns=["row", "N", "n30", "span24", "gap60", "lastmin"])
print("30m window <28 bars:\n", n[n.n30 < 28].to_string(index=False))
print("24-bar span>23h:", int((n.span24 > 23).sum()), "max", n.span24.max(), "; over 23h but <40h:", n[(n.span24 > 23) & (n.span24 < 40)].to_string(index=False))
print("gap after last 60m>0.99h:\n", n[n.gap60 >= 1].to_string(index=False))
print("last 1m older than 3 min:\n", n[n.lastmin > 3].to_string(index=False))
print("event max", ev.utc.max(), "data max", m1.index.max(), "scene range", sc.late_utc.min(), sc.late_utc.max())
