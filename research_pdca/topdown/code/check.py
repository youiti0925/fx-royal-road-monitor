"""EXPERIMENT (実験). Cut-off-history check: every traded signal rebuilt with all data from its decision time on removed."""
from run import *

m, m5 = load()
W = World()
t = pd.read_csv(HERE / "tables/trades.csv")
keys = sorted({(r.entry_jst, 1 if r.side == "buy" else -1, r.entry_type, v) for r in t.itertuples() for v in (["S", "H"] if r.version == "S+H" else [r.version])})
cache, bad, out = {}, 0, []
for when, s, et, v in keys:
    x = next(q for q in W.sig[v] if q["v"] == et and q["s"] == s and jst(q["when"]) == when)
    if x["T"] not in cache:
        cut = m5[m5.t < x["T"]].reset_index(drop=True)
        assert cut.t.max() < x["T"]
        _, S = prepare(cut); cache[x["T"]] = (S, legs_of(S))
    S, legs = cache[x["T"]]
    got = [q for q in generate2(S, legs, body=1.0 if v == "S" else 0.5)[0] if q["v"] == et and q["s"] == s and q["T"] == x["T"]]
    same = len(got) == 1 and all(np.isclose(got[0][k], x[k]) for k in ("neck", "stop", "T1m", "H", "L")) and got[0]["lows"] == x["lows"]
    bad += not same
    out.append(dict(entry_jst=when, side=s, entry=et, version=v, identical=bool(same)))
pd.DataFrame(out).to_csv(HERE / "tables/cutoff_check.csv", index=False)
print("cut-off check: signals", len(keys), "mismatches", bad)
