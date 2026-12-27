"""python -B report.py : plain lines. EXPERIMENT."""
import numpy as np, pandas as pd
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "tables"
JA = {"big": "大きい波", "small": "小さい版", "tiny": "もっと小さい版"}
out = []
for size in ("big", "small", "tiny"):
    r = pd.read_csv(T / f"rows_{size}.csv"); h = pd.read_csv(T / f"halves_{size}.csv")
    out.append(f"## {JA[size]} ({size})")
    for (e, x), g in r.groupby(["entry", "exit"], sort=False):
        for q in g.itertuples():
            head = f"{e}{' (AI assumption)' if e == 'E1' else ''} x {x} year {q.year}: {q.trades} trades, {int(q.wins)}W {int(q.losses)}L, net {q.net_pips:+.0f} pips ({q.net_pips * 100:+,.0f} yen), reached 1x stop {q.reached_1x:.0f}, gave back {q.gave_back:.0f}"
            if x != "HOLD_on_RC_entries":
                head += (f", win {q.win_pct}%, avg win {q.avg_win} / loss {q.avg_loss}, largest win {q.largest_win if q.wins else 'none'}, median hold {q.median_hold_h} h, winners ran mean {q.win_mfe_mean_x}x / median {q.win_mfe_med_x}x stop, "
                         f"break-even win {q.breakeven_win_pct}%, {q.per_day}/day {q.per_week}/week, without top5 {q.without_top5:+.0f}, random mean {q.rand_mean:+.0f} p95 {q.rand_p95:+.0f} p {q.p}")
            out.append(head)
        y = h[(h.entry == e) & (h.exit == x)]
        if len(y): out.append("  half-years: " + " / ".join(f"{v.start}: {v.trades}t {v.wins}W {v.net_pips:+.0f}" for v in y.itertuples()))
(T / "report_lines.txt").write_text("\n".join(out) + "\n")
