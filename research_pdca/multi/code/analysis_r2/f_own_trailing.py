"""Self-referential switch on TRAIN: pooled trailing mean R of the ORIGINAL rule (all five pairs, trades of earlier days only).
Would 'switch off after losses' or 'switch off after a hot streak' have helped?  Episodes are counted because trailing windows cluster in time."""
from common2 import *
t0 = load("ORB"); u = unfiltered(); a = u[u.al == -1].copy()
daily = t0.groupby("date").R.agg(["sum", "size"]).reindex(pd.date_range("2022-01-01", "2023-12-31", freq="D"), fill_value=0)
for w in (30, 60, 90):
    x = (daily["sum"].rolling(w, min_periods=w // 2).sum() / daily["size"].rolling(w, min_periods=w // 2).sum()).shift(1)
    for d in (t0, a): d[f"own{w}"] = d.date.map(x)
    on = (x > 0).astype(int); print(f"window {w}: days with trailing > 0: {on.mean():.2f}; number of on/off flips: {int(on.diff().abs().sum())}")
SETS = [("CUR", t0[cur(t0)]), ("FROZEN", t0[frozen(t0)]), ("ORIG", t0), ("AGAINST all", a)]
for nm, f in (("OFF after losses: trade only if own60 > 0", lambda s: s.own60 > 0), ("OFF after losses: own90 > 0", lambda s: s.own90 > 0),
              ("OFF after hot streak: own60 <= 0.08", lambda s: s.own60 <= 0.08), ("OFF after hot streak: own30 <= 0.12", lambda s: s.own30 <= 0.12),
              ("only after losses: own30 <= -0.05", lambda s: s.own30 <= -0.05)):
    print("\n=====", nm)
    for sn, s in SETS: ev("  " + sn, s, f(s) | s[nm.split("own")[1][:2].join(["own", ""])].isna(), nb=1500)
s = t0.copy(); s["hot"] = s.own60 > 0.08
ep = s.sort_values("entry_time").groupby("date").hot.first(); print("hot episodes (runs of days):", int((ep.astype(int).diff() == 1).sum()), "hot trades by month:", s[s.hot].groupby("ym").R.agg(["size", "mean"]).round(2).to_dict())
