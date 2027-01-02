"""Scan every non-outcome feature on the CURRENT ORB TRAIN set: within-pair terciles, top-bottom per pair, sign agreement.
`python a_scan.py [frozen|cur]`"""
import sys
from common2 import *
which = sys.argv[1] if len(sys.argv) > 1 else "cur"
t = load("ORB"); t = t[cur(t) if which == "cur" else frozen(t)].copy()
t["cosig_net"] = t.cosig_confirm_n - t.cosig_oppose_n
t["abs_week_gap_atr"] = t.week_gap_atr.abs()
t["cost_R"] = (t.spread_pips + 0.3) / t.risk_pips
t["beyond_over_sig"] = t.break_close_beyond_pips / t.sig_range_pips
t["beyond_over_stop"] = t.break_close_beyond_pips / t.risk_pips
rows = []
skip = ("level", "entry", "stop", "target", "R", "win", "month")
for f in t.columns:
    if f.startswith("post_") or f in skip or t[f].dtype.kind not in "fi" or t[f].nunique() < 2: continue
    d = {}; mono = 0; rho = []
    for p in PAIRS:
        s = t[t.pair == p]; x = s[f]; ok = x.notna()
        if ok.sum() < 30: continue
        if x.nunique() <= 4:
            lo = s.R[ok & (x == x.min())]; hi = s.R[ok & (x == x.max())]
            if len(lo) < 8 or len(hi) < 8: continue
            d[p] = hi.mean() - lo.mean()
        else:
            q = pd.qcut(x[ok].rank(method="first"), 3, labels=False); g = s.R[ok].groupby(q).mean()
            d[p] = g[2] - g[0]; mono += int((g[1] - g[0]) * (g[2] - g[1]) > 0)
        rho.append(s.R[ok].rank().corr(x[ok].rank()))
    if len(d) < 5: continue
    v = np.array(list(d.values())); pos = (v > 0).sum()
    rows.append(dict(feat=f, pos=pos, agree=max(pos, 5 - pos), mean_diff=v.mean(), mono=mono, rho=np.mean(rho), **{p[:6]: round(d[p], 3) for p in PAIRS}))
r = pd.DataFrame(rows); r["absd"] = r.mean_diff.abs(); r = r.sort_values(["agree", "absd"], ascending=False).drop(columns="absd")
print(which, "n trades", len(t), "features scanned", len(r), "| 5/5:", (r.agree == 5).sum(), "(chance %.1f)" % (len(r) / 16), "| >=4/5:", (r.agree >= 4).sum(), "(chance %.1f)" % (len(r) * 0.375))
print(r[r.agree >= 4].round(3).to_string(index=False))
