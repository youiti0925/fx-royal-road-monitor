import sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "experiment_1y/code"))
from own import load, ROOT
import numpy as np, pandas as pd
import more as M
part = int(sys.argv[1])
m = load()
m1 = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))[["t","o","h","l","c","ac"]]
th = pd.concat([pd.read_csv(ROOT / f"research_pdca/zone_year2/tables/trades_y{y}.csv") for y in (1, 2)])
th = th[(th.exit == "fixed") & (th.cost == 0.4) & (th.row == "E2 push s786")].copy()
th["time"] = pd.to_datetime(th.time)
th = th.sort_values("time").sample(44, random_state=7).sort_values("time")
t0 = time.time(); n = 0; bad = []
for r in th.iloc[part::2].itertuples():
    if time.time() - t0 > 560: break
    mk = M.D.Market(m1=m1[m1.t < r.time])
    z = M.zone_entries(mk)
    q = z[(z.kind == "E2") & (z.wave == "push") & (z.stopread == "s786") & (z.time == r.time) & (z.s == r.side) & (z.ladder == r.ladder)]
    n += 1
    if len(q) != 1: bad.append((str(r.time), r.ladder, len(q)))
print("part", part, "theirs-truncated checked", n, "mismatch", len(bad), bad, flush=True)
