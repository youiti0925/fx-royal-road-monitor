"""Candidate causes from the round-2 scan, each tried on four TRAIN sets: current rules (412), pre-M-O1 (698), original with-set (933),
and the never-traded against-previous-day first breaks (independent of the scan).  Plus: is the direction filter still a premium under the current rules?"""
from common2 import *
t = load("ORB"); u = unfiltered(); a = u[u.al == -1]
for d in (t, a):
    d["beyond_over_sig"] = d.break_close_beyond_pips / d.sig_range_pips
SETS = [("CUR", t[cur(t)]), ("FROZEN", t[frozen(t)]), ("ORIG", t), ("AGAINST all", a), ("AGAINST cur-filters", a[cur(a)])]
ONLY = None
CANDS = [("rv_ratio_5_60 <= 1.25", lambda s: s.rv_ratio_5_60 <= 1.25), ("rv_ratio_5_60 <= 1.0", lambda s: s.rv_ratio_5_60 <= 1.0),
         ("h4_vs_sma75_align > 0", lambda s: s.h4_vs_sma75_align > 0), ("h4_trade_align >= 0", lambda s: s.h4_trade_align >= 0),
         ("sig_body_frac >= 0.6", lambda s: s.sig_body_frac >= 0.6), ("asia_width_pctl60 <= 80", lambda s: s.asia_width_pctl60 <= 80),
         ("stop_over_adr >= 0.15", lambda s: s.stop_over_adr >= 0.15),
         ("pctl >= 67 (info)", lambda s: s.sig_range_pctl60 >= 67), ("pctl >= 90 (info)", lambda s: s.sig_range_pctl60 >= 90)]
for nm, f in CANDS:
    print("\n=====", nm)
    for sn, s in SETS:
        col = nm.split()[0] if nm.split()[0] in s else "sig_range_pctl60"
        ev("  " + sn, s, f(s) | s[col].isna(), nb=1500)   # undefined feature -> trade is taken
print("\n===== direction filter under the current filters (Tue-Fri, bar <= 10:00, break bar pctl >= 80)")
uc = u[cur(u)]
g = uc.groupby("al").R.agg(["size", "mean"]); print(g.round(3).to_dict())
print(uc.pivot_table(index="al", columns="pair", values="R", aggfunc=["size", "mean"]).round(3).to_string())
print(uc.pivot_table(index="al", columns="hy", values="R", aggfunc=["size", "mean"]).round(3).to_string())
rng = np.random.default_rng(3); ms = uc.ym.unique(); ds = []
gb = {m: g for m, g in uc.groupby("ym")}
for _ in range(3000):
    pick = rng.choice(ms, len(ms)); r = np.concatenate([gb[m].R.values for m in pick]); al = np.concatenate([gb[m].al.values for m in pick])
    ds.append(r[al == 1].mean() - r[al == -1].mean())
print("with - against diff CI", np.percentile(ds, [2.5, 97.5]).round(3))
print("Monday, with vs against, cur other filters:", u[(u.signal_bar.dt.weekday == 0) & (u.signal_bar.dt.hour <= 10) & (u.sig_range_pctl60 >= 80)].groupby("al").R.agg(["size", "mean"]).round(3).to_dict())
print("no filter at all + M-O1 only:", u[(u.sig_range_pctl60 >= 80)].groupby("al").R.agg(["size", "mean"]).round(3).to_dict())
