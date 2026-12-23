"""One run of pre-registration 3. Result goes to the scratchpad until the parallel study has registered its rules."""
from exits import *
F = Path(sys.argv[1]); assert not F.exists(), "already run once"
o = []
for p in ("EURJPY", "GBPJPY"):
    P = paths(p, ["fxcm_m1_old"]); s = sim(P, 8, 30); g = s.groupby(s.index.year)
    o += [f"{p} {st(s)}", f"  year pips {g.sum().round().to_dict()} win {g.agg(lambda x: round(100*(x>0).mean())).to_dict()}"]
    o += [f"  cost {c} {st(sim(P, 8, 30, c))}" for c in (.8, 1.5)]
F.write_text("\n".join(o)); print("\n".join(o))
