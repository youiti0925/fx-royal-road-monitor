"""python -B report.py : plain lines. EXPERIMENT."""
import numpy as np, pandas as pd
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "tables"
JA = {"big": "大きい波", "small": "小さい版", "tiny": "もっと小さい版"}
out, pos, sig, nominal, cells = [], [], [], 0, 0
for size in ("big", "small", "tiny"):
    r = pd.read_csv(T / f"rows_{size}.csv"); h = pd.read_csv(T / f"halves_{size}.csv")
    out.append(f"## {JA[size]} ({size})")
    for (e, x), g in r.groupby(["entry", "row"], sort=False):
        for q in g.itertuples():
            out.append(f"{e}{' (AI assumption)' if e == 'E1' else ''} {x} year {q.year}: {q.trades}t {int(q.wins)}W {int(q.losses)}L win {q.win_pct}% net {q.net_pips:+.0f} pips ({q.net_pips * 100:+,.0f} yen), "
                       f"avg win {q.avg_win} / avg loss {q.avg_loss}, largest loss {q.largest_loss}, median N distance {q.med_nd} (<=1 pip: {q.nd_le1:.0f}; initial stop {q.med_stopd}), "
                       f"gave back {q.gave_back:.0f} (vs initial stop) / {q.gave_back_n:.0f} (vs N), {q.per_day}/day {q.per_week}/week, without top5 {q.without_top5:+.0f}, "
                       f"random mean {q.rand_mean:+.0f} p95 {q.rand_p95:+.0f} p {q.p}, exits {q.how}")
        y = h[(h["entry"] == e) & (h["row"] == x)]
        out.append("  half-years: " + " / ".join(f"{v.start}: {v.trades}t {v.wins}W {v.net_pips:+.0f}" for v in y.itertuples()))
        t = g[g.year == "1+2"].iloc[0]; cells += 1
        nominal += t.p < .05
        if (y.net_pips > 0).all(): pos.append(f"{size} {e} {x} (net {t.net_pips:+.0f}, {t.trades}t, p {t.p})")
        if t.p < .05 / 84 and (g[g.year != "1+2"].net_pips > 0).all(): sig.append(f"{size} {e} {x}")
out += ["## summary", f"row cells (both years) {cells}; with p<0.05 {nominal} (about {cells * .05:.0f} expected by luck)",
        "positive in all four half-years: " + ("; ".join(pos) or "none"), "distinguishable from chance (p<0.05/84, both years +): " + ("; ".join(sig) or "none")]
(T / "report_lines.txt").write_text("\n".join(out) + "\n")
print("\n".join(out[-4:]))
