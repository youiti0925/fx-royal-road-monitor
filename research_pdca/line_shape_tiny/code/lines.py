"""python -B lines.py : rows.csv + halves.csv as plain lines (tables/report_lines.txt)."""
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parents[1]
r = pd.read_csv(HERE / "tables/rows.csv", dtype={"year": str})
h = pd.read_csv(HERE / "tables/halves.csv")
out = []
for v in r["var"].unique():
    out.append(f"[{v}]")
    q = h[h["var"] == v]
    out.append("halves: " + ", ".join(f"H{x.half} {x.trades} trades {x.net_pips:+.0f}" for x in q.itertuples()) + (" (ALL FOUR POSITIVE)" if (q.net_pips > 0).all() else ""))
    for y, label in (("1", "year1"), ("2", "year2"), ("1+2", "both")):
        a, b, s = (r[(r["var"] == v) & (r.year == y) & (r.side == k)].iloc[0] for k in ("all", "buy", "sell"))
        out.append(f"{label}: {a.trades} trades, {a.wins}W {a.losses}L ({a.win_pct}%), net {a.net_pips:+.0f} pips (gross {a.gross_pips:+.0f}, costs {a.cost_pips:.0f}), {a.yen:+,.0f} yen, "
                   f"avg win {a.avg_win} / loss {a.avg_loss}, median stop {a.median_stop}, median RR {a.median_rr}, median hold {a.median_hold_h} h, net if cost +0.5 {a.net_cost_plus05:+.0f}, {a.per_day}/day {a.per_week}/week, without top5 {a.without_top5:+.0f}, "
                   f"buys {b.trades} {b.wins}W{b.losses}L {b.net_pips:+.0f}, sells {s.trades} {s.wins}W{s.losses}L {s.net_pips:+.0f}, random mean {a.rand_mean:+.0f} p95 {a.rand_p95:+.0f} p {a.p}")
(HERE / "tables/report_lines.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
