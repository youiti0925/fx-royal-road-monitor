"""counts and the ranked table for README.md, from tables/edge2_rows.csv"""
from pathlib import Path
import pandas as pd

d = pd.read_csv(Path(__file__).resolve().parents[1] / "tables/edge2_rows.csv", encoding="utf-8-sig")
e = d[d.eligible == 1]
for name, x in (("all", e), ("without fill rate", e[e.measure != "fill"])):
    for s, y in list(x.groupby("section")) + [("total", x)]:
        print(name, s, "tests", len(y), "chance", round(len(y) * .01, 1), "edge", int((y.verdict == "edge").sum()),
              "worse", int((y.verdict == "worse").sum()))
a = d[(d.section == "A") & d.measure.isin(["next range pips", "contraction range pips"])]
print(a[a["list"].str.contains("10%")][["list", "measure", "value", "baseline"]].round(1).to_string(index=False))


def row(lst, size, ex, meas, label, verdict_note):
    r = d[(d["list"] == lst) & (d["size"] == size) & (d.exit == ex) & (d.measure == meas)].iloc[0]
    print(f"| {label} | {r.trades_y1 + r.trades_y2:.0f} ({r.trades_y1:.0f}/{r.trades_y2:.0f}) | {r.value:.3f} vs {r.baseline:.3f} "
          f"({r.diff_y1:+.2f}/{r.diff_y2:+.2f}) | {r.p_week:.3f} | {r.mean_pips:+.2f} ({r.mean_pips_y1:+.2f}/{r.mean_pips_y2:+.2f}) "
          f"| {r.total_pips_y1:+.0f}/{r.total_pips_y2:+.0f} | {r.base_pips:+.2f} | {verdict_note} |")


print()
row("contraction H4 N=32 <=20%", "H4", "2x", "R", "A contraction 4h N=32 20%, 2x (win col = net R)", "not proven")
row("contraction H4 N=32 <=20%", "H4", "1x", "R", "A same, 1x (net R)", "not proven")
row("2a zone touch H4 wave (turn)", "big", "sym2", "vs same direction", "B H4 zone touch (turn), +-2 daily ATR", "= random same side")
row("3a after new daily push low/high", "daily", "sym2", "vs same direction", "B new daily push low/high, +-2 ATR", "not proven")
row("3a after new daily push low/high", "daily", "move5", "vs same direction", "B same, hold 5 days (ATR)", "not proven")
row("1 big-wave main line", "big", "move5", "vs same direction", "B big-wave main line, hold 5 days (ATR)", "not proven")
row("1 big-wave main line", "big", "move20", "vs same direction", "B same, hold 20 days (ATR)", "year 2 loses")
row("4 every Monday in daily direction", "ref", "move20", "vs same direction", "B reference: every Monday, 20 days", "= random same side")
row("zone touch (swing) / Tokyo", "small", "sym2", "win", "C zone touch (swing), Tokyo, +-2 ATR", "differs, ~0 money")
row("zone touch (swing) / Tokyo", "small", "sym3", "win", "C same, +-3 ATR", "year 2 loses")
row("zone touch (turn) / New York", "small", "sym1", "win", "C zone touch (turn), NY, +-1 ATR", "differs, loses")
row("triangle lines", "small (M5+M1)", "2x", "R", "A triangle lines 5m+1m, 2x (net R)", "differs, loses")
row("triangle lines", "small (M5+M1)", "sym", "win", "A triangle lines 5m+1m, sym", "differs, loses")
row("contraction M15 N=32 <=10%", "M15", "1x", "R", "A contraction 15m N=32 10%, 1x (net R)", "worse than random")
