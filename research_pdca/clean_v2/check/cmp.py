import pandas as pd, numpy as np
from pathlib import Path
P = Path(__file__).parent
mine = pd.read_csv(P/"my_trades.csv", parse_dates=["T"])
th = pd.read_csv(P.parent/"tables/trades_v2.csv", parse_dates=["time"])
for X in ("X0","X1","X2"):
    a = mine.dropna(subset=[X]); b = th[th.exit==X]
    m = a.merge(b, left_on=["T","s"], right_on=["time","s"], how="outer", suffixes=("","_th"), indicator=True)
    for y in (1,2):
        both = m[(m._merge=="both")&(m.year_th==y)]; mo = m[(m._merge=="left_only")&(m.year==y)]; to = m[(m._merge=="right_only")&(m.year_th==y)]
        diff = both[(both[X]-both.pips).abs()>.15]
        print(X,y,"match",len(both),"mine only",len(mo),"theirs only",len(to),"pip diffs",len(diff),
              "matched pips mine %.0f theirs %.0f"%(both[X].sum(),both.pips.sum()))
        for _,r in mo.iterrows(): print("   mine only", r["T"], r.s, r.tf, round(r[X],1))
        for _,r in to.iterrows(): print("   theirs only", r.time, r.s, r.htf, r.pips)
        for _,r in diff.iterrows(): print("   diff", r["T"], r.s, r.tf, r.htf, "mine", round(r[X],1), "theirs", r.pips, "end", r.end, "start", r.start)
