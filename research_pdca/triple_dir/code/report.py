"""python -B report.py : plain lines. EXPERIMENT."""
from pathlib import Path
import numpy as np, pandas as pd
T = Path(__file__).resolve().parents[1] / "tables"
out = []; pos = []; sig = []; cells = nominal = 0
for size, ja in (("small", "小さい版 (target: several a day)"), ("big", "大きい波 (target: about 1 a week)")):
    r = pd.read_csv(T / f"rows_{size}.csv", dtype={"year": str}); h = pd.read_csv(T / f"halves_{size}.csv")
    z = pd.read_csv(T / f"trades_{size}.csv"); w = pd.read_csv(T / f"wcross_{size}.csv")
    out.append(f"## {ja}")
    for (e, x), g in r.groupby(["entry", "row"], sort=False):
        for q in g.itertuples():
            head = f"{size} {e}{' (AI assumption)' if e == 'E1' else ''} {x} year {q.year}: "
            if q.trades == 0: out.append(head + "0 trades"); continue
            out.append(head + f"{q.trades} trades, {int(q.wins)} wins {int(q.losses)} losses, win {q.win_pct}%, net {q.net_pips:+.0f} pips ({q.net_pips*100:+,.0f} yen), avg win {q.avg_win} / avg loss {q.avg_loss}, "
                       f"{q.per_week}/week, without top5 {q.without_top5:+.0f}, random mean {q.rand_mean:+.0f} p95 {q.rand_p95:+.0f} p {q.p}")
        y = h[(h["entry"] == e) & (h["row"] == x)]
        out.append("  half-years: " + " / ".join(f"{v.start}: {v.trades}t {v.wins}W {v.net_pips:+.0f}" for v in y.itertuples()))
        t = g[g.year == "1+2"].iloc[0]; cells += 1
        if t.trades:
            nominal += t.p < .05
            if (y.net_pips > 0).all(): pos.append(f"{size} {e} {x} (net {t.net_pips:+.0f}, {t.trades}t, p {t.p})")
            if t.p < .05 / 48 and (g[g.year != "1+2"].net_pips > 0).all(): sig.append(f"{size} {e} {x}")
    out.append(f"## {size}: no-filter trades split by the state at entry (same trades, no refiltering)")
    for e, g in z[z["row"] == "none"].groupby("entry_type", sort=False):
        for d in ("D1", "D2", "D3"):
            for y in (1, 2, 0):
                s = g if y == 0 else g[g.year == y]
                out.append(f"{size} {e} {d} year {y or '1+2'}: " + " | ".join(
                    f"{n} {len(a)}t {int((a.pips>0).sum())}W net {a.pips.sum():+.0f} ({a.pips.mean() if len(a) else 0:+.1f}/t)" for n, v in (("with", 1), ("against", -1), ("none", 0)) for a in [s[s[d] == v]]))
    out.append(f"## {size}: overlap of W with D1")
    for e in ("E1", "E2a", "E2"):
        a = z[(z["row"] == "W") & (z.entry_type == e)]
        out.append(f"{size} {e} W-row trades {len(a)}: " + ", ".join(f"{n} by D1 {int((a.D1==v).sum())} (net {a[a.D1==v].pips.sum():+.0f})" for n, v in (("with", 1), ("against", -1), ("none", 0))))
        c = w[w.entry == e]
        out.append(f"{size} {e} no-filter trades: " + " | ".join(
            f"D1 {n}: W keeps {int(((c.D1==v)&(c.w=='keep')).sum())} (net {c[(c.D1==v)&(c.w=='keep')].pips.sum():+.0f}), W drops {int(((c.D1==v)&(c.w=='drop')).sum())} (net {c[(c.D1==v)&(c.w=='drop')].pips.sum():+.0f})"
            for n, v in (("with", 1), ("against", -1), ("none", 0))))
out += ["## summary", f"row cells (both years) {cells}; p<0.05 in {nominal} (about {cells*.05:.1f} expected by luck)",
        "positive in all four half-years: " + ("; ".join(pos) or "none"), "distinguishable from chance (p<0.05/48 and both years +): " + ("; ".join(sig) or "none")]
(T / "report_lines.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
