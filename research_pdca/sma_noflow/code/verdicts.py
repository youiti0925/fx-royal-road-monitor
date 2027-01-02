"""Eye verdicts on the E3 boxes (typed after opening all 5 sheets; designer-AI, not the owner). 「実験」. No outcomes."""
from noflow import *
V = {**{j: "range" for j in (2, 3, 6, 7, 10, 13, 15, 16, 20, 22, 26, 27)}, **{j: "not" for j in (17, 18, 23, 25)},
     **{j: "unclear" for j in (1, 4, 5, 8, 9, 11, 12, 14, 19, 21, 24)}}
WHY = {1: "low shelf then a spike up", 2: "back and forth", 3: "flat", 4: "one wide swing up and down", 5: "V shape", 6: "flat, small bump",
       7: "long back and forth", 8: "big step swings", 9: "wide then tight", 10: "flat", 11: "two large waves", 12: "base after a crash then rise and fall",
       13: "flat", 14: "two levels", 15: "flat", 16: "back and forth", 17: "falling", 18: "two long legs", 19: "W with large legs", 20: "back and forth",
       21: "shelf then dip", 22: "long back and forth", 23: "pullback in a rise", 24: "rising waves", 25: "drifting up", 26: "back and forth", 27: "flat"}
g = pd.read_csv(HERE / "tables/e3_boxes.csv")
assert len(g) == len(V)
g.insert(1, "verdict", g.box.map(V)); g.insert(2, "why", g.box.map(WHY))
g[["box", "verdict", "why", "start", "known"]].to_csv(HERE / "tables/verdicts.csv", index=False); print(g.verdict.value_counts().to_string())
# coverage of the 12 stretches in hindsight (whole box painted, including the part before it was known)
S = State(); C = S.C; n = len(C); M = pd.read_csv(HERE / "tables/missed_coverage.csv")
for k in ("N1", "N2"):
    m = np.zeros(n, bool)
    for x in S.BX[k]:
        a, z = span(x, n); m[a:z+1] = True
    col = []
    for s in M.stretch:
        d0, d1 = s.split("..")
        a = C.searchsorted(pd.Timestamp(d0)); z = C.searchsorted(pd.Timestamp(d1) + pd.Timedelta("1D"))
        col.append(round(100 * m[a:z].mean()))
    M[f"{k}_hindsight_pct"] = col
    print(k, "hindsight >=50%:", sum(v >= 50 for v in col), col)
M.to_csv(HERE / "tables/missed_coverage.csv", index=False)
