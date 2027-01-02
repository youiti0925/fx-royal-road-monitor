from alib import *
t = pd.concat([pd.read_csv(HERE / f"p1_{p}.csv", parse_dates=["signal_close", "entry_time"]) for p in PAIRS], ignore_index=True)
t["period"] = t.signal_close.map(per_of)
print("n", len(t), "null period", t.period.isna().sum(), "range", t.signal_close.min(), t.signal_close.max())
t = t.dropna(subset=["period"])
months = pd.period_range("2022-01", t.entry_time.max().to_period("M"), freq="M")
TR = ["LEVEL_REJECT", "LEVEL_BREAK_RETEST", "LINE_TOUCH", "LINE_BREAK_RETEST", "PATTERN_NECK"]

def cell(x):
    if not len(x): return "n=0"
    w = x.pips > 0
    aw = x.R[w].mean() if w.any() else 0; al = -x.R[~w].mean() if (~w).any() else 0
    lo, hi = mean_ci(x, months)
    return f"{len(x)}; {w.mean()*100:.1f}/{al/(aw+al)*100:.1f}; {x.R.mean():+.3f} [{lo:+.3f},{hi:+.3f}]"

def line(lbl, x, col):
    g = {k: x[x[col] == k] for k in ("WITH", "AGAINST", "MIXED")}
    lo, hi = diff_ci(g["WITH"], g["AGAINST"], months)
    sh = "/".join(f"{len(g[k])/len(x)*100:.1f}" for k in g)
    d = g["WITH"].R.mean() - g["AGAINST"].R.mean()
    return f"| {lbl} | {col} | {len(x)} | {sh} | {cell(g['WITH'])} | {cell(g['AGAINST'])} | {cell(g['MIXED'])} | {d:+.3f} [{lo:+.3f},{hi:+.3f}] |"

rec = t[t.trigger.isin(TR)]
print("| set | trend def | n | with/against/mixed % | WITH n; win/BE; R | AGAINST | MIXED | with-against |\n|---|---|---|---|---|---|---|---|")
for lbl, x in [("RECOG pooled", rec), ("ORB", t[t.trigger == "ORB"])] + [(k, t[t.trigger == k]) for k in TR]:
    for col in ("H4_lib", "D1_lib", "H4_own", "D1_own", "H4_sma", "D1_sma", "H4_net", "D1_net"):
        print(line(lbl, x, col))
print()
for p in PAIRS:
    for col in ("H4_lib", "D1_lib", "H4_own", "H4_net"):
        print(line("RECOG " + p, rec[rec.pair == p], col))
print()
for per in PER:
    for col in ("H4_lib", "H4_own", "H4_net"):
        print(line("RECOG " + per, rec[rec.period == per], col))
# both
for lbl, x in (("RECOG", rec), ("NECK", t[t.trigger == "PATTERN_NECK"])):
    for k in ("lib", "own", "sma", "net"):
        a, b = x["H4_" + k], x["D1_" + k]
        print(lbl, k, "both against %.1f any against %.1f both with %.1f" % (((a == "AGAINST") & (b == "AGAINST")).mean()*100, ((a == "AGAINST") | (b == "AGAINST")).mean()*100, ((a == "WITH") & (b == "WITH")).mean()*100))
# overall base stats
w = rec.pips > 0
print("RECOG all", cell(rec), "| ORB", cell(t[t.trigger == "ORB"]))
