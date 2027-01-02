import csv, json, sys, time, datetime as dt, itertools
from pathlib import Path
import numpy as np
R_ = Path("/home/user/fx-royal-road-monitor")
sys.path.insert(0, str(R_/"src")); sys.dont_write_bytecode = True
from fx_monitor.market import bars as B, clock
from fx_monitor.structure import waves as W
from fx_monitor.research.costs import COST_AUTO, spread_pips
T0=time.time()
OUT=Path("/tmp/claude-0/s/297670254253/scratchpad/explore_new/orb")
CUTS="2025-07-01T00:00:00Z"
ts=lambda s:int(dt.datetime.fromisoformat(s.replace("Z","+00:00")).timestamp())
CUT=ts(CUTS); PIP=1e-4
rows=[]
with open(R_/"data/ohlc/yf_eurusd_h1_730d_20261222.csv",newline="") as f:
    for r in csv.DictReader(f):
        if ts(r["t_utc"])>=CUT: break
        rows.append((r["t_utc"],r["open"],r["high"],r["low"],r["close"]))
b=B._from_rows("H1",rows); assert b.t.max()<CUT
n=len(b); o,h,l,c=b.o,b.h,b.l,b.c; t=b.t.astype(np.int64)
atr=W.wilder_atr14(b,W.gap_flags(b))
day=t//86400; hour=(t//3600)%24
wd=(day+3)%7   # 0=Mon
evs=[ts(r["ts_utc"]) for r in csv.DictReader(open(R_/"owner_inputs/history_events_long.csv")) if ts(r["ts_utc"])<CUT]
EVDAY={e//86400 for e in evs if (e%86400)<16*3600}
spread=np.array([spread_pips(int(x),COST_AUTO) for x in t])*PIP
# bar opening 17:00 New York = 2.5 (spec); no entry/exit of this study falls on it
SE=COST_AUTO.slip_entry_pips*PIP; SS=COST_AUTO.slip_stop_pips*PIP
week=np.array([clock.trading_week_start(int(x)) for x in t]); fri=np.array([clock.friday_cutoff(int(x)) for x in t])
idx={(int(day[i]),int(hour[i])):i for i in range(n)}
DAYS=sorted({int(d) for d in day})
# daily close on Mon-Fri UTC dates
dclose={}
for i in range(n):
    if wd[i]<5: dclose[int(day[i])]=c[i]
wdays=sorted(dclose)
def prevdir(d):
    p=[x for x in wdays if x<d][-2:]
    return 0 if len(p)<2 else int(np.sign(round(dclose[p[1]]-dclose[p[0]],6)))
SESS={"LDN":dict(orh=range(0,7),win=range(7,12),exit=16),"NY":dict(orh=range(7,12),win=range(12,16),exit=20)}
EXITS=["S1","S2","S3"]; RR={"S1":1.0,"S2":0.5,"S3":1.0}
SPAN=(int(b.t_close[-1])-int(t[0]))/86400/30.4375
MONTHS=sorted({dt.datetime.fromtimestamp(int(x),dt.timezone.utc).strftime("%Y-%m") for x in t})
month=[dt.datetime.fromtimestamp(int(x),dt.timezone.utc).strftime("%Y-%m") for x in t]
mi=np.array([MONTHS.index(m) for m in month]); NM=len(MONTHS)
SUBS=[("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")]
msub=np.array([[lo<=m<=hi for m in MONTHS] for lo,hi in SUBS])
BOOT=np.random.default_rng(20261223).integers(0,NM,(2000,NM))
WM=np.zeros((2000,NM))
for r in range(2000): WM[r]=np.bincount(BOOT[r],minlength=NM)

def info(sname):
    S=SESS[sname]; out={}; widths=[]
    for d in DAYS:
        bars=[idx.get((d,x)) for x in S["orh"]]
        if any(i is None for i in bars): continue
        hi=max(h[i] for i in bars); lo=min(l[i] for i in bars); w=hi-lo
        narrow = bool(w<np.median(widths[-20:])) if len(widths)>=20 else False
        out[d]=dict(hi=hi,lo=lo,w=w,narrow=narrow,defined=len(widths)>=20,pdir=prevdir(d),quiet=d not in EVDAY)
        widths.append(w)
    return out

def entry_ok(e):
    return (t[e]-week[e]>=2*3600) and (t[e] < fri[e]+300-2*3600)

CACHE={}
def sim(e,s,ex,D,xh,zero=False):
    """D: price distance from the entry bar open to the stop level (S1,S2); ATR for S3 (from the fill)"""
    key=(e,s,ex,round(float(D),7),xh,zero)
    if key in CACHE: return CACHE[key]
    z=0.0 if zero else 1.0
    sp=spread*z if zero else spread
    entry=o[e]+(sp[e]+SE*z if s==1 else -SE*z)
    rr=RR[ex]
    if ex=="S3": stop=entry-s*D; risk=D
    else:
        if D<=0: CACHE[key]=None; return None
        stop=o[e]-s*D; risk=s*(entry-stop)
    tgt=entry+s*rr*risk
    d=day[e]; i=e; px=None
    while True:
        ask=0.0 if s==1 else sp[i]
        oo,hh,ll,cc=o[i]+ask,h[i]+ask,l[i]+ask,c[i]+ask
        if i>e and s*(oo-stop)<=1e-12: px,why=oo-s*SS*z,"STOP_GAP"; break
        if (ll<=stop+1e-12 if s==1 else hh>=stop-1e-12): px,why=stop-s*SS*z,"STOP"; break
        if (hh>=tgt-1e-12 if s==1 else ll<=tgt+1e-12): px,why=tgt,"TARGET"; break
        if not (i+1<n and day[i+1]==d and hour[i+1]<xh and week[i+1]==week[e]): px,why=cc,"TIME"; break
        i+=1
    pips=s*(px-entry)/PIP; rp=risk/PIP; ss=SS*z/PIP
    res=(pips/rp, pips, i, rp, (rp+ss)/(rr*rp+rp+ss), why)
    CACHE[key]=res; return res

def signals(sname,I):
    S=SESS[sname]; sig=[]
    for d,v in I.items():
        for hr in S["win"]:
            k=idx.get((d,hr))
            if k is None: continue
            sb=1 if c[k]>v["hi"] else (-1 if c[k]<v["lo"] else 0)
            if sb:
                e=idx.get((d,hr+1))
                if e is not None and entry_ok(e) and not np.isnan(atr[k]): sig.append((d,k,e,sb))
                break   # one break per day, whether tradable or not
    return sig

def passes(v,sb,fl):
    nar,agr,q=fl
    return (not nar or (v["defined"] and v["narrow"])) and (not agr or v["pdir"]==sb) and (not q or v["quiet"])

def wilson(w,m,z=1.959964):
    if m==0: return (np.nan,np.nan)
    p=w/m; q=1+z*z/m; ctr=(p+z*z/(2*m))/q; hw=z*np.sqrt(p*(1-p)/m+z*z/(4*m*m))/q
    return (ctr-hw,ctr+hw)

FLS=list(itertools.product([0,1],repeat=3))
NSEED=1000
cells={}; meta={}
rng=np.random.default_rng(424242)
for sname,S in SESS.items():
    I=info(sname); sig=signals(sname,I)
    meta[sname]=dict(or_days=len(I),signals=len(sig),long=sum(x[3]==1 for x in sig),
        hours={int(hr):sum(int(hour[x[2]])==hr for x in sig) for hr in sorted({int(hour[x[2]]) for x in sig})},
        orw_med=float(np.median([v["w"] for v in I.values()])/PIP), quiet_days=sum(v["quiet"] for v in I.values()),
        narrow_days=sum(v["narrow"] for v in I.values()))
    # random pool days per entry hour
    pooldays={}
    for hr in S["win"]:
        eh=hr+1
        pooldays[eh]=[(d,idx[(d,hr)],idx[(d,eh)]) for d in I if (d,hr) in idx and (d,eh) in idx and entry_ok(idx[(d,eh)]) and not np.isnan(atr[idx[(d,hr)]])]
    for mode in ("break","fade"):
      for ex in EXITS:
        # per-signal trade
        trades=[]; skipped=0
        for d,k,e,sb in sig:
            v=I[d]; s=sb if mode=="break" else -sb
            if ex=="S3": D=atr[k]; q=1.0
            else:
                level=(v["hi"]+v["lo"])/2 if ex=="S1" else (v["lo"] if sb==1 else v["hi"])
                D=sb*(o[e]-level); q=D/v["w"] if v["w"]>0 else 0
            r=sim(e,s,ex,D,S["exit"])
            if r is None: skipped+=1; continue
            z=sim(e,s,ex,D,S["exit"],zero=True)
            trades.append(dict(d=d,e=e,s=s,sb=sb,q=q,r=r,z=z))
        for fl in FLS:
            T=[x for x in trades if passes(I[x["d"]],x["sb"],fl)]
            key=f"{sname}|{mode}|{ex}|{''.join(map(str,fl))}"
            m=len(T)
            res=dict(n=m,skipped=skipped)
            cells[key]=res
            if m==0: continue
            R=np.array([x["r"][0] for x in T]); P=np.array([x["r"][1] for x in T]); em=mi[[x["e"] for x in T]]
            cnt=np.bincount(em,minlength=NM); sR=np.bincount(em,R,NM); sP=np.bincount(em,P,NM)
            den=WM@cnt; ok=den>0
            ci=lambda a:[float(v) for v in np.percentile((WM@a)[ok]/den[ok],[2.5,97.5])]
            wins=int((P>0).sum())
            streak=cur=0
            for p in P: cur=cur+1 if p<=0 else 0; streak=max(streak,cur)
            eq=np.r_[0,np.cumsum(R)]
            aw=P[P>0].mean() if wins else 0; al=-P[P<=0].mean() if wins<m else 0
            tot=float(R.sum())
            sub=[]
            for j in range(3):
                mask=msub[j][em]; sub.append(dict(n=int(mask.sum()),pips=float(P[mask].mean()) if mask.any() else None,R=float(R[mask].mean()) if mask.any() else None))
            res.update(permonth=m/SPAN,win=wins/m,wilson=wilson(wins,m),be=float(np.mean([x["r"][4] for x in T])),
              be_real=float(al/(al+aw)) if al+aw>0 else None,avgwin=float(aw),avgloss=float(al),
              pips=float(P.mean()),pips_ci=ci(sP),R=float(R.mean()),R_ci=ci(sR),
              pf=float(P[P>0].sum()/-P[P<0].sum()) if (P<0).any() else None,streak=streak,worst=float(R.min()),
              dd=float((np.maximum.accumulate(eq)-eq).max()),ntail=int((R<-1.2).sum()),totR=tot,
              best_name=MONTHS[int(sR.argmax())],best_sumR=float(sR.max()),best_share=float(sR.max()/tot) if tot>0 else None,
              sub=sub,stop_pips=float(np.median([x["r"][3] for x in T])),
              gross_pips=float(np.mean([x["z"][1] for x in T])),
              why={w:sum(x["r"][5]==w for x in T) for w in ("TARGET","STOP","STOP_GAP","TIME")})
            worst=T[int(R.argmin())]
            res["worst_at"]=dt.datetime.fromtimestamp(int(t[worst["e"]]),dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
            res["worst_pips"]=float(worst["r"][1]); res["minpips"]=float(P.min()); res["minpips_at"]=dt.datetime.fromtimestamp(int(t[T[int(P.argmin())]["e"]]),dt.timezone.utc).strftime("%Y-%m-%d")
            # ---- matched random control
            simR=np.zeros((NSEED,m)); simP=np.zeros((NSEED,m)); sim_m=np.zeros((NSEED,m),int)
            minpool=10**9
            for j,x in enumerate(T):
                s=x["s"]; sbx=s if mode=="break" else -s; eh=int(hour[x["e"]])
                pk=(sname,ex,eh,s,sbx,fl,round(float(x["q"]),6))
                vals=[]
                for d,k,e in pooldays[eh]:
                    v=I[d]
                    if not passes(v,sbx,fl): continue
                    D=atr[k] if ex=="S3" else x["q"]*v["w"]
                    r=sim(e,s,ex,D,S["exit"])
                    if r is not None: vals.append((r[0],r[1],mi[e]))
                vals=np.array(vals,float); minpool=min(minpool,len(vals))
                pick=vals[rng.integers(0,len(vals),NSEED)]
                simR[:,j]=pick[:,0]; simP[:,j]=pick[:,1]; sim_m[:,j]=pick[:,2].astype(int)
            mR=simR.mean(1); mP=simP.mean(1)
            res.update(rand_R=float(mR.mean()),rand_pips=float(mP.mean()),rand_lo=float(np.percentile(mR,2.5)),rand_hi=float(np.percentile(mR,97.5)),
                       rand_win=float((simP>0).mean()),pct=float(100*((mR<res["R"]).mean())),pct_pips=float(100*((mP<res["pips"]).mean())),minpool=minpool)
            # chance counts from the random seeds
            flat=(np.arange(NSEED)[:,None]*NM+sim_m).ravel()
            C=np.bincount(flat,minlength=NSEED*NM).reshape(NSEED,NM).astype(float)
            for nm,arr in (("R",simR),("pips",simP)):
                M=np.bincount(flat,arr.ravel(),NSEED*NM).reshape(NSEED,NM)
                den=WM@C.T
                with np.errstate(invalid="ignore"): boot=(WM@M.T)/den
                lo,hi=np.nanpercentile(boot,[2.5,97.5],axis=0)
                subpos=np.ones(NSEED,bool)
                for j in range(3):
                    with np.errstate(invalid="ignore"): subpos&=(M[:,msub[j]].sum(1)>0)
                res["ch_"+nm]=dict(above=float((lo>0).mean()),below=float((hi<0).mean()),sub3=float(subpos.mean()))
        print(key,time.time()-T0,flush=True)
json.dump(dict(cells=cells,meta=meta,span=SPAN,months=MONTHS,n=n,first=str(rows[0][0]),last=str(rows[-1][0]),nev=len(evs),runtime=time.time()-T0),open(OUT/"orb.json","w"),indent=1)
print("done",time.time()-T0)
