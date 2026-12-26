"""Break-bar body fraction on ALL first breaks of TRAIN (with + against previous day, 1875), and within big bars (pctl60 >= 80)."""
from common2 import *
u = unfiltered()
for nm, s in (("ALL first breaks", u), ("ALL, pctl60 >= 80", u[u.sig_range_pctl60 >= 80]), ("ALL, Tue-Fri, <=10:00, pctl>=80", u[cur(u)])):
    print("####", nm, len(s)); table(s, "sig_body_frac", cuts=[-.01, .3, .45, .6, .75, .9, 1.01])
    k = s.sig_body_frac >= 0.6; rng = np.random.default_rng(5); ms = s.ym.unique(); gb = {m: (g.R.values, (g.sig_body_frac >= 0.6).values) for m, g in s.groupby("ym")}; ds = []
    for _ in range(3000):
        p = rng.choice(ms, len(ms)); r = np.concatenate([gb[m][0] for m in p]); kk = np.concatenate([gb[m][1] for m in p]); ds.append(r[kk].mean() - r[~kk].mean())
    print(f"  body>=0.6: {k.sum()} @ {s.R[k].mean():+.3f} vs {(~k).sum()} @ {s.R[~k].mean():+.3f}; kept-minus-removed CI {np.percentile(ds,[2.5,97.5]).round(3)}; pairs with kept>removed:",
          sum(s.R[k & (s.pair == p)].mean() > s.R[~k & (s.pair == p)].mean() for p in PAIRS), "| by half-year diff:", [round(g.R[g.sig_body_frac >= 0.6].mean() - g.R[g.sig_body_frac < 0.6].mean(), 2) for _, g in s.groupby("hy")])
    for cut in (0.5, 0.7): print(f"  cut {cut}: diff {s.R[s.sig_body_frac>=cut].mean()-s.R[s.sig_body_frac<cut].mean():+.3f}, pairs", sum(s.R[(s.sig_body_frac>=cut) & (s.pair == p)].mean() > s.R[(s.sig_body_frac<cut) & (s.pair == p)].mean() for p in PAIRS))
