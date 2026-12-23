"""Auditor step 3: compare own trades with the scorer's, then recompute the tables with own code."""
import json
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import rankdata, spearmanr
HERE = Path(__file__).resolve().parent; H = HERE.parent
d = pd.read_csv(HERE/"a1_scored.csv")
a = pd.concat(pd.read_csv(f) for f in sorted(HERE.glob("a2_*.csv")))
m = d.merge(a, on="image")
print("all P_ok", m.P_ok.all(), "| skips", m.skip.fillna("").value_counts().to_dict())
tr = pd.read_csv(H/"out/trades.csv")
for k in ("1.0", "1.5"):
    t = tr[tr.target_kind == "R"+k].set_index("image")
    mine = m[m.skip.isna() | (m.skip == "")].set_index("image")
    print(k, "traded sets equal", set(t.index) == set(mine.index), len(t), len(mine))
    j = mine.join(t[["R","exit_reason","exit_time","entry_time"]], rsuffix="_s", how="inner")
    diff = (j["R"+k] - j.R).abs()
    print(k, "max |R diff|", diff.max(), "n diff>1e-9", int((diff > 1e-9).sum()),
          "exit time equal", int((pd.to_datetime(j["exit"+k]) == pd.to_datetime(j.exit_time)).sum()),
          "reasons", pd.crosstab(j["why"+k], j.exit_reason).to_dict())
    print("  entry before decision:", int((pd.to_datetime(j.entry_time) < pd.to_datetime(j.t_decision_utc)).sum()))
m = m[m.skip.isna() | (m.skip == "")].reset_index(drop=True); m["R"] = m["R1.0"]
iso = pd.to_datetime(m.t_decision_utc).dt.isocalendar()
cl = pd.factorize(iso.year.astype(str)+"_"+iso.week.astype(str))[0]
mem = [np.flatnonzero(cl == k) for k in range(cl.max()+1)]
rng = np.random.default_rng(777)  # the auditor's own seed
boot = [np.concatenate([mem[k] for k in rng.integers(0, len(mem), len(mem))]) for _ in range(4000)]
def wil(w, n, z=1.96):
    p = w/n; den = 1+z*z/n; mid = (p+z*z/(2*n))/den; h = z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return 100*(mid-h), 100*(mid+h)
def grp(mask, col="R"):
    r = m[col].values; x = r[mask]; w, l = x[x > 0], x[x <= 0]
    be = -l.mean()/(w.mean()-l.mean()); v = [r[i][mask[i]].mean() for i in boot if mask[i].any()]
    lo, hi = np.percentile(v, [2.5, 97.5]); wl = wil(len(w), len(x))
    return f"n={len(x)} win={100*len(w)/len(x):.1f}% [{wl[0]:.1f},{wl[1]:.1f}] BE={100*be:.1f}% R={x.mean():+.3f} [{lo:+.3f},{hi:+.3f}]"
R = m.R.values
for k in ("low", "mid", "high"):
    print(k, grp((m.third == k).values))
print("all", grp(np.ones(len(m), bool)))
hi, lo = (m.third == "high").values, (m.third == "low").values
v = np.array([R[i][hi[i]].mean()-R[i][lo[i]].mean() for i in boot])
print("D", round(R[hi].mean()-R[lo].mean(), 4), np.percentile(v, [2.5, 97.5]).round(3), "p", 2*min((v <= 0).mean(), (v >= 0).mean()))
print("exit reasons", m["why1.0"].value_counts().to_dict())
print(">=60", grp((m.total >= 60).values)); print("<60", grp((m.total < 60).values))
for cut in (65, 70, 75):
    print(">=", cut, grp((m.total >= cut).values))
print("<=45", grp((m.total <= 45).values))
# plain correlations (own)
for k in list("abcde")+["total"]:
    pr = m.groupby("session")[k].transform(lambda s: rankdata(s)/len(s))
    print(k, "rho with R", round(spearmanr(pr, R)[0], 3), "| with twin", round(spearmanr(pr, m["twin_"+k] if k != "total" else 0*R+np.arange(len(R)))[0], 3) if k != "total" else "")
tw = np.mean([rankdata(m["twin_"+k])/len(m) for k in "abcde"], axis=0); m["tw"] = tw
print("twin_total rho", round(spearmanr(tw, R)[0], 3), "reader total~twin_total", round(spearmanr(m.total, tw)[0], 3))
for k in "abcde":
    print("twin_"+k, round(spearmanr(m["twin_"+k], R)[0], 3))
# item a, the diagnosis: by anchor
for k in "ae":
    for val in (0, 5, 10, 15, 20):
        mk = (m[k] == val).values
        if mk.sum() >= 5: print(k, val, grp(mk))
ta = m.twin_a.values
print("twin_a top third", grp(ta >= np.quantile(ta, 2/3))); print("twin_a bottom third", grp(ta <= np.quantile(ta, 1/3)))
print("with trend both (a>=15 & twin_a>0)", grp(((m.a >= 15) & (m.twin_a > 0)).values))
print("against trend both (a<=5 & twin_a<0)", grp(((m.a <= 5) & (m.twin_a < 0)).values))
m["year"] = pd.to_datetime(m.t_decision_utc).dt.year
for y, g in m.groupby("year"):
    print(y, len(g), "win", round(100*(g.R > 0).mean(), 1), "R", round(g.R.mean(), 3), "| high", round(g[g.third == "high"].R.mean(), 3), "low", round(g[g.third == "low"].R.mean(), 3))
for y, g in m.groupby("tf"):
    print(y, len(g), "win", round(100*(g.R > 0).mean(), 1), "R", round(g.R.mean(), 3), "| high", round(g[g.third == "high"].R.mean(), 3), "low", round(g[g.third == "low"].R.mean(), 3))
m["R15"] = m["R1.5"]; print("1.5R all", grp(np.ones(len(m), bool), "R15"), "D15", round(m.R15[hi].mean()-m.R15[lo].mean(), 3))
print("risk pips median", m.risk_pips.median().round(1), "by third", m.groupby("third").risk_pips.median().round(1).to_dict())
m.to_csv(HERE/"a3_merged.csv", index=False)
cols = ["image", "total", "a", "b", "c", "d", "e", "pair", "tf", "family", "side", "t_decision_utc", "R", "why1.0", "twin_a", "twin_e", "risk_pips"]
print(m[m.R <= 0].sort_values(["total", "tie"], ascending=False).head(8)[cols].to_string())
print(m[m.R > 0].sort_values(["total", "tie"]).head(8)[cols].to_string())
print(m[(m.total.between(50, 60))].sort_values("tie").head(6)[cols].to_string())
