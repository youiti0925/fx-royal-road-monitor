import sys, pickle
sys.dont_write_bytecode = True
from pathlib import Path
from own import *
S = Path(sys.argv[1])
D = Data(load()); vis = all_visits(D)
pickle.dump((D, vis), open(S / "vis.pkl", "wb"))
W = Walk(D)
theirs = pd.read_csv(ROOT / "research_pdca/zone_year2/tables/trades_y1.csv"), pd.read_csv(ROOT / "research_pdca/zone_year2/tables/trades_y2.csv")
th = pd.concat(theirs); th = th[(th.exit == "fixed") & (th.cost == 0.4)]; th["time"] = pd.to_datetime(th.time)
for read, name in (("s786", "E2 push s786"), ("sstart", "E2 push sstart")):
    d = rows_for(vis, "E2", read)
    for y in (1, 2):
        x = d[d.year == y]; t = th[(th.year == y) & (th.row == name)]
        k = x.merge(t, left_on=["time", "s"], right_on=["time", "side"], how="outer", indicator=True)
        print(name, "Y%d" % y, "mine", len(x), "theirs", len(t), k._merge.value_counts().to_dict())
        c = W.table(x, mode="close")
        print("  my walk, close fill :", line(c))
        both = c.merge(t[["time", "side", "value"]], left_on=["time", "s"], right_on=["time", "side"])
        print("  max |pips diff| on matched", round((both.pips - both.value).abs().max(), 3), " n diff>0.2:", int(((both.pips - both.value).abs() > .2).sum()))
        for r in k[k._merge != "both"].itertuples(): print("   ", r._merge, r.time, r.s, r.side, r.value)
