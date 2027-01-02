"""Frozen USDJPY gotobi rule in yen per 10,000 units (1 pip = 100 yen). Description only."""
from exits import *
s = sim(paths("USDJPY", ["fxcm_m1_old", "fxcm_m1"]), 8, 30) * 100
for n, x in (("2015-21", s[:"2021"]), ("2022-26", s["2022":])):
    m = x.groupby(x.index.to_period("M")).sum(); c = x.cumsum(); y = x.groupby(x.index.year).sum()
    lose = run_ = 0
    for v in x: run_ = run_ + 1 if v <= 0 else 0; lose = max(lose, run_)
    print(n, "trades/month %.1f" % (len(x) / len(m)), "yen/month mean %.0f median %.0f" % (m.mean(), m.median()), "plus months %d/%d" % ((m > 0).sum(), len(m)),
          "worst month %.0f" % m.min(), "maxDD %.0f" % (c.cummax().clip(lower=0) - c).max(), "longest losing run", lose, "years", y.round().astype(int).to_dict())
