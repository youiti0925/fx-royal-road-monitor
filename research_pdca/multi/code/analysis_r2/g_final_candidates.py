"""Final TRAIN numbers for the two round-2 ORB candidates on the current rules (412 trades):
M-O3 break-bar body >= 0.6 of its range;  M-O4 pause after a hot streak (pooled trailing 60-day mean R of original-rule trades > +0.08R).
Includes a day-permutation placebo for M-O4 (a trailing-result rule has a mechanical finite-sample bias) and max drawdown / worst month."""
from common2 import *
t0 = load("ORB")
daily = t0.groupby("date").R.agg(["sum", "size"]).reindex(pd.date_range("2022-01-01", "2023-12-31", freq="D"), fill_value=0)
def own(daily, w=60):
    return (daily["sum"].rolling(w, min_periods=w // 2).sum() / daily["size"].rolling(w, min_periods=w // 2).sum()).shift(1)
t0["own60"] = t0.date.map(own(daily))
c = t0[cur(t0)].copy()
O3 = lambda s: (s.sig_body_frac >= 0.6) | s.sig_body_frac.isna()
O4 = lambda s: ~(s.own60 > 0.08)
def port(s):
    s = s.sort_values(["post_exit_time", "entry_time"]); eq = np.r_[0, s.R.cumsum().values]; m = s.groupby("ym").R.sum()
    return f"n={len(s)} win {s.win.mean()*100:.1f}/BE {be(s.R)*100:.1f} R {s.R.mean():+.3f} total {s.R.sum():+.1f} maxDD {(np.maximum.accumulate(eq)-eq).max():.1f} worst month {m.min():+.1f} ({m.idxmin()})"
print("current:", port(c))
for nm, f in (("M-O3", O3), ("M-O4", O4), ("M-O3+M-O4", lambda s: O3(s) & O4(s))):
    ev(nm, c, f(c)); print("   ", port(c[f(c)]))
print("overlap of removals:", pd.crosstab(~O3(c), ~O4(c)).to_dict())
for cut in (0.04, 0.08, 0.12): ev(f"info own60 <= {cut}", c, ~(c.own60 > cut), nb=1000)
for w in (30, 90):
    x = own(daily, w); c[f"o{w}"] = c.date.map(x); q = c[f"o{w}"].quantile(.75); ev(f"info window {w}, top quartile off (> {q:.3f})", c, ~(c[f"o{w}"] > q), nb=1000)
# placebo: shuffle the order of calendar days (keeps each day's trades together), recompute the trailing value and the rule
rng = np.random.default_rng(11); dates = daily.index; obs = {}
for nm, s in (("ORIG", t0), ("CUR", c)):
    obs[nm] = s[O4(s)].R.mean() - s.R.mean()
null = {"ORIG": [], "CUR": []}
tc = t0.assign(iscur=cur(t0).values)
for _ in range(1000):
    perm = rng.permutation(len(dates)); newdate = pd.Series(dates[np.argsort(perm)], index=dates)   # day i moves to a random slot
    d2 = daily.copy(); d2.index = newdate.values; d2 = d2.sort_index(); x = own(d2)
    v = tc.date.map(newdate).map(x); keep = ~(v > 0.08)
    null["ORIG"].append(tc.R[keep].mean() - tc.R.mean()); null["CUR"].append(tc.R[keep & tc.iscur].mean() - tc.R[tc.iscur].mean())
for k in null:
    n = np.array(null[k]); print(f"placebo {k}: observed improvement {obs[k]:+.3f}; shuffled-days mean {n.mean():+.3f}, 95% [{np.percentile(n,2.5):+.3f},{np.percentile(n,97.5):+.3f}], share >= observed {np.mean(n >= obs[k]):.3f}")
