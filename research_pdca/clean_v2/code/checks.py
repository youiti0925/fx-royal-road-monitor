"""python -B checks.py : truncation (look-ahead) test of v2, same-bar ties, wave sanity. Data < 2024-02-01."""
import v2, own, pandas as pd
W = v2.World(); E = W.entries(v2.V2)
for r in E.itertuples():
    b = r.bar
    assert b["a"] < b["z"] and W.D.B["M15"]["start"][b["ti"]] < W.D.B["M15"]["start"][b["u"]]
load = own.load
for cut in ("2022-09-07 11:07", "2023-06-14 03:22"):
    own.load = lambda: load().pipe(lambda m: m[m.t < pd.Timestamp(cut)].reset_index(drop=True))
    F = v2.World().entries(v2.V2); c = pd.Timestamp(cut) - pd.Timedelta("20D")
    A = {(t, s, h) for t, s, h in zip(E.time, E.s, E.htf) if t < c}; B = {(t, s, h) for t, s, h in zip(F.time, F.s, F.htf) if t < c}
    print("cut", cut, "full", len(A), "truncated", len(B), "differ", len(A ^ B))
own.load = load
# same-bar ties: old (H1 wins) vs only h4tie
_, a = W.trades(v2.OLD); _, b = W.trades(frozenset(["h4tie"]))
j = a.merge(b, on=["exit", "year", "time", "s"], suffixes=("_h1", "_h4"))
j = j[j.htf_h1 != j.htf_h4]
print(j.groupby(["exit", "year"])[["pips_h1", "pips_h4"]].agg(["size", "sum"]).round())
