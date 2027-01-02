import os, sys
assert "PDCA_OPEN_CONFIRM" not in os.environ
import numpy as np, pandas as pd
from indep import *
d = load(); h1 = h1_bars(d); dd = daily(d); sim = Sim(d)
# 1 DST: first minute of each trading day, in UTC hour
first = d.groupby("day").apply(lambda g: g.index[0])
for day in ("2022-03-11", "2022-03-15", "2022-11-04", "2022-11-08", "2024-03-12", "2024-11-05", "2025-03-11"):
    print("day", day, "starts UTC", first[pd.Timestamp(day)])
print("day-start UTC hour counts:", first.dt.hour.value_counts().to_dict())
# 2 ORB day-by-day in June 2025
asia = h1[h1.index.hour <= 6]
for date in pd.bdate_range("2025-06-09", "2025-06-30"):
    b = h1[h1.index.normalize() == date]
    a = b[b.index.hour <= 6]
    if not len(a): print(date.date(), "no asia"); continue
    hi, lo = a.h.max(), a.l.min()
    w = b[(b.index.hour >= 7) & (b.index.hour <= 11)]
    brk = w[(w.c > hi) | (w.c < lo)]
    i = list(dd.index).index(date)
    pdir = np.sign(dd.c.iloc[i-1] - dd.c.iloc[i-2])
    print(date.date(), "asia bars", len(a), "first break", (brk.index[0].hour, "up" if brk.c.iloc[0] > hi else "down") if len(brk) else None, "pdir", pdir)
# 3 per-trade execution audit from the operator CSVs against raw minute data
ix = {t: i for i, t in enumerate(d.index)}
tot = dict(n=0, same_bar=0, gap=0, entry_bad=0, early_hit=0, sig_bad=0, edge=0, weekcross=0, tgt_side=0)
for name in ("SWEEP", "ORB"):
    for p in ("TRAIN", "TEST"):
        op = pd.read_csv(ROOT / f"research_pdca/out/trades_{name}_{p}.csv", parse_dates=["entry_time", "post_exit_time", "signal_bar"])
        for t in op.itertuples():
            i, k = ix[t.entry_time], ix[t.post_exit_time]; s = t.side
            r = d.iloc[i]
            tot["n"] += 1
            tot["entry_bad"] += abs(t.entry - (r.AskOpen if s > 0 else r.BidOpen)) > 1e-12
            tot["sig_bad"] += t.entry_time < t.signal_bar + pd.Timedelta(hours=1)
            tot["edge"] += bool(r.edge)
            tot["weekcross"] += d.week.iloc[i] != d.week.iloc[k]
            seg = d.iloc[i:k]
            lo = seg.BidLow if s > 0 else None
            if s > 0: hs, ht = seg.BidLow <= t.stop, seg.BidHigh >= t.target
            else: hs, ht = seg.AskHigh >= t.stop, seg.AskLow <= t.target
            tot["early_hit"] += bool(hs.any() or ht.any())
            x = d.iloc[k]
            if t.post_exit_reason == "stop":
                both = (x.BidLow <= t.stop and x.BidHigh >= t.target) if s > 0 else (x.AskHigh >= t.stop and x.AskLow <= t.target)
                tot["same_bar"] += bool(both)
                o = x.BidOpen if s > 0 else x.AskOpen
                if s * (o - t.stop) < -1e-12:
                    tot["gap"] += 1
                    assert abs(t.post_exit_price - o) < 1e-12
                else:
                    assert abs(t.post_exit_price - t.stop) < 1e-12
            if t.post_exit_reason == "target":
                tot["tgt_side"] += not ((x.BidHigh >= t.target) if s > 0 else (x.AskLow <= t.target))
print(tot)
# 4 synthetic unit cases against the OPERATOR sim: same-minute, gap, sides
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sim as osim
idx = pd.date_range("2024-05-15 10:00", periods=6, freq="min")
def mk(rows):
    return osim.Market(pd.DataFrame(rows, index=idx[:len(rows)], columns=["bo","bh","bl","bc","ao","ah","al","ac"]))
sig = dict(signal_close=idx[0], side=1, stop=1.0990, target_r=1.0, deadline=idx[0] + pd.Timedelta(hours=5))
# long: entry at ask 1.1002 (bid 1.1000); risk 12 pips, target 1.1014; bar2 reaches both on bid -> stop
m = mk([[1.1000,1.1001,1.0999,1.1000, 1.1002,1.1003,1.1001,1.1002],
        [1.1000,1.1020,1.0985,1.1000, 1.1002,1.1022,1.0987,1.1002]])
print(osim.simulate(m, [sig], 0.3)[0][["entry","exit_price","exit_reason","R"]].to_dict("records"))
# long: gap open below stop -> fills at the open bid 1.0980
m = mk([[1.1000,1.1001,1.0999,1.1000, 1.1002,1.1003,1.1001,1.1002],
        [1.0980,1.0982,1.0975,1.0980, 1.0982,1.0984,1.0977,1.0982]])
print(osim.simulate(m, [sig], 0.3)[0][["entry","exit_price","exit_reason","R"]].to_dict("records"))
# long: ask reaches target but bid does not -> no target
m = mk([[1.1000,1.1001,1.0999,1.1000, 1.1002,1.1003,1.1001,1.1002],
        [1.1005,1.1013,1.1004,1.1010, 1.1007,1.1015,1.1006,1.1012],
        [1.1010,1.1011,1.1009,1.1010, 1.1012,1.1013,1.1011,1.1012]])
print(osim.simulate(m, [sig], 0.3)[0][["entry","exit_price","exit_reason"]].to_dict("records"))
# short: entry at bid 1.1000, stop 1.1010: bid high 1.1009 but ask high 1.1011 -> stop on ask; gap variant
s2 = dict(signal_close=idx[0], side=-1, stop=1.1010, target_r=1.0, deadline=idx[0] + pd.Timedelta(hours=5))
m = mk([[1.1000,1.1001,1.0999,1.1000, 1.1002,1.1003,1.1001,1.1002],
        [1.1003,1.1009,1.1002,1.1005, 1.1005,1.1011,1.1004,1.1007]])
print(osim.simulate(m, [s2], 0.3)[0][["entry","exit_price","exit_reason","R"]].to_dict("records"))
m = mk([[1.1000,1.1001,1.0999,1.1000, 1.1002,1.1003,1.1001,1.1002],
        [1.1018,1.1019,1.1017,1.1018, 1.1020,1.1021,1.1019,1.1020]])
print(osim.simulate(m, [s2], 0.3)[0][["entry","exit_price","exit_reason","R"]].to_dict("records"))
# week edge on the operator entry_index: real market
M = osim.Market()
for t in ("2024-06-02 21:30", "2024-06-02 23:00", "2024-06-07 18:59", "2024-06-07 19:00", "2024-01-07 23:59", "2024-01-08 00:00", "2024-01-12 19:59", "2024-01-12 20:00"):
    print(t, M.entry_index(pd.Timestamp(t)))
