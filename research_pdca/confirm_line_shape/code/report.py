"""python -B report.py : plain lines and the three PREREG conditions (primary C1 only). Written before the new period was run."""
import numpy as np, pandas as pd
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "tables"
NAME = {"E1": "C1 (E1)", "E2a": "C2 (E2a)", "E2": "C3 (E2)"}
out = []
for size in ("small", "tiny"):
    r = pd.read_csv(T / f"new_rows_{size}.csv", dtype={"year": str}); q = pd.read_csv(T / f"new_quarters_{size}.csv")
    for (e, x), g in r.groupby(["entry", "row"], sort=False):
        a = g[g.year == "1+2"].iloc[0]; h1 = g[g.year == "1"].iloc[0]; h2 = g[g.year == "2"].iloc[0]
        role = "PRIMARY" if (size, e, x) == ("small", "E1", "RC+N+W") else "side, decides nothing"
        out.append(f"[{role}] {size} {NAME[e]} {x}: {a.trades} trades, {int(a.wins)} wins, {int(a.losses)} losses, win {a.win_pct}%, net {a.net_pips:+.1f} pips = {a.net_pips * 100:+,.0f} yen (10,000 units), "
                   f"avg win {a.avg_win}, avg loss {a.avg_loss}, largest loss {a.largest_loss}, {a.per_day}/day {a.per_week}/week, without 5 largest {a.without_top5:+.1f}, "
                   f"random mean {a.rand_mean:+.1f} p95 {a.rand_p95:+.1f} p {a.p}; first half {h1.trades}t {h1.net_pips:+.1f}, second half {h2.trades}t {h2.net_pips:+.1f}; exits {a.how}")
        y = q[(q["entry"] == e) & (q["row"] == x)]
        out.append("    quarters: " + " / ".join(f"{v.quarter}: {v.trades}t {v.wins}W {v.net_pips:+.1f}" for v in y.itertuples()))
        if role == "PRIMARY":
            c = [("1 total pips > 0", a.net_pips > 0), ("2 above random 95th percentile (p < 0.05)", a.net_pips > a.rand_p95 and a.p < 0.05),
                 ("3 both halves positive", h1.net_pips > 0 and h2.net_pips > 0)]
            out += [f"    condition {k}: {'met' if v else 'NOT met'}" for k, v in c]
            out.append("    VERDICT: " + ("PASS" if all(v for _, v in c) else "FAIL"))
(T / "report_lines.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
