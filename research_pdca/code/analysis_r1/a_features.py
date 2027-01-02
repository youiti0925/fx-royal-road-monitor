"""Round 1 (a): univariate binned loss decomposition on TRAIN only."""
import sys, numpy as np, pandas as pd
from pathlib import Path
OUT = Path(__file__).resolve().parents[2] / "out"
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
NUM = ["spread_pips","spread_ratio","atr14_pips","atr14_pctile","prev_range_pips","prev_range_pctile","asia_width_pips",
 "asia_width_pctile","pierce_pips","close_back_inside_pips","sig_range_pips","sig_body_frac","sig_rejection_wick_frac",
 "stop_pips","stop_atr","target_pips","rr","h4_sma20_slope","h4_vs_sma20","h4_vs_sma75","d1_sma20_slope","d1_vs_sma20","d1_vs_sma75",
 "round50_dist_entry_pips","round50_dist_level_pips","min_since_london_open","rv30_pips","week_gap_pips"]
CAT = ["hour","weekday","month","side_name","sig_body_with_trade","h4_trend","h4_trade_align","h4_vs_sma75_align","d1_trend",
 "d1_trade_align","d1_vs_sma75_align","level_touches_before","prev_day_dir","prev_day_dir_align"]
def boot(x, n=2000, seed=1):
    x = np.asarray(x); 
    if len(x) < 5: return (np.nan, np.nan)
    r = np.random.default_rng(seed).integers(0, len(x), (n, len(x)))
    return tuple(np.percentile(x[r].mean(1), [2.5, 97.5]))
def row(g):
    lo, hi = boot(g.post_R.values)
    return pd.Series({"n": len(g), "win%": (g.post_pips > 0).mean()*100, "meanR": g.post_R.mean(), "lo": lo, "hi": hi,
                      "sumR": g.post_R.sum(), "pips": g.post_pips.mean()})
for m in ("SWEEP", "ORB"):
    d = pd.read_csv(OUT / f"trades_{m}_TRAIN.csv", parse_dates=["entry_time","signal_bar","post_exit_time"])
    d["year"] = d.entry_time.dt.year
    print(f"\n######## {m} TRAIN n={len(d)} meanR={d.post_R.mean():+.3f}")
    for c in CAT + ["year"]:
        print(f"\n-- {c}"); print(d.groupby(d[c].fillna(-99)).apply(row).round(3).to_string())
    for c in NUM:
        x = d[c]
        if x.notna().sum() < 30: continue
        try: b = pd.qcut(x, 4, duplicates="drop")
        except Exception: continue
        print(f"\n-- {c} (quartiles) NaN={x.isna().sum()}"); print(d.groupby(b, observed=True).apply(row).round(3).to_string())
        # split-half stability: tercile mean R per year
        t = pd.qcut(x, 3, duplicates="drop")
        print(d.groupby([t, "year"], observed=True).post_R.agg(["size","mean"]).round(3).unstack().to_string())
