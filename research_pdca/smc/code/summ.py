"""plain summaries of tables/*.csv."""
from lib import HERE
import pandas as pd
d = pd.read_csv(HERE / "tables/results.csv")
k = ["order", "pair", "kind", "what", "choch", "target"]
t = d[d.entries > 0]
print("cell-years with trades", len(t), "p<=0.05:", int((t.p <= .05).sum()), "p>=0.95:", int((t.p >= .95).sum()))
big = t[t.entries >= 20]
print("cell-years with >=20 trades", len(big), "pips>0:", int((big.pips > 0).sum()), "p<=0.05:", int((big.p <= .05).sum()), "win>breakeven:", int((big.win_pct > big.breakeven_pct).sum()))
y = d[d.entries >= 20].groupby(k).filter(lambda g: len(g) == 2)
ok = y.groupby(k).agg(a=("pips", "min"), p=("p", "max"))
print("cells >=20 both years", len(ok), "pips>0 both", int((ok.a > 0).sum()), "p<=.05 both", int(((ok.a > 0) & (ok.p <= .05)).sum()))
print("positive both years (any n>=1):")
z = d[d.entries > 0].groupby(k).filter(lambda g: len(g) == 2 and (g.pips > 0).all())
print(z[k + ["year", "entries", "wins", "losses", "win_pct", "breakeven_pct", "pips", "worst_pips", "maxdd_pips", "p", "med_stop", "med_target"]].to_string(index=False))
# pooled by dimension (sum over cells; cells share trades)
for c in ["target", "choch", "kind", "what", "pair", "order"]:
    g = t.groupby([c, "year"])[["entries", "wins", "pips", "rand_mean"]].sum()
    g["win_pct"] = (100 * g.wins / g.entries).round(1); g["pips_per_trade"] = (g.pips / g.entries).round(2); g["rand_per_trade"] = (g.rand_mean / g.entries).round(2)
    print(g.to_string())
g = pd.read_csv(HERE / "tables/grab_claim.csv")
s = g.groupby(["D_atr", "event", "line"])[["n", "away"]].sum(); s["pct"] = (100 * s.away / s.n).round(1); print(s)
z = pd.read_csv(HERE / "tables/zone_hold.csv")
s = z.groupby("kind")[["n", "held"]].sum(); s["pct"] = (100 * s.held / s.n).round(1); print(s)
