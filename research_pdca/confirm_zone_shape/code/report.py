"""python -B report.py : the PREREG numbers and the four conditions, from tables/new_*.csv. EXPERIMENT."""
from common import *
T = HERE / "tables"
r = pd.read_csv(T / "new_rows.csv"); tr = pd.read_csv(T / "new_trades.csv"); q = pd.read_csv(T / "new_quarters.csv")
out = []


def line(label, name, band):
    x = r[(r["list"] == name) & (r.band == band) & (r.period.astype(str) == "1+2")].iloc[0]
    h = [r[(r["list"] == name) & (r.band == band) & (r.period.astype(str) == y)].iloc[0] for y in ("1", "2")]
    if not x.trades: return f"{label}: 0 trades"
    return (f"{label}: {int(x.trades)} trades, {int(x.wins)}W {int(x.losses)}L, win {x.win_pct}%, net {x.net_pips:+.1f} pips ({x.net_pips*100:+,.0f} yen), "
            f"avg win {x.avg_win} / avg loss {x.avg_loss}, largest loss {x.largest_loss}, median {x['median']}, {x.per_week}/week, without top5 {x.without_top5:+.1f}, "
            f"random mean {x.rand_mean:+.1f} p95 {x.rand_p95:+.1f} p {x.p}, halves {h[0].net_pips:+.1f} ({int(h[0].trades)}) / {h[1].net_pips:+.1f} ({int(h[1].trades)}), "
            f"without best day {x.net_without_best_jst_entry_day:+.1f} (best {x.best_jst_entry_day} {x.best_jst_entry_day_pips:+.1f}; NY entry day {x.net_without_best_ny_entry_day:+.1f}; NY exit day {x.net_without_best_ny_exit_day:+.1f})")


def quarters(name, band):
    return "; ".join(f"{a.quarter} {a.trades} ({a.wins}W {a.losses}L) {a.net_pips:+.1f}" for a in q[(q["list"] == name) & (q.band == band)].itertuples())


Z = "R3x E2a RC+N"
out.append(line("Z1 (primary)", Z, zs.ZONE)); out.append("Z1 quarters: " + quarters(Z, zs.ZONE))
x = r[(r["list"] == Z) & (r.band == zs.ZONE)].set_index(r[(r["list"] == Z) & (r.band == zs.ZONE)].period.astype(str))
a = x.loc["1+2"]
C = [("1 net > 0", a.net_pips > 0), ("2 above random 95% (p<0.05)", a.net_pips > a.rand_p95 and a.p < 0.05),
     ("3 both halves > 0", x.loc["1"].net_pips > 0 and x.loc["2"].net_pips > 0), ("4 > 0 without best day", a.net_without_best_jst_entry_day > 0)]
for k, v in C: out.append(f"condition {k}: {'met' if v else 'NOT met'}")
out.append("VERDICT: " + ("PASS" if all(v for _, v in C) else "FAIL"))
out.append(line("Z2 (secondary, decides nothing; exit RC)", "R3x E2a RC", zs.ZONE)); out.append("Z2 quarters: " + quarters("R3x E2a RC", zs.ZONE))
out.append(line("Z3 (secondary, decides nothing; entry E2)", "R3x E2 RC+N", zs.ZONE)); out.append("Z3 quarters: " + quarters("R3x E2 RC+N", zs.ZONE))
for name in ("R3x E2a RC+N", "R3x E2a RC", "R3x E2 RC+N", "R2x E2a RC+N", "R2x E2 RC+N"):
    for b in zs.BANDS + ("all",):
        if b == zs.ZONE and name.startswith("R3x"): continue
        out.append(line(f"side (decides nothing) {name} {b}", name, b))
z = tr[(tr["list"] == Z) & (tr.band == zs.ZONE)]
out.append(f"Z1 how: {z.how.value_counts().to_dict()}; top5 " + "; ".join(f"{u.entry_jst[:16]} {u.pips:+.1f}" for u in z.nlargest(5, 'pips').itertuples()))
for name, g in tr.groupby("list", sort=False):
    for lab, s in (("zone", g[g.band == zs.ZONE]), ("all", g)):
        out.append(f"holes {name} {lab}: trade spans {int(s.trade_spans_hole.sum())}, shape spans {int(s.shape_spans_hole.sum())}, wave(start..entry) spans {int(s.wave_spans_hole.sum())} of {len(s)}")
for u in z[z.trade_spans_hole | z.shape_spans_hole | z.wave_spans_hole].itertuples():
    out.append(f"  Z1 hole row: {u.entry_jst[:16]} -> {u.exit_jst[:16]} pips {u.pips:+.1f} trade {u.trade_spans_hole} shape {u.shape_spans_hole} wave {u.wave_spans_hole} (wave start {u.wave_start_utc})")
ends_ = tr[tr.how == "end"]
out.append(f"closed by half end: " + "; ".join(f"{u.list} {u.band} {u.entry_jst[:16]} {u.pips:+.1f}" for u in ends_.itertuples()))
out.append(open(T / "new_funnel.csv").read())
out.append("missing weekdays: " + " ".join(open(T / "new_missing_weekdays.csv").read().split()))
print("\n".join(out)); (T / "report_lines.txt").write_text("\n".join(out) + "\n")
