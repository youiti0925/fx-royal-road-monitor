"""python -B compound.py : compounding, concurrency and a sizing floor, from ../tables/trades.csv (added after seeing cells)."""
from pathlib import Path
import numpy as np, pandas as pd
T = Path(__file__).resolve().parents[1] / "tables"
d = pd.read_csv(T / "trades.csv", parse_dates=["time"])
d["exit"] = d.time + pd.to_timedelta(d.hours, unit="h")
rows = []
for (S, Tg, y), g in d.groupby(["S", "T", "year"]):
    e = g.sort_values("exit", kind="stable")
    open_ = max(int(((g.time <= t) & (g.exit > t)).sum()) for t in g.time)
    floor = g.pips / np.maximum(g.risk, 10.0)      # size as if the stop were at least 10 pips
    row = dict(S=S, T=Tg, year=y, totR=round(g.R.sum(), 2), totR_floor10=round(floor.sum(), 2),
               n_stop_under10=int((g.risk < 10).sum()), max_open=open_)
    for f in (0.01, 0.02):
        for tag, r in (("", e.R), ("_floor10", floor.loc[e.index])):
            c = np.r_[1.0, np.cumprod(1 + f * r.values)]
            row[f"growth{int(f*100)}{tag}_pct"] = round(100 * (c[-1] - 1), 1)
            row[f"dd{int(f*100)}{tag}_pct"] = round(100 * (1 - c / np.maximum.accumulate(c)).max(), 1)
    rows.append(row)
r = pd.DataFrame(rows); r.to_csv(T / "compound.csv", index=False)
pd.set_option("display.width", 250); print(r.to_string(index=False))
