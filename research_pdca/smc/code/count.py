"""entry counts only (no outcome)."""
from lib import *
D = Data()
assert D.m.t.min() < pd.Timestamp("2022-02-01")
print("data", D.m.t.min(), D.m.t.max())
out = []
for name, E in rows(D):
    y1 = sum(x["time"] < SPLIT for x in E)
    out.append(dict(name, year1=y1, year2=len(E) - y1))
d = pd.DataFrame(out); d.to_csv(HERE / "tables/entry_counts.csv", index=False); print(d.to_string(index=False))
for s in (1, -1):
    for tf in ("D", "H4", "H1"):
        Z = D.zones(s, tf)
        print("zones", s, tf, {k: sum(z["kind"] == k for z in Z) for k in ("strong", "weak")}, "fvg", sum(z["fvg"] is not None for z in Z))
