"""tables/results.md: every row in the owner's layout, one line each."""
from lib import HERE
import pandas as pd
d = pd.read_csv(HERE / "tables/results.csv")
out = ["# All 96 cells x 2 years (experiment, not a verification). 10,000 units: 1 pip = 100 yen. p = share of random-entry draws at least as good."]
last = None
for r in d.itertuples():
    head = f"{r.order} | {r.pair} | {r.kind} | {r.what} | CHoCH {'yes' if r.choch else 'no'} | {r.target}"
    if head != last: out.append(f"\n**{head}**"); last = head
    if r.entries == 0: out.append(f"- Y{r.year}: 0 entries (skipped {r.skipped})"); continue
    out.append(f"- Y{r.year}: {r.entries} entries, {int(r.wins)}W {int(r.losses)}L, {r.win_pct}% (break-even {r.breakeven_pct}%), "
               f"{r.pips:+.1f} pips, {int(r.yen):+,} yen, worst {r.worst_pips}, max DD {r.maxdd_pips}, {r.per_week}/week, {r.per_day}/day; "
               f"random mean {r.rand_mean:+.0f}, 95th {r.rand_p95:+.0f}, p {r.p}; skipped {r.skipped}")
(HERE / "tables/results.md").write_text("\n".join(out) + "\n", encoding="utf-8")
