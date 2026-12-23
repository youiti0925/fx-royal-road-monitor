from v import *
import itertools
df=load(); EV=evdays(); D=Data(df)
op=json.load(open("../orb.json"))
MONTHS=sorted(set(D.month)); NM=len(MONTHS); mix={m:i for i,m in enumerate(MONTHS)}
SUB=[("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")]
FLS=list(itertools.product([0,1],repeat=3))
rng=np.random.default_rng(99)
NS=1000
res={}
INFO={s:dayinfo(D,s,EV) for s in SESS}; SIG={s:signals(D,s,INFO[s]) for s in SESS}
S3C={}
for sname in SESS:
    I=INFO[sname]; sig=SIG[sname]; orh,win,xh=SESS[sname]
    pool={}
    for hr in win:
        pool[hr+1]=[(d,D.idx[(d,hr)],D.idx[(d,hr)]+1) for d in I if (d,hr) in D.idx and D.idx[(d,hr)]+1<D.n and D.date[D.idx[(d,hr)]+1]==d and D.hour[D.idx[(d,hr)]+1]==hr+1 and D.entry_ok[D.idx[(d,hr)]+1] and not np.isnan(D.atr[D.idx[(d,hr)]])]
    for mode in ("break","fade"):
        for ex in RR:
            T=trades(D,sname,I,sig,mode,ex)
            # per-trade pool outcomes over all pool days
            per=[]
            for x in T:
                eh=int(D.hour[x["e"]]); s=x["s"]; arrR=[];arrP=[];days=[]
                for d,k,e in pool[eh]:
                    if ex=="S3":
                        ck=(sname,e,s)
                        if ck not in S3C: S3C[ck]=sim(D,e,s,ex,D.atr[k],xh)
                        r=S3C[ck]
                    else: r=sim(D,e,s,ex,x["q"]*I[d]["w"],xh)
                    if r is None: continue
                    arrR.append(r[0]);arrP.append(r[1]);days.append(d)
                per.append((np.array(arrR),np.array(arrP),days))
            for fl in FLS:
                key=f"{sname}|{mode}|{ex}|{''.join(map(str,fl))}"
                idxs=[j for j,x in enumerate(T) if passes(I[x["d"]],x["sb"],fl)]
                R=np.mean([T[j]["R"] for j in idxs]); P=np.mean([T[j]["pips"] for j in idxs])
                sR=np.zeros(NS); sP=np.zeros(NS)
                for j in idxs:
                    aR,aP,days=per[j]; sb=T[j]["sb"]
                    m=np.array([passes(I[d],sb,fl) for d in days])
                    aR=aR[m]; aP=aP[m]; pick=rng.integers(0,len(aR),NS)
                    sR+=aR[pick]; sP+=aP[pick]
                sR/=len(idxs); sP/=len(idxs)
                res[key]=dict(n=len(idxs),R=R,P=P,randR=sR.mean(),randP=sP.mean(),pctR=100*(sR<R).mean(),pctP=100*(sP<P).mean(),pct_op=op["cells"][key]["pct"])
    print(sname,time.time()-T0,flush=True)
r=pd.DataFrame(res).T
pd.set_option("display.width",250,"display.max_rows",200)
print("max |pctR-pct_op|",(r.pctR-r.pct_op).abs().max())
print("cells pct>=97.5:",(r.pctR>=97.5).sum(),"<=2.5:",(r.pctR<=2.5).sum(),"pips>=97.5",(r.pctP>=97.5).sum(),"pips<=2.5",(r.pctP<=2.5).sum())
print(r.sort_values("pctR",ascending=False).head(12).astype(float).round(3).to_string())
print(r.sort_values("pctR").head(8).astype(float).round(3).to_string())
r.to_pickle("ctrl.pkl")
