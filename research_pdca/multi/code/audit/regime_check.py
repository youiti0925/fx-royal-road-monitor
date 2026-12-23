"""Auditor: independent check of the two headline regime numbers (daily range and Asian-session width, each divided
by the pair's own TRAIN median), before 2025-07 versus from 2025-07, five development pairs.
  python regime_check.py  ->  appends to multi/out/audit/regime_check.md"""
import numpy as np
import pandas as pd
from indep import Mkt, DEV_DIR, OUT

rows, pool = [], []
for p in ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]:
    mk = Mkt(p, DEV_DIR)
    d = mk.valid
    rng = (d.h - d.l)
    h1 = mk.h1
    a = h1[h1.index.hour <= 6]
    g = a.groupby(a.index.normalize())
    asia = (g.h.max() - g.l.min())[g.size() >= 5]
    asia = asia[asia.index.isin(d.index)]
    out = {"pair": p}
    for name, s in (("range", rng), ("asia", asia)):
        med = s[(s.index >= "2022-01-01") & (s.index < "2024-01-01")].median()
        rel = s / med
        out[name + "_before"] = rel[(rel.index >= "2022-01-01") & (rel.index < "2025-07-01")].mean()
        out[name + "_late"] = rel[rel.index >= "2025-07-01"].mean()
        pool.append(pd.DataFrame({"v": rel, "k": name}))
    rows.append(out)
t = pd.DataFrame(rows).set_index("pair")
allp = pd.concat(pool)
lines = ["# Regime check (auditor): value / own TRAIN median, mean before 2025-07 vs from 2025-07", "", t.round(3).to_string(), ""]
for k in ("range", "asia"):
    v = allp[allp.k == k].v
    lines.append(f"pooled {k}: before {v[(v.index >= '2022-01-01') & (v.index < '2025-07-01')].mean():.3f}, late {v[v.index >= '2025-07-01'].mean():.3f}")
txt = "\n".join(lines) + "\n"
(OUT / "regime_check.md").write_text(txt)
print(txt)
