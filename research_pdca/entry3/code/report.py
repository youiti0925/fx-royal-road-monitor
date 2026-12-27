"""python -B report.py : plain lines + description of matched shapes. EXPERIMENT."""
import numpy as np, pandas as pd
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "tables"
JA = {"big": "大きい波", "small": "小さい版", "tiny": "もっと小さい版"}
out = []
for size in ("big", "small", "tiny"):
    r = pd.read_csv(T / f"rows_{size}.csv"); h = pd.read_csv(T / f"halves_{size}.csv"); tr = pd.read_csv(T / f"trades_{size}.csv")
    out.append(f"## {JA[size]} ({size})")
    for (e, g), x in r.groupby(["entry", "target"], sort=False):
        for q in x.itertuples():
            out.append(f"{e}{' (AI assumption)' if e == 'E1' else ''} x {g} year {q.year}: {q.trades} trades, {q.wins}W {q.losses}L ({q.win_pct}%), net {q.net_pips:+.0f} pips ({q.yen:+,.0f} yen), "
                       f"gross {q.gross_pips:+.0f}, cost {q.cost_pips:.0f}, avg win {q.avg_win} / loss {q.avg_loss}, median stop {q.median_stop}, median RR {q.median_rr}, no target {q.no_target}, "
                       f"break-even win {q.breakeven_win_pct}%, {q.per_day}/day {q.per_week}/week, without top5 {q.without_top5:+.0f}, random mean {q.rand_mean:+.0f} p95 {q.rand_p95:+.0f} p {q.p}")
        y = h[(h.entry == e) & (h.target == g)]
        out.append("  half-years: " + " / ".join(f"{v.start}: {v.trades}t {v.wins}W {v.net_pips:+.0f}" for v in y.itertuples()))
    # description only (uses later information)
    k = ["side", "first_low_bar"]
    for g in ("MM", "Q7"):
        a = tr[(tr.entry == "E1") & (tr.tgt == g)]
        e2a = tr[(tr.entry == "E2a") & (tr.tgt == g)]; e2 = tr[(tr.entry == "E2") & (tr.tgt == g)]
        later = set(map(tuple, e2a[k].values))
        yes = a[[tuple(v) in later for v in a[k].values]]; no = a.drop(yes.index)
        out.append(f"description {g}: E1 where the same shape later gave E2a: {len(yes)}t {(yes.pips > 0).sum()}W {yes.pips.sum():+.0f}; where it never did: {len(no)}t {(no.pips > 0).sum()}W {no.pips.sum():+.0f}")
        m = a.drop_duplicates(k).merge(e2.drop_duplicates(k), on=k, suffixes=("_1", "_2"))
        if len(m):
            out.append(f"description {g}: same shapes traded by E1 and E2: {len(m)}; E1 {(m.pips_1 > 0).sum()}W {m.pips_1.sum():+.0f} (median stop {m.stop_pips_1.median():.1f}), E2 {(m.pips_2 > 0).sum()}W {m.pips_2.sum():+.0f} (median stop {m.stop_pips_2.median():.1f})")
(T / "report_lines.txt").write_text("\n".join(out) + "\n")
print("\n".join(l for l in out if l.startswith(("##", "desc", "  half"))))
