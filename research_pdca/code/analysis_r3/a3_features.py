"""Round 3 (a): binned loss decomposition, TRAIN only, CURRENT rules (SWEEP+R1-S1+R2-S2, ORB+R1-O2+R2-O1)."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis_r2"))
import numpy as np, pandas as pd
from a2_features import load, NUM, CAT
from common3 import wilson
def row(g):
    R = g.post_R.values; w = R > 0; lo, hi = wilson(w.sum(), len(R))
    return pd.Series({"n": len(g), "win%": w.mean()*100, "w_lo": lo, "w_hi": hi, "meanR": R.mean(), "sumR": R.sum(),
                      "R22": R[g.year.values == 2022].mean() if (g.year == 2022).any() else np.nan,
                      "R23": R[g.year.values == 2023].mean() if (g.year == 2023).any() else np.nan})
nb = 0
for name in ("SWEEP_R2-S2", "ORB_R2-O1"):
    d = load(name); d["event_cat"] = d.event.astype(str)
    print(f"\n######## {name} TRAIN n={len(d)} meanR={d.post_R.mean():+.3f} win%={(d.post_R>0).mean()*100:.1f}")
    W, L = d[d.post_R > 0], d[d.post_R <= 0]
    print("\nwinners vs losers, medians:")
    print(pd.DataFrame({"win": W[NUM].median(), "lose": L[NUM].median()}).round(2).T.to_string())
    for c in CAT + ["event_cat"]:
        t = d.groupby(d[c].fillna(-99)).apply(row).round(3); nb += len(t); print(f"\n-- {c}"); print(t.to_string())
    for c in NUM:
        x = d[c]
        if x.notna().sum() < 30: continue
        t = d.groupby(pd.qcut(x, 3, duplicates="drop"), observed=True).apply(row).round(3); nb += len(t)
        print(f"\n-- {c} (terciles) NaN={x.isna().sum()}"); print(t.to_string())
print(f"\nfeatures per method: {len(CAT)+len(NUM)+1}; bins printed in total: {nb}")
