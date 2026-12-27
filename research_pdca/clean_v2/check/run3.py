import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import mine
from mine import *
mine.KEY_E[0]=True; mine.MID_LOWBAR[0]=True; mine.X1_END_ONLY[0]=True
m = load(); D = Data(m)
ev = lambda e,X: trade(D,e,X,bonus=True)

# (2) truncation
full_V, full_K = base(D)
def sig(D_, K):
    return {(pd.Timestamp(e["T"]), e["s"]): (v["tf"], round(float(v["a"]),4), round(float(v["z"]),4), round(float(e["C"]),4), round(float(e["mid"]),4),
            tuple(np.round(e["x0"],4)) if e["x0"] else None, round(float(e["px"]),4)) for v,e in K}
F = sig(D, full_K)
rng = np.random.default_rng(12345)
days = rng.choice((CUT - Y1).days - 40, 5, replace=False) + 30
for d in sorted(days):
    cut = Y1 + pd.Timedelta(days=int(d), hours=int(rng.integers(24)), minutes=int(rng.integers(60)))
    D2 = Data(m[m.t < cut].reset_index(drop=True))
    T = sig(D2, base(D2)[1]); lim = cut - pd.Timedelta("3min")
    a = {k:v for k,v in F.items() if k[0] <= lim}; b = {k:v for k,v in T.items() if k[0] <= lim}
    print("cut", cut, "entries before", len(a), "differences", len(set(a.items()) ^ set(b.items())))
bad = 0
for v,e in full_K:
    u = e["u"]; T = e["T"]
    w = D.B[v["tf"]]
    bad += not (w["end"][v["q"]+5] <= T and D.B["M15"]["end"][v["e"]] <= D.B["M15"]["start"][u])
print("start not confirmed or end not before signal bar:", bad)

# (3) R1 X0
def elig(v):
    out = []
    y = None
    for u, up, trig in v["bars"]:
        if not up: continue
        e = levels(D, v, u)
        if e is None or e["x0"] is None: continue
        t = ev(e, "X0")
        if t is None: continue
        t["trig"] = trig; t["year"] = year(e["T"]); t["tf"] = v["tf"]; t["exitT"] = D.t[t["K"]]
        out.append(t)
    return out
E = []
for v,e in full_K: E.append((year(e["T"]), elig(v)))
def chain(bars, fire, mx=3):
    got = []; last = None
    for k,t in enumerate(bars):
        if not fire[k]: continue
        if last is not None and not t["T"] > last: continue
        got.append(t); last = t["exitT"]
        if len(got) == mx: break
    return got
real, base1 = [], []
per = []
for y, bars in E:
    bars = [t for t in bars if t["year"] == y]
    g = chain(bars, [t["trig"] for t in bars])
    for n,t in enumerate(g): t["nth"] = n+1
    real += g; base1 += g[:1]; per.append((y, bars, len(g)))

def closed_dd(tr, cost=0):
    p = np.array([t["pips"]-cost for t in sorted(tr, key=lambda t:t["K"])]); eq = np.r_[0,np.cumsum(p)]
    return (np.maximum.accumulate(eq)-eq).max()
def mtm(tr):
    n = len(D.t); real_ = np.zeros(n+1); op = np.zeros(n); opw = np.zeros(n); cnt = np.zeros(n,int); ls=np.zeros(n,int); ss=np.zeros(n,int)
    for t in tr:
        s,i,K = t["s"], t["i"], t["K"]
        cl = D.bid[3] if s>0 else D.ask[3]; adv = D.bid[2] if s>0 else D.ask[1]
        op[i:K] += s*(cl[i:K]-t["px"])/PIP - .5
        opw[i:K] += np.maximum(s*(adv[i:K]-t["px"])/PIP, -1e9) - .5
        real_[K] += t["pips"]; cnt[i:K+1] += 1
        (ls if s>0 else ss)[i:K+1] += 1
    r = np.cumsum(real_[:n]); eq = r+op
    peak = np.maximum.accumulate(np.maximum(eq,0))
    return dict(dd_mtm=round(float((peak-eq).max())), dd_intrabar=round(float((peak-(r+opw)).max())), worst_open_total=round(float(op.min())),
                max_open=int(cnt.max()), max_long=int(ls.max()), max_short=int(ss.max()), min_in_market_h=round(float((cnt>0).sum()/60)), position_h=round(float(cnt.sum()/60)))
print("\nR1 vs base X0")
for name, tr in (("base",base1),("R1",real),("R1 extra only",[t for t in real if t["nth"]>1])):
    for y in (1,2,0):
        z = [t for t in tr if y in (0,t["year"])]; p = np.array([t["pips"] for t in z])
        wk = ((Y2-Y1).days/7 if y==1 else (CUT-Y2).days/7 if y==2 else (CUT-Y1).days/7)
        x = mtm(z)
        print(name, y or "all", "n", len(p), "/wk %.2f"%(len(p)/wk), "win %.1f"%(100*(p>0).mean()), "pips %.0f"%p.sum(), "per %.1f"%p.mean(),
              "worst %.0f"%p.min(), "closedDD %.0f"%closed_dd(z), x, "pips/poshour %.2f"%(p.sum()/x["position_h"]))
for n in (1,2,3):
    for y in (1,2):
        p=[t["pips"] for t in real if t["nth"]==n and t["year"]==y]; print("entry no.",n,"y",y,len(p),round(sum(p)), round(np.mean(p),1))

# random
def stats(tr): 
    p = [t["pips"] for t in tr]; return len(p), sum(p), min(p) if p else 0, closed_dd(tr) if tr else 0
for y in (1,2):
    P = [x for x in per if x[0]==y]
    allb = [t for _,b,_ in P for t in b]; q = np.mean([t["trig"] for t in allb])
    rz = [t for t in real if t["year"]==y]; rb=[t for t in base1 if t["year"]==y]
    for mode in ("same trigger rate (%.2f)"%q, "same entries per visit"):
        rng = np.random.default_rng(7); R=[]; B=[]; X=[]; H=[]
        for d in range(1000):
            tr=[]; first=[]
            for _,bars,k in P:
                if mode.startswith("same trig"):
                    g = chain(bars, rng.random(len(bars))<q)
                else:
                    best=[]
                    for a in range(60):
                        g = chain(bars, rng.random(len(bars))<q)[:k]
                        if len(g)>len(best): best=g
                        if len(best)==k: break
                    g=best
                tr+=g; first+=g[:1]
            R.append(stats(tr)); B.append(sum(t["pips"] for t in first)); X.append(sum(t["pips"] for t in tr)-B[-1])
            H.append(sum(t["pips"] for t in tr)/max(1,sum(t["K"]-t["i"]+1 for t in tr)/60))
        R=np.array(R); tot=sum(t["pips"] for t in rz); b=sum(t["pips"] for t in rb); h=tot/(sum(t["K"]-t["i"]+1 for t in rz)/60)
        print(y, mode, "rand n %.0f pips %.0f per %.1f worst %.0f dd %.0f | p(total) %.3f p(per) %.3f p(first only) %.3f [rand %.0f] p(extra only) %.3f [rand %.0f] p(per poshour) %.3f [rand %.2f real %.2f]"%(
            R[:,0].mean(), R[:,1].mean(), (R[:,1]/R[:,0]).mean(), np.median(R[:,2]), R[:,3].mean(), (R[:,1]>=tot).mean(), (R[:,1]/R[:,0]>=tot/len(rz)).mean(),
            (np.array(B)>=b).mean(), np.mean(B), (np.array(X)>=tot-b).mean(), np.mean(X), (np.array(H)>=h).mean(), np.mean(H), h))

# (4) concentration, (5) cost
sets = {"base X0":base1, "R1 X0":real}
for X in ("X1","X2"):
    sets["base "+X] = [dict(t, year=year(e["T"]), tf=v["tf"]) for v,e in full_K for t in [ev(e,X)] if t]
for name,tr in sets.items():
    d = pd.DataFrame([dict(T=pd.Timestamp(t["T"]), s=t["s"], tf=t["tf"], year=t["year"], p=t["pips"]) for t in tr])
    mo = d.groupby(d["T"].dt.to_period("M")).p.sum()
    print("\n==",name)
    if "X0" in name: print(" months:", " ".join(f"{k}:{v:+.0f}" for k,v in mo.items()))
    for y in (1,2,0):
        z = d if y==0 else d[d.year==y]; mz = z.groupby(z["T"].dt.to_period("M")).p.sum()
        print(" y",y or "all","total %.0f"%z.p.sum(), "long %d/%.0f short %d/%.0f"%((z.s>0).sum(), z[z.s>0].p.sum(), (z.s<0).sum(), z[z.s<0].p.sum()),
              "H4 %d/%.0f H1 %d/%.0f"%((z.tf=="H4").sum(), z[z.tf=="H4"].p.sum(), (z.tf=="H1").sum(), z[z.tf=="H1"].p.sum()),
              "wo best5 %.0f"%z.p.sort_values().iloc[:-5].sum(), "best month %s %.0f, without %.0f"%(mz.idxmax(), mz.max(), z.p.sum()-mz.max()),
              "neg months %d/%d"%((mz<0).sum(), len(mz)), "| +1.0: %.0f  +2.0: %.0f"%(z.p.sum()-len(z), z.p.sum()-2*len(z)))
