"""EXPERIMENT (実験). Band / single-condition tables, shuffle p, sanity check. python -B report.py"""
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parents[1]; T = HERE / "tables"
D = pd.read_csv(T / "conditions.csv").merge(pd.read_csv(T / "results.csv"), on="n")
WEEKS = (254 + 256) / 5
BANDS = [("0-4", 0, 4), ("5-6", 5, 6), ("7-8", 7, 8), ("9+", 9, 12)]
SC = ["1", "2", "3", "4", "5", "6", "8", "9", "10", "11", "12", "13"]


def st(d, col):
    p = d[col].values; n = len(p)
    if not n: return dict(trades=0, wins=0, losses=0)
    w, l = p[p > 0], p[p <= 0]
    return dict(trades=n, wins=len(w), losses=len(l), win_pct=round(100*len(w)/n, 1), net_pips=round(p.sum(), 1), yen=round(p.sum()*100),
                avg_win=round(w.mean(), 1) if len(w) else np.nan, avg_loss=round(l.mean(), 1) if len(l) else np.nan,
                y1_n=int((d.year == 1).sum()), y1_net=round(d[d.year == 1][col].sum(), 1), y2_n=int((d.year == 2).sum()), y2_net=round(d[d.year == 2][col].sum(), 1),
                per_week=round(n / WEEKS, 2))


bands = [dict(out=o, band=b, **st(D[D.score.between(a, z)], "pips_" + o)) for o in "AB" for b, a, z in BANDS]
bands += [dict(out=o, band="all", **st(D, "pips_" + o)) for o in "AB"]
single = [dict(out=o, cond=k, mark=m, **st(D[D[k] == v], "pips_" + o)) for o in "AB" for k in SC + ["2b"] for v, m in ((1, "○"), (0, "×"))]
pd.DataFrame(bands).to_csv(T / "bands.csv", index=False); pd.DataFrame(single).to_csv(T / "single.csv", index=False)
sc, yr = D.score.values, D.year.values
idx = [np.flatnonzero(yr == y) for y in (1, 2)]
tests = []
for o in "AB":
    p = D["pips_" + o].values; rank = pd.Series(p).rank().values
    def stat(s):
        top, bot = s >= 9, s <= 4
        d = p[top].mean() - p[bot].mean() if top.any() and bot.any() else np.nan
        return d, np.corrcoef(pd.Series(s).rank().values, rank)[0, 1]
    obs = stat(sc); rng = np.random.default_rng(123); hit = np.zeros(2); ok = 0; z = sc.copy()
    for _ in range(10000):
        for q in idx: z[q] = sc[rng.permutation(q)]
        d, r = stat(z)
        if np.isfinite(d): ok += 1; hit[0] += d >= obs[0] - 1e-9
        hit[1] += r >= obs[1] - 1e-12
    tests.append(dict(out=o, top_minus_bottom_mean_pips=round(obs[0], 2), p_top_gt_bottom=round(hit[0]/ok, 4), spearman=round(obs[1], 3), p_spearman=round(hit[1]/10000, 4)))
pd.DataFrame(tests).to_csv(T / "tests.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(pd.DataFrame(bands).to_string(index=False)); print(pd.DataFrame(single).to_string(index=False)); print(pd.DataFrame(tests).to_string(index=False))
print(D.score.value_counts().sort_index().to_dict())
print("share ○", {k: round(D[k].mean(), 2) for k in SC + ["2b"]})
print("short_history", D.short_history.sum(), "no target", D.target.isna().sum(), "B how", D.how_B.value_counts().to_dict())
for t in ("2022-07-06 09:15:00", "2022-10-13 21:40:00", "2022-05-31 09:00:00"):
    r = D[D.entry_jst == t]
    print(t, "found" if len(r) else "NOT a candidate")
    for _, x in r.iterrows(): print(x.to_dict())
    print("  that day:", D[D.entry_jst.str[:10] == t[:10]].entry_jst.tolist())
