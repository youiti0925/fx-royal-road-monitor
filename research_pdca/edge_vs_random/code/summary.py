"""prints the counts and the flagged rows of tables/edge_rows.csv"""
from pathlib import Path
import numpy as np
import pandas as pd

d = pd.read_csv(Path(__file__).resolve().parents[1] / "tables/edge_rows.csv", encoding="utf-8-sig").fillna({"reading": "", "part": "", "verdict": ""})
pd.set_option("display.width", 300)
key = ["section", "list", "reading", "part", "size"]
print("lines", len(d), "row groups", len(d[key].drop_duplicates()), "with entries", int((d.n > 0).sum()), "eligible", int(d.eligible.sum()))
diag = d[(d.eligible == 1) & d.measure.str.endswith("nocost")]
e = d[(d.eligible == 1) & ~d.measure.str.endswith("nocost")].copy()
# identical tests (same numbers) counted once
e["sig"] = [f"{a}|{b}|{c!r}|{d_!r}" for a, b, c, d_ in zip(e.measure, e.n, e.value, e.baseline)]
u = e.drop_duplicates("sig")
for s, x in u.groupby("section"):
    print(s, "distinct eligible tests", len(x), "expected by chance", round(len(x) * .01, 1), "edge", int((x.verdict == "edge").sum()),
          "worse", int((x.verdict == "worse").sum()), "edge&p_week<=.01", int(((x.verdict == "edge") & (x.p_week <= .01)).sum()),
          "worse&p_week", int(((x.verdict == "worse") & (x.p_week <= .01)).sum()))
print("all", len(u), round(len(u) * .01, 1), u.verdict.value_counts().to_dict(), "both p", u[(u.p_week <= .01)].verdict.value_counts().to_dict())
cols = key + ["measure", "n_y1", "n_y2", "per_week", "value", "baseline", "diff", "diff_y1", "diff_y2", "p", "p_week"]
f = u[u.verdict != ""].sort_values(["verdict", "p_week"])
for v in ("edge", "worse"):
    x = f[(f.verdict == v) & (f.p_week <= .01)]
    print("=====", v, "p_week<=.01", len(x))
    print(x[cols].round(3).to_string(index=False))

print("===== sym flags, with the spread added back (diagnostic)")
k = key + ["measure"]
g = diag.assign(measure=diag.measure.str.replace("_nocost", ""))[k + ["diff", "p", "p_week", "verdict"]]
x = f[f.measure.str.startswith("sym") & (f.p_week <= .01)].merge(g, on=k, suffixes=("", "_nc"))
print(x[k + ["diff", "p_week", "diff_nc", "p_week_nc", "verdict", "verdict_nc"]].round(3).to_string(index=False))
