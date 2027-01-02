"""One-shot confirmation from PREREG.md on USDJPY 2015-2021."""
import fix
import pandas as pd
F = fix.ROOT / "research_pdca/fix/out/confirm_2015_2021.csv"
assert not F.exists(), "already run once"
_dr = pd.date_range
fix.pd.date_range = lambda a, b, freq: _dr("2015-01-05", "2021-12-31", freq=freq)
r = fix.trades("USDJPY", "fxcm_m1_old")
r.to_csv(F, index=False)
x = r[(r.fix == "TOKYO") & (r.leg == "POST")]
g, o = x[x.gotobi], x[~x.gotobi]
row = lambda n, y: {"set": n} | fix.stat(y)
t = pd.DataFrame([row("GOTOBI 2015-21", g), row("other days", o)] + [row(f"gotobi {y}", z) for y, z in g.groupby(g.day.dt.year)])
print(t.round(2).to_string())
print("diff gotobi-other t:", (g.pnl.mean() - o.pnl.mean()) / (g.pnl.var() / len(g) + o.pnl.var() / len(o)) ** .5)
