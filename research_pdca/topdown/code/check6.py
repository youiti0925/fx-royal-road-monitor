"""EXPERIMENT (実験). Cut-off check: 30 random traded signals per scale rebuilt with data from the decision time on removed. python -B check6.py D|B|S"""
from run6 import *

sc = sys.argv[1]
W = World(sc)
t = pd.read_csv(TAB / f"trades_{sc}.csv")
keys = sorted({(r.entry_jst, 1 if r.side == "buy" else -1, r.entry_type, v) for r in t.itertuples() for v in (["S", "H"] if r.version == "S+H" else [r.version])})
pick = np.sort(np.random.default_rng(SEED).choice(len(keys), min(30, len(keys)), replace=False))
bad, out, cache = 0, [], {}
for q in pick:
    when, s, et, v = keys[q]
    x = next(u for u in W.sig[v] if u["v"] == et and u["s"] == s and jst(u["when"]) == when)
    if x["T"] not in cache:
        cut = W.m5[W.m5.t < x["T"]].reset_index(drop=True)
        assert cut.t.max() < x["T"]
        cache[x["T"]] = build(cut, sc)
    got = [u for u in generate6(cache[x["T"]], 1.0 if v == "S" else 0.5) if u["v"] == et and u["s"] == s and u["T"] == x["T"]]
    same = (len(got) == 1 and all(np.isclose(got[0][k], x[k]) for k in ("neck", "stop", "T1m", "H", "L"))
            and got[0]["lows"] == x["lows"] and got[0]["trend_ok"] == x["trend_ok"])
    bad += not same
    out.append(dict(entry_jst=when, side=s, entry=et, version=v, identical=bool(same)))
pd.DataFrame(out).to_csv(TAB / f"cutoff_{sc}.csv", index=False)
print(sc, "cut-off check: signals", len(pick), "of", len(keys), "mismatches", bad)
