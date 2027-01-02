"""python -B report.py : plain lines. EXPERIMENT."""
import pandas as pd
from pathlib import Path
T = Path(__file__).resolve().parents[1] / "tables"
JA = {"big": "大きい波", "small": "小さい版", "tiny": "もっと小さい版"}
out, pos, sig, beats, nominal, cells = [], [], [], [], 0, 0
for size in ("big", "small", "tiny"):
    r = pd.read_csv(T / f"rows_{size}.csv", dtype={"year": str}); h = pd.read_csv(T / f"halves_{size}.csv")
    out.append(f"## {JA[size]} ({size})")
    for (e, x), g in r.groupby(["entry", "row"], sort=False):
        for q in g.itertuples():
            if not q.trades:
                out.append(f"{e} {x} year {q.year}: 0 trades"); continue
            out.append(f"{e} {x} year {q.year}: {q.trades}t {int(q.wins)}W {int(q.losses)}L win {q.win_pct}% net {q.net_pips:+.0f} pips ({q.net_pips * 100:+,.0f} yen), "
                       f"avg win {q.avg_win} / avg loss {q.avg_loss}, median risk {q.med_risk} / median room {q.med_room} (no place {q.no_place:.0f}: {q.no_place_net:+.0f}), "
                       f"floor raised risk {q.floored:.0f} (changes K decision {q.floor_flips:.0f}), winners past the place {q.win_past:.0f} of {q.wins:.0f} (closed beyond it {q.win_beyond:.0f}), "
                       f"gave back {q.gave_back:.0f}, losses bigger than risk {q.loss_over_risk:.0f}, room>=2x far stop {q.room_ge_2far:.0f} (median far stop {q.med_farstop}), "
                       f"{q.per_day}/day {q.per_week}/week, without top5 {q.without_top5:+.0f}, random mean {q.rand_mean:+.0f} p95 {q.rand_p95:+.0f} p {q.p}, exits {q.how}")
        y = h[(h["entry"] == e) & (h["row"] == x)]
        out.append("  half-years: " + " / ".join(f"{v.start}: {v.trades}t {v.wins}W {v.net_pips:+.0f}" for v in y.itertuples()))
        t = g[g.year == "1+2"].iloc[0]; cells += 1
        if not t.trades: continue
        nominal += t.p < .05
        if (y.net_pips > 0).all(): pos.append(f"{size} {e} {x} (net {t.net_pips:+.0f}, {t.trades}t, p {t.p})")
        if t.p < .05 / 54 and (g[g.year != "1+2"].net_pips > 0).all(): sig.append(f"{size} {e} {x}")
    for e in ("E2a", "E2", "E3"):
        a = r[(r.entry == e) & (r["row"] == "RC+N+K")].set_index("year"); b = r[(r.entry == e) & (r["row"] == "RC+N+notK")].set_index("year")
        wins = [bool(a.avg[y] > b.avg[y]) for y in ("1", "2")]
        line = f"taken vs refused {size} {e}: " + "; ".join(f"year {y} taken {a.trades[y]}t {a.net_pips[y]:+.0f} (avg {a.avg[y]}) / refused {b.trades[y]}t {b.net_pips[y]:+.0f} (avg {b.avg[y]})" for y in ("1", "2"))
        line += f"; taken better in both years: {'YES' if all(wins) else 'no'}"
        out.append(line); beats.append((size, e, all(wins), line))
out += ["## summary", f"row cells (both years) {cells}; with p<0.05 {int(nominal)} (about {cells * .05:.0f} expected by luck)",
        "positive in all four half-years: " + ("; ".join(pos) or "none"), "distinguishable from chance (p<0.05/54, both years +): " + ("; ".join(sig) or "none"),
        f"taken beats refused in both years: {sum(b[2] for b in beats)} of {len(beats)}"] + [b[3] for b in beats]
(T / "report_lines.txt").write_text("\n".join(out) + "\n")
print("\n".join(out[-14:]))
