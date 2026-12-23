"""Round 2 (a): binned loss decomposition on TRAIN only, on the CURRENT rule sets
(SWEEP + R1-S1 = stop >= 12 pips; ORB + R1-O2 = no 11:00 signal bar).  Reads only *_TRAIN.csv."""
import numpy as np, pandas as pd
from pathlib import Path
OUT = Path(__file__).resolve().parents[2] / "out"
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
NUM = ["spread_pips","spread_ratio","atr14_pips","atr14_pctile","prev_range_pips","prev_range_pctile","asia_width_pips",
 "asia_width_pctile","pierce_pips","close_back_inside_pips","sig_range_pips","sig_body_frac","sig_rejection_wick_frac",
 "stop_pips","stop_atr","target_pips","rr","h4_sma20_slope","h4_vs_sma20","h4_vs_sma75","d1_sma20_slope","d1_vs_sma20","d1_vs_sma75",
 "round50_dist_entry_pips","round50_dist_level_pips","min_since_london_open","rv30_pips","week_gap_pips",
 # new, volatility-normalised (round 2)
 "pierce_atr","pierce_prange","stop_prange","asia_atr","asia_prange","sig_range_atr","cost_stop","closeback_atr","h4_slope_side","d1_slope_side","h4_vs20_side","d1_vs20_side"]
CAT = ["hour","weekday","month","side_name","sig_body_with_trade","h4_trade_align","h4_vs_sma75_align",
 "d1_trade_align","d1_vs_sma75_align","level_touches_before","prev_day_dir_align"]
def load(name):
    d = pd.read_csv(OUT / f"trades_{name}_TRAIN.csv", parse_dates=["entry_time","signal_bar","post_exit_time"])
    assert d.entry_time.max() < pd.Timestamp("2024-01-01")
    d["year"] = d.entry_time.dt.year
    d["pierce_atr"] = d.pierce_pips / d.atr14_pips; d["pierce_prange"] = d.pierce_pips / d.prev_range_pips
    d["stop_prange"] = d.stop_pips / d.prev_range_pips; d["asia_atr"] = d.asia_width_pips / d.atr14_pips
    d["asia_prange"] = d.asia_width_pips / d.prev_range_pips; d["sig_range_atr"] = d.sig_range_pips / d.atr14_pips
    d["cost_stop"] = (d.spread_pips + 0.3) / d.stop_pips; d["closeback_atr"] = d.close_back_inside_pips / d.atr14_pips
    for k in ("h4", "d1"):
        d[f"{k}_slope_side"] = d[f"{k}_sma20_slope"] * d.side; d[f"{k}_vs20_side"] = d[f"{k}_vs_sma20"] * d.side
    return d
def row(g):
    R = g.post_R.values; w = R > 0
    return pd.Series({"n": len(g), "win%": w.mean()*100, "meanR": R.mean(), "sumR": R.sum(),
                      "R22": R[g.year.values == 2022].mean() if (g.year == 2022).any() else np.nan,
                      "R23": R[g.year.values == 2023].mean() if (g.year == 2023).any() else np.nan})
if __name__ == "__main__":
    nb = 0
    for m, name in (("SWEEP", "SWEEP_R1-S1"), ("ORB", "ORB_R1-O2")):
        d = load(name)
        print(f"\n######## {name} TRAIN n={len(d)} meanR={d.post_R.mean():+.3f} win%={(d.post_R>0).mean()*100:.1f}")
        for c in CAT:
            t = d.groupby(d[c].fillna(-99)).apply(row).round(3); nb += len(t)
            print(f"\n-- {c}"); print(t.to_string())
        for c in NUM:
            x = d[c]
            if x.notna().sum() < 30: continue
            b = pd.qcut(x, 3, duplicates="drop"); t = d.groupby(b, observed=True).apply(row).round(3); nb += len(t)
            print(f"\n-- {c} (terciles) NaN={x.isna().sum()}"); print(t.to_string())
    print(f"\nfeatures per method: {len(CAT)+len(NUM)}; bins printed in total: {nb}")
