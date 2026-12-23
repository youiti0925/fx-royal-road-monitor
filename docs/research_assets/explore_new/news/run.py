import sys, json, time, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
sys.dont_write_bytecode=True
sys.path.insert(0,"/home/user/fx-royal-road-monitor/src")
from fx_monitor.market import bars as B, clock
from fx_monitor.structure import waves as W
T0=time.time()
ROOT="/home/user/fx-royal-road-monitor/"
CUTS="2025-07-01"; CUT=pd.Timestamp("2025-07-01",tz="UTC")
PIP=1e-4; NSEED=1000; NBOOT=2000
rows=[]
with open(ROOT+"data/ohlc/yf_eurusd_h1_730d_20261222.csv") as f:
    next(f)
    for line in f:
        p=line.strip().split(",")
        if p[0][:10]>=CUTS: break
        rows.append(tuple(p[:5]))
b=B._from_rows("H1",rows); n=len(b); o,h,l,c,t,tc=b.o,b.h,b.l,b.c,b.t,b.t_close
assert t.max()<CUT.timestamp() and (np.diff(t)>0).all()
atr=W.wilder_atr14(b,W.gap_flags(b))
TS=pd.to_datetime(t,unit="s",utc=True)
ny=TS.tz_convert("America/New_York")
hour=np.array(TS.hour); month=np.array(TS.strftime("%Y-%m")); MONTHS=sorted(set(month))
mi=np.array([MONTHS.index(m) for m in month])
spread=np.where((hour>=7)&(hour<20),0.6,1.0); spread[np.array(ny.hour)==17]=2.5; spread=spread*PIP
SE,SS=0.2*PIP,0.5*PIP
week=np.array([clock.trading_week_start(int(x)) for x in t])
fri=np.array([clock.friday_cutoff(int(x)) for x in t])
def next17(x):
    d=dt.datetime.fromtimestamp(int(x),ZoneInfo("America/New_York"))
    u=d.replace(hour=17,minute=0,second=0,microsecond=0)
    if u<=d: u+=dt.timedelta(days=1)
    return int(u.timestamp())
ny17=np.array([next17(x) for x in t])
EXITS=["H4","H12","NY17","TS15"]
# signal bar k -> entry bar e1=k+1; ATR as of k-1
elig=np.zeros(n,bool)
for k in range(1,n-1):
    e1=k+1
    elig[k]=(t[e1]-t[k]==3600) and (t[e1]-week[e1]>=7200) and (t[e1]<fri[e1]+300-7200) and not np.isnan(atr[k-1])
def sim(k,s,ex):
    e=k+1; A=atr[k-1]
    entry=o[e]+spread[e]+SE if s==1 else o[e]-SE
    risk=(1.5 if ex=="TS15" else 2.0)*A
    stop=entry-s*risk; tgt=entry+s*1.5*A if ex=="TS15" else None
    px=None
    for i in range(e,n):
        ask=0.0 if s==1 else spread[i]
        oo,hh,ll,cc=o[i]+ask,h[i]+ask,l[i]+ask,c[i]+ask
        if i>e and s*(oo-stop)<=0: px,why=oo-s*SS,"STOP_GAP"; break
        if (ll<=stop if s==1 else hh>=stop): px,why=stop-s*SS,"STOP"; break
        if tgt is not None and (hh>=tgt if s==1 else ll<=tgt): px,why=tgt,"TARGET"; break
        last_week=(tc[i]>=fri[e]) or (i+1<n and week[i+1]!=week[e])
        if last_week: px,why=cc,"FRI"; break
        if (ex=="H4" and i-e+1>=4) or (ex=="H12" and i-e+1>=12): px,why=cc,"TIME"; break
        if ex=="NY17" and (tc[i]>=ny17[e] or (i+1<n and t[i+1]>=ny17[e])): px,why=cc,"TIME"; break
    if px is None: return None
    pips=s*(px-entry)/PIP; rp=risk/PIP
    be=(rp+0.5)/(1.5*A/PIP+rp+0.5) if ex=="TS15" else np.nan
    return (pips/rp,pips,i,be,why,rp)
CACHE={(k,s,ex):sim(k,s,ex) for ex in EXITS for s in (1,-1) for k in np.flatnonzero(elig)}

# ---- events
ev=pd.read_csv(ROOT+"owner_inputs/history_events_long.csv")
ev["ts"]=pd.to_datetime(ev.ts_utc,utc=True)
ev=ev[ev.ts<CUT].copy()
fam={"Non-Farm Employment Change":"NFP","CPI m/m":"CPI","Federal Funds Rate":"FOMC","FOMC Statement":"FOMC","FOMC Press Conference":"FOMC",
     "Main Refinancing Rate":"ECB","Monetary Policy Statement":"ECB","ECB Press Conference":"ECB"}
ev["fam"]=ev["name"].map(fam); ev["unver"]=ev.checked_by.str.endswith("unverified")
ev["bar"]=ev.ts.dt.floor("h")
idx={int(x):i for i,x in enumerate(t)}
FAMS=["NFP","CPI","FOMC","ECB"]
counts=dict(rows=len(ev),unver_rows=int(ev.unver.sum()),ts_events=int(ev.ts.nunique()),
            ver_ts_events=int(ev[~ev.unver].ts.nunique()))
def events_from(df):
    g=df.groupby(["fam","bar"],sort=True).agg(nrows=("name","size"),first_ts=("ts","min")).reset_index()
    out=[]
    for r in g.itertuples():
        e=idx.get(int(r.bar.timestamp()))
        d=dict(fam=r.fam,bar=r.bar.strftime("%Y-%m-%d %H:%M"),first=r.first_ts.strftime("%H:%M"),e=e)
        if e is None: d["drop"]="発表を含む足がデータに無い"
        elif e+1>=n or t[e+1]-t[e]!=3600: d["drop"]="次の足が連続していない"
        elif np.isnan(atr[e-1]): d["drop"]="ATR の助走不足"
        else:
            d["drop"]=None; d["re"]=float((c[e]-o[e])/atr[e-1])
            if not elig[e]: d["drop"]="週の始め・終わりの 2 時間"
        out.append(d)
    return out
EV=events_from(ev[~ev.unver])
UNV=events_from(ev[ev.unver])
counts.update(bar_events=len(EV),dropped=[d for d in EV if d["drop"]],
    usable={f:sum(d["fam"]==f and not d["drop"] for d in EV) for f in FAMS},
    bar_by_fam={f:sum(d["fam"]==f for d in EV) for f in FAMS})
span=(tc[-1]-t[0])/86400/30.4375
rng0=np.random.default_rng(20261223)
BOOT=rng0.integers(0,len(MONTHS),(NBOOT,len(MONTHS)))
WT=np.stack([np.bincount(r,minlength=len(MONTHS)) for r in BOOT]).astype(float)  # (B,M)
def wilson(w,nn,z=1.959964):
    p=w/nn; d=1+z*z/nn; ctr=(p+z*z/(2*nn))/d; hw=z*np.sqrt(p*(1-p)/nn+z*z/(4*nn*nn))/d
    return [float(ctr-hw),float(ctr+hw)]
SUBS=[("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")]
def ci_of(vals,em):
    cnt=np.bincount(em,minlength=len(MONTHS)); s=np.bincount(em,vals,len(MONTHS))
    den=WT@cnt; ok=den>0
    return [float(x) for x in np.percentile((WT@s)[ok]/den[ok],[2.5,97.5])]
def stats(tr):
    nn=len(tr)
    if nn==0: return dict(n=0)
    tr=sorted(tr,key=lambda x:(x[1][2],x[0]))
    R=np.array([x[1][0] for x in tr]); P=np.array([x[1][1] for x in tr]); em=np.array([mi[x[0]+1] for x in tr])
    mon=month[[x[0]+1 for x in tr]]
    w=P>0; pos=P[w]; neg=-P[~w]
    if not np.isnan(tr[0][1][3]): be=float(np.mean([x[1][3] for x in tr])); betype="式"
    elif len(pos) and len(neg): be=float(neg.mean()/(neg.mean()+pos.mean())); betype="実績"
    else: be=None; betype="実績"
    st=cur=0
    for p in P:
        cur=cur+1 if p<=0 else 0; st=max(st,cur)
    eq=np.r_[0,np.cumsum(R)]; dd=float((np.maximum.accumulate(eq)-eq).max())
    sR=np.bincount(em,R,len(MONTHS)); tot=float(R.sum())
    subs=[]
    for lo,hi in SUBS:
        m=(mon>=lo)&(mon<=hi)
        subs.append(dict(n=int(m.sum()),R=float(R[m].mean()) if m.any() else None,pips=float(P[m].mean()) if m.any() else None))
    return dict(n=nn,permonth=nn/span,win=float(w.mean()),wilson=wilson(int(w.sum()),nn),be=be,betype=betype,
        pips=float(P.mean()),pips_ci=ci_of(P,em),R=float(R.mean()),R_ci=ci_of(R,em),
        pf=float(pos.sum()/neg.sum()) if neg.sum()>0 else None,streak=st,worst=float(R.min()),dd=dd,
        ntail=int((R<-1.2).sum()),tot=tot,best=float(sR.max()),best_name=MONTHS[int(sR.argmax())],
        share=float(sR.max()/tot) if tot>0 else None,sub=subs,
        all3=all(x["n"]>0 and x["pips"]>0 for x in subs),all3R=all(x["n"]>0 and x["R"]>0 for x in subs),
        why={k:sum(x[1][4]==k for x in tr) for k in ("TARGET","STOP","STOP_GAP","TIME","FRI")})
event_k={d["e"] for d in EV+UNV if d["e"] is not None}
POOL={}
for (k,s,ex),r in CACHE.items():
    if r is None or int(k) in event_k: continue
    POOL.setdefault((ex,s,int(hour[k+1])),[]).append((r[0],r[1],mi[k+1]))
POOL={k:np.array(v,float) for k,v in POOL.items()}
SUBI=np.array([0 if m<="2024-08" else 1 if m<="2025-01" else 2 for m in MONTHS])
def control(tr,real,seed):
    rng=np.random.default_rng(seed)
    g={}
    for k,r,s,ex in tr: g[(ex,s,int(hour[k+1]))]=g.get((ex,s,int(hour[k+1])),0)+1
    picks=[]
    for key,cnt in sorted(g.items()):
        pool=POOL[key]; picks.append(pool[rng.integers(0,len(pool),(NSEED,cnt))])
    X=np.concatenate(picks,1)  # seeds x n x 3
    R,P,M=X[:,:,0],X[:,:,1],X[:,:,2].astype(int)
    mR=R.mean(1); mP=P.mean(1)
    # chance rates for the two counting criteria, same statistic as the real cell
    S=np.zeros((NSEED,len(MONTHS))); C=np.zeros_like(S)
    rows_=np.repeat(np.arange(NSEED),R.shape[1])
    np.add.at(S,(rows_,M.ravel()),R.ravel()); np.add.at(C,(rows_,M.ravel()),1)
    den=C@WT.T; num=S@WT.T
    q=np.where(den>0,num/np.where(den>0,den,1),np.nan)
    qq=np.nanpercentile(q,[2.5,97.5],axis=1)
    si=SUBI[M]; a3=np.ones(NSEED,bool)
    for j in range(3):
        m=si==j; a3&=(m.sum(1)>0)&((P*m).sum(1)>0)
    return dict(R=float(mR.mean()),pips=float(mP.mean()),pct=float(((mR<real["R"]).mean()+0.5*(mR==real["R"]).mean())*100),
                pct_pips=float(((mP<real["pips"]).mean())*100),
                p_above=float((qq[0]>0).mean()),p_below=float((qq[1]<0).mean()),p_all3=float(a3.mean()))
cells=[]; ci_=0
for f in FAMS:
    for rule in ("CONT","REV"):
        for X in (0.5,1.0,1.5):
            for ex in EXITS:
                tr=[]
                for d in EV:
                    if d["fam"]!=f or d["drop"] or abs(d["re"])<X: continue
                    s=int(np.sign(d["re"]))*(1 if rule=="CONT" else -1)
                    r=CACHE[(d["e"],s,ex)]
                    if r is not None: tr.append((d["e"],r,s,ex))
                st=stats([(k,r) for k,r,_,_ in tr])
                cell=dict(fam=f,rule=rule,X=X,exit=ex,**st)
                if tr: cell["ctl"]=control(tr,st,1000+ci_)
                ci_+=1; cells.append(cell)
# ---- describe
ev_bars={idx[int(x.timestamp())] for x in ev.bar if int(x.timestamp()) in idx}
contig=np.r_[np.diff(t)==3600,False]
rng_=(h-l)/PIP; exc=np.maximum(h-o,o-l)/PIP
gap=np.full(n,np.nan); gap[:-1]=np.abs(o[1:]-c[:-1])/PIP; gap[~contig]=np.nan
pre=np.full(n,np.nan); pre[1:]=np.abs(o[1:]-c[:-1])/PIP; pre[1:][np.diff(t)!=3600]=np.nan
atrprev=np.r_[np.nan,atr[:-1]]/PIP
metrics=dict(range=rng_,exc=exc,gap=gap,pre=pre,range_atr=rng_/atrprev)
ordinary=np.ones(n,bool); ordinary[list(ev_bars)]=False
def q(a):
    a=np.asarray(a,float); a=a[~np.isnan(a)]
    return dict(n=len(a),med=float(np.median(a)),p75=float(np.percentile(a,75)),p90=float(np.percentile(a,90)),max=float(a.max()),mean=float(a.mean()))
desc={}
allev={}
for f in FAMS+["ALL"]:
    es=sorted({idx[int(x.timestamp())] for x,ff in zip(ev.bar,ev.fam) if int(x.timestamp()) in idx and (f=="ALL" or ff==f)})
    d={}
    for name,v in metrics.items():
        E_=v[es]
        base=[v[ordinary&(hour==hour[e])] for e in es]
        base=[x[~np.isnan(x)] for x,e in zip(base,es) if not np.isnan(v[e])]
        E_=E_[~np.isnan(E_)]
        # ordinary distribution weighted by the event hour mix
        vals=np.concatenate(base); wts=np.concatenate([np.full(len(x),1/len(x)) for x in base])
        o_=np.argsort(vals); vals=vals[o_]; cw=np.cumsum(wts[o_])/wts.sum()
        oq={k:float(vals[min(np.searchsorted(cw,p),len(vals)-1)]) for k,p in (("med",.5),("p75",.75),("p90",.9),("p95",.95))}
        oq["mean"]=float((vals*wts[o_]).sum()/wts.sum()); oq["max"]=float(vals.max())
        over95=int(sum(x>np.percentile(y,95) for x,y in zip(E_,base)))
        d[name]=dict(ev=q(E_),ord=oq,over95=over95)
    desc[f]=d
unv=[]
for d in UNV:
    u=dict(d); e=d["e"]
    if e is not None: u.update(range=float(rng_[e]),gap=float(gap[e]),range_atr=float(rng_[e]/atrprev[e]))
    unv.append(u)
events=[dict(d,range=float(rng_[d["e"]]),gap=float(gap[d["e"]])) if d["e"] is not None else d for d in EV]
json.dump(dict(counts=counts,cells=cells,desc=desc,unv=unv,events=events,span=span,months=MONTHS,nbar=n,
  first=str(TS[0]),last=str(TS[-1]),runtime=time.time()-T0),open("result.json","w"),default=lambda x: x.item())
print("runtime",time.time()-T0,n,span)
