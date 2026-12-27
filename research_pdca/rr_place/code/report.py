"""python -B report.py : plain lines. EXPERIMENT."""
import numpy as np, pandas as pd
from common import RR, NAME, ENTRIES
T = RR / "tables"
JA = {"big": "big (大きい波)", "small": "small (小さい版)", "tiny": "tiny (もっと小さい版)"}
out, cmp_ = [], []
for size in ("big", "small", "tiny"):
    r = pd.read_csv(T / f"rows_{size}.csv", dtype={"year": str}); h = pd.read_csv(T / f"halves_{size}.csv"); n = pd.read_csv(T / f"noplace_{size}.csv")
    out.append(f"## {JA[size]}")
    for q in n.itertuples():
        out.append(f"signals {q.entry} {q.target}: year1 {q.signals1} (no place {q.year1}), year2 {q.signals2} (no place {q.year2})")
    for (e, k, x), g in r.groupby(["entry", "target", "exit"], sort=False):
        for grp in ("taken", "refused"):
            for q in g[g.group == grp].itertuples():
                out.append(f"{NAME[e]} {k} {x}{' (BE: NOT in materials, AI assumption)' if x == 'BE' else ''} {grp.upper()} year {q.year}: {q.trades} trades, {q.wins}W {q.losses}L ({q.win_pct}%), "
                           f"net {q.net_pips:+.0f} pips ({q.yen:+,.0f} yen), avg/trade {q.avg_pips:+}, avg win {q.avg_win} / loss {q.avg_loss}, median stop {q.median_stop} / target {q.median_target} pips, "
                           f"median RR {q.median_rr}, break-even win {q.breakeven_win_pct}%, {q.per_day}/day {q.per_week}/week, without top5 {q.without_top5:+.0f}, end {q.end_exits}, BE {q.be_exits}, "
                           f"random mean {q.rand_mean:+.0f} p95 {q.rand_p95:+.0f} p {q.p}")
            y = h[(h.entry == e) & (h.target == k) & (h.exit == x) & (h.group == grp)]
            out.append(f"  half-years {grp}: " + " / ".join(f"{v.start}: {v.trades}t {v.wins}W {v.net_pips:+.0f}" for v in y.itertuples()))
        a = g.set_index(["group", "year"]).avg_pips
        beats = all(a.get(("taken", y)) > a.get(("refused", y)) for y in ("1", "2"))
        cmp_.append(f"{size} {e} {k} {x}: taken avg y1 {a.get(('taken','1'))} y2 {a.get(('taken','2'))} | refused y1 {a.get(('refused','1'))} y2 {a.get(('refused','2'))} | beats both years: {'YES' if beats else 'no'}")
    for q in r[(r.group == "taken") & (r.exit == "plain") & (r.year == "1+2")].itertuples():
        v = r[(r.entry == q.entry) & (r.target == q.target) & (r.group == "taken") & (r.exit == "plain") & r.year.isin(["1", "2"])].net_pips.values
        cmp_.append(f"CHANCE {size} {q.entry} {q.target}: net {q.net_pips:+.0f} (y1 {v[0]:+.0f} y2 {v[1]:+.0f}) p {q.p} -> {'DISTINGUISHABLE' if q.p < .05 / 24 and (v > 0).all() else 'no'}")
(T / "report_lines.txt").write_text("\n".join(out + ["## comparisons"] + cmp_) + "\n")
print("\n".join(cmp_))
