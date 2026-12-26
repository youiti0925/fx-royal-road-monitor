"""Break-bar shape on TRAIN: body fraction, wick on the trade side (give-back) and wick on the opposite side, on four sets; own-trailing switch."""
from common2 import *
t = load("ORB"); u = unfiltered(); a = u[u.al == -1].copy()
for d in (t, a):
    d["wick_trade_side"] = np.where(d.side > 0, d.sig_upper_wick_frac, d.sig_lower_wick_frac)   # bar pushed further, then gave back
    d["wick_far_side"] = np.where(d.side > 0, d.sig_lower_wick_frac, d.sig_upper_wick_frac)
SETS = [("CUR", t[cur(t)]), ("FROZEN", t[frozen(t)]), ("ORIG", t), ("AGAINST all", a), ("AGAINST cur-filters", a[cur(a)])]
for f, c in (("sig_body_frac", [-.01, .3, .45, .6, .75, .9, 1.01]), ("wick_trade_side", [-.01, .05, .15, .3, .5, 1.01]), ("wick_far_side", [-.01, .05, .15, .3, .5, 1.01]), ("sig_rejection_wick_frac", [-.01, .05, .15, .3, .5, 1.01])):
    for sn, s in SETS[:4]:
        print(sn); table(s, f, cuts=c)
print("corr body vs wicks (CUR):", SETS[0][1][["sig_body_frac", "wick_trade_side", "wick_far_side", "sig_range_pctl60", "sig_body_with_trade"]].corr().round(2).to_string())
print(SETS[2][1].groupby("sig_body_with_trade").R.agg(["size", "mean"]).round(3).to_dict())
for nm, f in (("body >= 0.5", lambda s: s.sig_body_frac >= 0.5), ("body >= 0.6", lambda s: s.sig_body_frac >= 0.6), ("body >= 0.7", lambda s: s.sig_body_frac >= 0.7),
              ("wick_trade_side <= 0.3", lambda s: s.wick_trade_side <= 0.3), ("wick_far_side <= 0.3", lambda s: s.wick_far_side <= 0.3)):
    print("\n=====", nm)
    for sn, s in SETS: ev("  " + sn, s, f(s), nb=1500)
