"""One run of pre-registration 2 on USDJPY 2015-21, then fill/cost stress of the SAME rule."""
from exits import *
F = R / "research_pdca/fix/out/confirm_exit.txt"
assert not F.exists(), "already run once"
P = paths("USDJPY", ["fxcm_m1_old"]); s = sim(P, 8, 30)
o = ["2015-21 " + st(s), "years " + str(s.groupby(s.index.year).agg(["size", "sum", lambda x: round(100*(x > 0).mean(), 1)]).round(1).values.tolist())]
o.append("exits: tp %d stop %d time %d" % ((s > 7.6).sum(), (s < -30).sum(), ((s <= 7.6) & (s >= -30)).sum()))
for c in (.8, 1.5): o.append(f"cost {c} " + st(sim(P, 8, 30, c)))
# limit order needs price to trade 0.3 pip through the level to count
Q = [(d, f - .3, a, e) for d, f, a, e in P]; o.append("tp needs 0.3 pip through " + st(sim(Q, 8, 30)))
F.write_text("\n".join(o)); print("\n".join(o))
