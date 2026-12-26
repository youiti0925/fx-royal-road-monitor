"""TRAIN, current ORB rules (412): loss decomposition by path, overlap across pairs, and regime / self-referential switches
(trailing break follow-through pooled over the five pairs; the method's own trailing result).  All trailing values use only earlier days."""
from common2 import *
t0 = load("ORB"); t = t0[cur(t0)].copy()
print("##### exits"); g = t.groupby("post_exit_reason")
print(pd.DataFrame({"n": g.R.size(), "R": g.R.mean(), "sum": g.R.sum(), "mfe": g.post_mfe_R.mean(), "mae": g.post_mae_R.mean(), "min": g.post_min_in_trade.median()}).round(3))
print(t.pivot_table(index="post_exit_reason", columns="pair", values="R", aggfunc=["size", "sum"]).round(1).to_string())
st = t[t.post_exit_reason == "stop"]; n = len(st)
for th in (0.25, 0.5, 0.75): print(f" stopped after reaching +{th}R: {(st.post_mfe_R >= th).sum()}/{n}", st.groupby("pair").apply(lambda s: (s.post_mfe_R >= th).mean()).round(2).to_dict())
print(" stopped within 30/60/120 min:", [round((st.post_min_in_trade <= m).mean(), 2) for m in (30, 60, 120)], "| never above +0.1R:", round((st.post_mfe_R < 0.1).mean(), 2))
tg = t[t.post_exit_reason == "target"]; print(" winners MAE quantiles (R):", tg.post_mae_R.quantile([.5, .75, .9]).round(2).to_dict(), "| winners that dipped below -0.75R:", (tg.post_mae_R <= -0.75).mean().round(2))
tm = t[t.post_exit_reason == "time"]; print(" time exits:", len(tm), "mean", tm.R.mean().round(3), "share positive", (tm.R > 0).mean().round(2))
# hypothetical path rules (information; uses outcomes only to count what a rule could save at most)
print(" upper bound of a break-even stop after +0.5R: saves", round(((st.post_mfe_R >= 0.5) * 1.0).sum(), 1), "R but would cut winners that dipped to entry after +0.5R (not measurable from MAE alone)")
print("##### overlap (current rules)")
dd = t.groupby("date").agg(n=("R", "size"), s=("R", "sum"), m=("R", "mean"))
print(dd.groupby("n").agg(days=("s", "size"), meanR=("m", "mean"), sd=("s", "std"), worst=("s", "min"), best=("s", "max")).round(3).to_string())
print("share of trades on days with >=3 trades:", (t.groupby("date").R.transform("size") >= 3).mean().round(3), "| trading days", len(dd), "| day-sum sd", dd.s.std().round(2), "vs independent", np.sqrt((dd.n * t.R.var()).mean()).round(2))
piv = t.pivot_table(index="date", columns="pair", values="R"); cs = []
for i, a in enumerate(PAIRS):
    for b in PAIRS[i + 1:]:
        s = piv[[a, b]].dropna(); cs.append((a[:3] + a[3:] + "-" + b, len(s), round(s[a].corr(s[b]), 2)))
print("pairwise corr of R on shared days:", cs)
exp = {"EURUSD": {"EUR": 1, "USD": -1}, "GBPUSD": {"GBP": 1, "USD": -1}, "USDJPY": {"USD": 1, "JPY": -1}, "AUDUSD": {"AUD": 1, "USD": -1}, "EURJPY": {"EUR": 1, "JPY": -1}}
rows = [(r.date, c, s * r.side, r.R) for r in t.itertuples() for c, s in exp[r.pair].items()]
e = pd.DataFrame(rows, columns=["date", "ccy", "s", "R"]); k = e.groupby(["date", "ccy"]).agg(net=("s", "sum"), R=("R", "mean")).reset_index()
print("same-currency stacks |net|:", k.groupby(k.net.abs()).R.agg(["size", "mean"]).round(3).to_dict())
t["rank"] = t.groupby("date").entry_time.rank(method="first")
def dd_(s): c = s.cumsum(); return (c.cummax() - c).max()
for nm, s in (("all", t), ("first of day only", t[t["rank"] == 1]), ("max 2 per day", t[t["rank"] <= 2])):
    s = s.sort_values("entry_time"); print(f" {nm}: n={len(s)} meanR={s.R.mean():+.3f} total={s.R.sum():+.1f} maxDD={dd_(s.R):.1f} worst month={s.groupby('ym').R.sum().min():+.1f}")
table(t, "rank", cuts=[0, 1, 2, 5])
print("##### regime / self-referential switches (TRAIN only)")
D = days(); D = D[D.date >= "2022-01-01"]
piv = D.pivot_table(index="date", columns="pair", values="brk_1r_withpdir"); pool = piv.mean(axis=1)      # share of with-pdir breaks reaching 1R first, all pairs, per day
for w in (20, 40, 60):
    x = pool.rolling(w, min_periods=w // 2).mean().shift(1); t[f"ft{w}"] = t.date.map(x)
    table(t, f"ft{w}", nb=4)
# the method's own trailing result (original rule, all pairs, trades closed before today)
o = t0.sort_values("entry_time"); daily = o.groupby("date").R.agg(["sum", "size"]); alld = pd.date_range("2022-01-01", "2023-12-31", freq="D"); daily = daily.reindex(alld, fill_value=0)
for w in (30, 60, 90):
    x = (daily["sum"].rolling(w, min_periods=w // 2).sum() / daily["size"].rolling(w, min_periods=w // 2).sum()).shift(1)
    t[f"own{w}"] = t.date.map(x); o[f"own{w}"] = o.date.map(x)
    table(t, f"own{w}", nb=4); print("  on ORIG:"); table(o, f"own{w}", nb=4)
m = o.groupby("ym").R.mean(); print("monthly pooled mean R (orig) lag-1 autocorr:", round(m.autocorr(1), 2), "| cur:", round(t.groupby("ym").R.mean().autocorr(1), 2))
# levels that changed after 2025-07, re-checked on the current set
parts = []
for p in PAIRS:
    d = D[D.pair == p].set_index("date"); med = d.range.median()
    parts.append(pd.DataFrame({"pair": p, "date": d.index, "range_rel20": (d.range / med).rolling(20, min_periods=15).mean().shift(1).values,
                               "asia_ratio20": d.asia_ratio.rolling(20, min_periods=15).mean().shift(1).values, "night_rel": (d.gap_night.abs() / med).values}))
t = t.merge(pd.concat(parts), on=["pair", "date"], how="left")
for f, c in (("range_rel20", [0, .8, .95, 1.1, 1.3, 9]), ("asia_ratio20", [0, .4, .45, .5, .55, 2]), ("night_rel", [-1, .08, .16, .27, .45, 9])): table(t, f, cuts=c)
pm = t.groupby(["pair", "ym"]).agg(R=("R", "mean"), rr=("range_rel20", "mean"), ar=("asia_ratio20", "mean"), nr=("night_rel", "mean")).dropna()
print("pair-month spearman of mean R with range level / asia ratio / night:", pm.corr(method="spearman").R.round(3).to_dict(), "n", len(pm))
print("by half-year, cur:", t.groupby("hy").R.agg(["size", "mean"]).round(3).to_dict()); print(t.pivot_table(index="hy", columns="pair", values="R").round(2).to_string())
