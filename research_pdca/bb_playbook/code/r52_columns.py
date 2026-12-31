# Bollinger experiment (observation only; not royal-road verification). Columns only; no outcomes used.
import glob, os
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TAB = os.path.join(ROOT, "research_pdca/bb_playbook/tables")
a = pd.read_csv(os.path.join(TAB, "r51_exits.csv"), comment="#",
                usecols=["row", "N", "side", "attempt", "in_utc", "in_price", "stop_price", "target_price", "R_pips"])
m = []
for f in sorted(glob.glob(os.path.join(ROOT, "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
    d = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
    d["DateTime"] = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f")
    m.append(d[d.DateTime < "2024-02-01"])
m = pd.concat(m).drop_duplicates("DateTime").set_index("DateTime").sort_index()
m.columns = ["o", "h", "l", "c"]

def bars(rule):
    b = m.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    b["end"] = b.index + pd.Timedelta(rule)
    return b
B = {k: bars(v) for k, v in {"m5": "5min", "h1": "60min", "h4": "4h", "d": "1D"}.items()}

a["t"] = pd.to_datetime(a.in_utc)
first = a[a.attempt == 1].set_index(["row", "N", "side"]).t.to_dict()
out = []
for _, r in a.iterrows():
    t = r.t
    sg = 1 if str(r.side).lower() == "buy" else -1
    R = r.R_pips / 100
    # only bars whose whole interval ends at or before in_utc
    m5, h1, h4, d = (B[k][B[k].end <= t] for k in ("m5", "h1", "h4", "d"))
    v = {k: r[k] for k in ["row", "N", "side", "attempt", "in_utc"]}
    v["hours_since_first"] = (t - first[(r.row, r.N, r.side)]).total_seconds() / 3600
    v["prev_stops"] = r.attempt - 1
    c = h1.c.values
    n = len(c)
    if n >= 20:
        sma, sd = c[-20:].mean(), c[-20:].std()
        v["ma60_side"] = sg * (c[-1] - sma) / R
        v["bb60_z"] = sg * (c[-1] - sma) / sd if sd > 0 else np.nan
        v["bb60_width_R"] = 4 * sd / R
    if n >= 25:
        v["ma60_slope"] = sg * (c[-20:].mean() - c[-25:-5].mean()) / R
    if n >= 139:
        s = h1.c.iloc[-139:].rolling(20).std(ddof=0).dropna().values
        v["bb60_width_ratio"] = s[-1] / s.mean()
    c4 = h4.c.values
    if len(c4) >= 20:
        v["ma4h_side"] = sg * (c4[-1] - c4[-20:].mean()) / R
    if len(c4) >= 23:
        v["ma4h_slope"] = sg * (c4[-20:].mean() - c4[-23:-3].mean()) / R
    if len(d) >= 20:
        v["mad_side"] = sg * (d.c.values[-1] - d.c.values[-20:].mean()) / R
    for k in (24, 72):
        if n >= k + 1:
            v[f"run{k}"] = sg * (c[-1] - c[-1 - k]) / R
    if n >= 24:
        hi, lo = h1.h.values[-24:].max(), h1.l.values[-24:].min()
        v["range24_R"] = (hi - lo) / R
        if hi > lo:
            p = (r.in_price - lo) / (hi - lo)
            v["pos24"] = p if sg == 1 else 1 - p
    if len(m5) >= 12:
        v["atr5_R"] = (m5.h - m5.l).values[-12:].mean() / R
    if n >= 14:
        v["atr60_R"] = (h1.h - h1.l).values[-14:].mean() / R
    if len(m5) >= 1:
        v["last5_body"] = sg * (m5.c.iloc[-1] - m5.o.iloc[-1]) / R
    if len(m5) >= 13:
        v["m5_run12"] = sg * (m5.c.iloc[-1] - m5.c.iloc[-13]) / R
    v["hour_utc"] = t.hour
    v["weekday"] = t.weekday()
    end = t.floor("min")
    have = ((m.index >= end - pd.Timedelta("24h")) & (m.index < end)).sum()
    v["gap_bars"] = 1440 - int(have)
    out.append(v)

cols = ("row,N,side,attempt,in_utc,hours_since_first,prev_stops,ma60_side,ma60_slope,bb60_z,bb60_width_R,"
        "bb60_width_ratio,ma4h_side,ma4h_slope,mad_side,run24,run72,range24_R,pos24,atr5_R,atr60_R,"
        "last5_body,m5_run12,hour_utc,weekday,gap_bars").split(",")
o = pd.DataFrame(out).reindex(columns=cols)
note = ("# experiment only, observation only, not traded. Bid bars complete before in_utc; R=R_pips/100; sg=+1 buy/-1 sell. "
        "ma*_side=sg*(close-SMA20)/R; ma*_slope=SMA20 change (60m 5 bars, 4h 3 bars); mad=daily; bb60_*=60m SMA20/std20 "
        "(width_R=4std/R, ratio=std/mean of last 120 std); run24/72=60m close change; range24_R,pos24(0=losing end)=last 24 60m bars; "
        "atr5/60=mean range 12x5m/14x60m; last5_body,m5_run12=5m; weekday 0=Mon; gap_bars=1440 minus 1-min bars present in prior 24h "
        "(weekend closure counts); blank=not enough bars. Daily bars by UTC date (short Sunday bar included).\n")
with open(os.path.join(TAB, "r52_columns.csv"), "w") as f:
    f.write(note)
    o.to_csv(f, index=False, float_format="%.4f", lineterminator="\n")
print(len(o))
print({k: int(v) for k, v in o.isna().sum().items() if v})
print(o.describe().loc[["min", "max"]].T.to_string())
print((o.gap_bars > 60).sum(), o.weekday.value_counts().to_dict(), m.index.max())
