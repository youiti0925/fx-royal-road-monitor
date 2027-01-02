"""Auditor's statistics from audit/<PAIR>_<FOLDER>.csv, compared with the first implementation's saved trades."""
import math, os
import numpy as np, pandas as pd
A = os.path.dirname(os.path.abspath(__file__)); O = A + "/../out/"
rd = lambda p, f: pd.read_csv(f"{A}/{p}_{f}.csv", parse_dates=["day"])
def pval(t, df):  # two-sided Student t, numeric integration
    x = np.linspace(0, abs(t), 20001); c = math.exp(math.lgamma((df+1)/2)-math.lgamma(df/2))/math.sqrt(df*math.pi)
    y = c*(1+x*x/df)**(-(df+1)/2); return max(0, 1-2*float(((y[1:]+y[:-1])/2*np.diff(x)).sum()))
def st(g, cost=.3):
    s = g - cost; w, l = s[s > 0], -s[s <= 0]; c = np.r_[0, s.cumsum()]
    t = s.mean()/s.std(ddof=1)*len(s)**.5; W, L = w.mean(), l.mean(); run = m = 0
    for v in s: run = run+1 if v <= 0 else 0; m = max(m, run)
    return dict(n=len(s), win=100*(s > 0).mean(), BE=100*L/(W+L), mean=s.mean(), med=np.median(s), aw=W, al=L, t=t, p=pval(t, len(s)-1), worst=s.min(), w5=np.sort(s)[:max(1, math.ceil(len(s)*.05))].mean(), dd=(np.maximum.accumulate(c)-c).max(), run=m, tot=s.sum())
def show(n, x, years=True):
    r = st(x.gross.values); print(f"{n:34s}"+" ".join(f"{k}={v:.2f}" if k in("mean","med","t","aw","al") else f"{k}={v:.3f}" if k=="p" else f"{k}={v:.1f}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()))
    if years:
        for c in (.8, 1.5): q = st(x.gross.values, c); print(f"      cost{c}: {q['win']:.1f}/{q['BE']:.1f} {q['mean']:+.2f}", end="")
        print("  stop%%=%.1f"%(100*(x.how=="stop").mean()), "years", {y: round(v) for y, v in (x.gross-.3).groupby(x.day.dt.year).sum().items()})
def welch(a, b):
    a, b = a.gross, b.gross; return a.mean()-b.mean(), (a.mean()-b.mean())/(a.var()/len(a)+b.var()/len(b))**.5
def cmp(name, mine, ref):
    m = mine.set_index("day").gross-.3; r = ref.set_index("day").pnl; j = m.index.intersection(r.index)
    print(f"      match {name}: mine {len(m)} theirs {len(r)} common {len(j)} max|diff|={abs(m[j]-r[j]).max():.4f}")
T = pd.read_csv(O+"trades.csv.gz", parse_dates=["day"]); C = pd.read_csv(O+"confirm_trades.csv.gz", parse_dates=["day"])
for f, ref, k in (("fxcm_m1", T, ("T05", "T01")), ("fxcm_m1_old", C, ("C1", "C2"))):
    e = rd("EURJPY", f); s = e[e.job == "tokyo"]; ns = e[e.job == "tokyo_nostop"]
    print("=====", f)
    c1, c2 = s[s.M == 1], s[s.W == 1]; o = s[(s.biz == 1)&(s.H == 0)]; g = s[(s.H == 1)&(s.M == 0)]; nw = s[s.W == 0]
    for n, x, key, se in (("C1", c1, k[0], "test"), ("C1 ctrl ordinary", o, k[0], "control"), ("C1 ctrl gotobi non-ME", g, k[0], "control2"), ("C2", c2, k[1], "test"), ("C2 ctrl", nw, k[1], "control"), ("C1 nostop", ns[ns.M==1], k[0], "twin"), ("C2 nostop", ns[ns.W==1], k[1], "twin")):
        show(n, x); cmp(n, x, ref[(ref.test == key)&(ref["set"] == se)&(ref.pair == "EURJPY")])
    show("C2 minus month end", c2[c2.M == 0]); show("C2 w/o 2016-06-24", c2[c2.day != "2016-06-24"], False)
    print("welch C1-ord %.2f %.2f | C1-gx %.2f %.2f | C2-ctl %.2f %.2f" % (*welch(c1, o), *welch(c1, g), *welch(c2, nw)))
    print("spread med/p90 C1", c1.spread.quantile([.5, .9]).tolist(), "C2", c2.spread.quantile([.5, .9]).tolist(), "days in M not W", int(((s.M==1)&(s.W==0)).sum()))
    if "old" in f: print(c2.sort_values("gross").tail(4)[["day", "gross", "how", "spread"]].to_string())
print("===== other discovery tests, window type")
u = rd("USDJPY", "fxcm_m1"); s = u[u.job == "tokyo"]; e = rd("EURJPY", "fxcm_m1"); e = e[e.job == "tokyo"]; H = s[s.H == 1]; O_ = s[(s.H == 0)&(s.biz == 1)]
L = pd.concat(rd(p, "fxcm_m1")[lambda d: (d.job == "london")&(d.L == 1)] for p in ("EURUSD", "GBPUSD", "AUDUSD", "USDJPY"))
for n, x in (("T02", H), ("T03", s[s.M == 1]), ("T04", H[H.M == 0]), ("T06", u[(u.job == "1030")&(u.H == 1)]), ("T08", H[H.rise >= 5-1e-6]), ("T09", e[(e.H == 1)&(e.rise >= 5-1e-6)]), ("T10", O_[O_.day.dt.weekday == 4]), ("T11", u[(u.job == "prefix")&(u.H == 1)]), ("T13", L)):
    show(n, x, False); r = T[(T.test == n)&(T["set"] == "test")]; print("      theirs n=%d mean=%+.2f win=%.1f; mine mean %+.2f" % (len(r), r.pnl.mean(), 100*(r.pnl > 0).mean(), (x.gross-.3).mean()))
print("===== USDJPY gotobi rule (passed earlier), CAL_W")
U = pd.concat([rd("USDJPY", "fxcm_m1_old"), u]); 
for j in ("tokyo_nostop", "tokyo"):
    x = U[(U.job == j)&(U.W == 1)].sort_values("day")
    for n, z in (("2015-21", x[x.day < "2022"]), ("2022-26", x[x.day >= "2022"]), ("all", x)): show(j+" "+n, z)
    r = (x.gross-.3).groupby(x.day.dt.to_period("M")).sum(); print("   months", len(r), "positive %.1f%%" % (100*(r > 0).mean()), "worst month %.0f" % r.min(), "trades/active month %.2f" % (len(x)/len(r)))
    print("   by year n/win/BE/mean", {y: (len(v), round(st(v.values)["win"]), round(st(v.values)["BE"]), round(v.mean()-.3, 1)) for y, v in x.groupby(x.day.dt.year).gross}, "last day", x.day.max().date())
    print("   w/o 2016-06-24 & best day:", x.sort_values("gross").tail(3)[["day", "gross"]].values.tolist())
show("one minute late 2022-26", u[(u.job == "late1")&(u.W == 1)], False)
