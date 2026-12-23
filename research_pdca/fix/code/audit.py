"""Independent recompute (JST wall-clock lookup, own gotobi calendar) + fragility. Nothing here selects a new rule."""
import glob, calendar, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd
R = Path("/home/user/fx-royal-road-monitor")
def load(p, dirs):
    d = pd.concat(pd.read_csv(f) for k in dirs for f in glob.glob(str(R/f"data/ohlc/{k}/{p}_m1_*.csv.gz")))
    d.index = pd.to_datetime(d.DateTime, format="%m/%d/%Y %H:%M:%S.%f") + pd.Timedelta(hours=9)
    return d[~d.index.duplicated()].sort_index()
def goto(day):
    last = calendar.monthrange(day.year, day.month)[1]
    def eff(n):
        x = dt.date(day.year, day.month, n)
        while x.weekday() >= 5: x -= dt.timedelta(1)
        return x
    return day in {eff(n) for n in (5,10,15,20,25,min(30,last),last)}
def run(d, pip, a="09:55", b="11:55", stop=None, cost=.3):
    A, B = d.at_time(a), d.at_time(b)
    A, B = A.set_axis(A.index.date), B.set_axis(B.index.date)
    ix = A.index.intersection(B.index)
    s = pd.Series((A.BidOpen[ix] - B.AskOpen[ix]) / pip - cost, index=ix)
    if stop:
        w = d.between_time(a, b, inclusive="left"); hi = w.AskHigh.groupby(w.index.date).max().reindex(ix)
        s[(hi - A.BidOpen[ix]) / pip >= stop] = -stop - cost
    s.index = pd.to_datetime(s.index); return s[s.index.weekday < 5]
def st(s):
    w, l = s[s>0].mean(), -s[s<=0].mean(); c = s.cumsum()
    return f"n={len(s)} win={100*(s>0).mean():.1f} BE={100*l/(l+w):.1f} net={s.mean():+.2f} median={s.median():+.2f} t={s.mean()/s.std()*len(s)**.5:.2f} maxDD={(c.cummax().clip(lower=0)-c).max():.0f}pips worst={s.min():.0f}"
u = load("USDJPY", ["fxcm_m1_old", "fxcm_m1"]); g = lambda s: s[[goto(x.date()) for x in s.index]]
base = run(u, .01); G = g(base)
print("2015-21", st(G[:"2021"])); print("2022-26", st(G["2022":])); print("ALL", st(G)); print("other days", st(base.drop(G.index)))
print("without best 10 and worst 10:", st(G.sort_values()[10:-10].sort_index()))
print("years:", G.groupby(G.index.year).agg(lambda x: round(x.sum())).to_dict())
for c in (.3, .8, 1.5): print("cost", c, st(g(run(u, .01, cost=c))))
print("--- by day kind"); 
for n, f in (("5-25", G.index.day <= 26), ("month end", G.index.day > 26)): print(n, st(G[f]))
print("--- timing neighbours (information only)")
for a, b in (("09:50","11:55"),("10:00","11:55"),("10:05","11:55"),("09:55","10:55"),("09:55","12:55"),("09:55","14:55"),("08:55","09:55")): print(a, b, st(g(run(u, .01, a, b))))
print("--- stops (information only)")
for k in (15, 20, 30, 50): print(k, st(g(run(u, .01, stop=k))))
print("--- EURJPY 2022-26", st(g(run(load("EURJPY", ["fxcm_m1"]), .01))))
