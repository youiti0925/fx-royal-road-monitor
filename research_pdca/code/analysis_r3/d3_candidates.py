"""Round 3: robustness of the candidate causes on TRAIN only (threshold smoothness, earlier rule sets, stacking, permutation)."""
from common3 import *
import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis_r2"))
from a2_features import load
rng = np.random.default_rng(3)
def line(d, lab):
    R = d.post_R.values; w = R > 0; aw = R[w].mean(); al = -R[~w].mean(); y = d.entry_time.dt.year.values
    eq = np.r_[0, np.cumsum(R)]; b = c = 0
    for x in w: c = 0 if x else c + 1; b = max(b, c)
    return {"rule": lab, "n": len(d), "per_mo": len(d) / 24, "win%": w.mean() * 100, "BE%": al / (aw + al) * 100, "meanR": R.mean(), "sumR": R.sum(), "R22": R[y == 2022].mean(), "R23": R[y == 2023].mean(),
            "q_pos": qpos(R, d.entry_time), "maxDD": (np.maximum.accumulate(eq) - eq).max(), "maxLS": b, "c0.8": ((d.post_pips - 0.5) / d.stop_pips).mean() if "post_pips" in d else np.nan}
def perm(d, mask, n=5000):
    R = d.post_R.values; obs = R[mask].mean() - R[~mask].mean(); k = mask.sum()
    sims = np.array([(lambda p: R[p[:k]].mean() - R[p[k:]].mean())(rng.permutation(len(R))) for _ in range(n)]); return obs, (np.abs(sims) >= abs(obs)).mean()
print("===== SWEEP")
for name in ("SWEEP_base", "SWEEP_R1-S1", "SWEEP_R2-S2"):
    d = load(name); d["sh"] = d.signal_bar.dt.hour
    print(f"\n-- {name}: n={len(d)} meanR={d.post_R.mean():+.3f}")
    rows = [line(d[d.sh == 15], "signal bar 15:00"), line(d[d.sh < 15], "signal bars 07-14"), line(d[d.sh == 14], "  (bar 14:00)"), line(d[d.sh == 13], "  (bar 13:00)"),
            line(d[d.d1_slope_side < 0], "trade AGAINST the D1 SMA20 slope"), line(d[d.d1_slope_side >= 0], "trade WITH the D1 SMA20 slope"), line(d[d.d1_slope_side.isna()], "  (D1 slope unknown)")]
    show(rows)
d = load("SWEEP_R2-S2"); d["sh"] = d.signal_bar.dt.hour
print("\ncurrent SWEEP: D1-slope threshold smoothness (slope x side, pips per 3 days; keep if below)")
show([line(d[(d.d1_slope_side < t) | d.d1_slope_side.isna()], f"keep slope_side < {t} (or unknown)") for t in (-20, -10, 0, 10, 20, 40)])
print("same with H4 (close vs SMA75 against the trade) and D1 close vs SMA20:")
show([line(d[d.h4_vs_sma75_align < 0], "H4 close on the far side of SMA75 (trade against)"), line(d[d.h4_vs_sma75_align > 0], "H4 with"), line(d[d.d1_vs20_side < 0], "D1 close vs SMA20 against the trade"), line(d[d.d1_vs20_side >= 0], "D1 close vs SMA20 with the trade")])
print("stacks on current:")
m15 = d.sh < 15; mD = (d.d1_slope_side < 0) | d.d1_slope_side.isna()
show([line(d, "current"), line(d[m15], "S-a: no 15:00 bar"), line(d[mD], "S-b: only against D1 slope (or unknown)"), line(d[m15 & mD], "S-a + S-b"), line(d[~m15 | ~mD], "  (removed by S-a + S-b)")])
print("permutation (two-sided): 15:00 bar vs rest: diff %+.3f p=%.3f | D1 slope against vs with: diff %+.3f p=%.3f" % (*perm(d, (d.sh == 15).values), *perm(d[d.d1_slope_side.notna()], (d[d.d1_slope_side.notna()].d1_slope_side < 0).values)))
print("by side x D1 slope:"); g = d[d.d1_slope_side.notna()].groupby(["side_name", d.d1_slope_side < 0]); print(g.post_R.agg(["size", "mean", lambda r: (r > 0).mean() * 100]).round(3).to_string())
print("by quarter, against vs with:"); print(d[d.d1_slope_side.notna()].groupby([d.entry_time.dt.to_period("Q"), d.d1_slope_side < 0]).post_R.agg(["size", "mean"]).round(2).unstack().to_string())

print("\n===== ORB")
for name in ("ORB_base", "ORB_R1-O2", "ORB_R2-O1"):
    d = load(name)
    print(f"\n-- {name}: n={len(d)} meanR={d.post_R.mean():+.3f}")
    show([line(d[d.sig_body_frac > t], f"signal-bar body > {t} of its range") for t in (0.6, 0.7, 0.75, 0.8, 0.85)] + [line(d[d.sig_body_frac <= t], f"body <= {t}") for t in (0.6, 0.7, 0.75, 0.8, 0.85)])
d = load("ORB_R2-O1")
print("permutation: body > 0.75 vs rest: diff %+.3f p=%.3f" % perm(d, (d.sig_body_frac > 0.75).values))
print("body > 0.75 by quarter:"); print(d.groupby([d.entry_time.dt.to_period("Q"), d.sig_body_frac > 0.75]).post_R.agg(["size", "mean"]).round(2).unstack().to_string())
print("big-body bars: where is the entry?  median close-beyond-edge pips, stop pips, MAE R, MFE R")
print(d.groupby(d.sig_body_frac > 0.75)[["pierce_pips", "stop_pips", "post_mae_R", "post_mfe_R", "sig_range_pips", "asia_width_pips"]].median().round(2).to_string())
d["wick_close"] = 1 - d.sig_body_frac - d.sig_rejection_wick_frac
print("alternative unit-free readings of 'bar closed at its extreme':")
d["sig_range_asia"] = d.sig_range_pips / d.asia_width_pips
for c, bins in (("sig_range_asia", [0, 0.6, 0.9, 1.3, 99]), ("sig_rejection_wick_frac", [-0.01, 0.05, 0.15, 0.3, 1])):
    g = d.groupby(pd.cut(d[c], bins), observed=True); print(c); print(pd.DataFrame({"n": g.size(), "win%": g.post_R.apply(lambda x: (x > 0).mean() * 100), "meanR": g.post_R.mean(), "R22": g.apply(lambda x: x.post_R[x.entry_time.dt.year == 2022].mean()), "R23": g.apply(lambda x: x.post_R[x.entry_time.dt.year == 2023].mean())}).round(3).to_string())
