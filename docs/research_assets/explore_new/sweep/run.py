import io, json, time, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
T0=time.time()
REPO="/home/user/fx-royal-road-monitor"; OUT="/tmp/claude-0/s/297670254253/scratchpad/explore_new/sweep"
CUT=pd.Timestamp("2025-07-01T00:00:00Z"); PIP=1e-4; NY=ZoneInfo("America/New_York")
# --- load: stop reading at the first row >= CUT (rows are time ordered)
lines=[]
with open(f"{REPO}/data/ohlc/yf_eurusd_h1_730d_20261222.csv") as f:
    lines.append(f.readline())
    for ln in f:
        if pd.Timestamp(ln.split(",",1)[0])>=CUT: break
        lines.append(ln)
d=pd.read_csv(io.StringIO("".join(lines))); d["t"]=pd.to_datetime(d.t_utc,utc=True)
assert d.t.max()<CUT and d.t.is_monotonic_increasing
raw_n=len(d)
ny=d.t.dt.tz_convert(NY)
# trading day = NY 17:00 boundary (label = date of the closing 17:00); week = Monday of that label
day=(ny+pd.Timedelta(hours=7)).dt.date
wd=pd.to_datetime(day).dt.weekday
stale=(wd>=5)                       # bars opening Fri>=17:00 NY .. Sun<17:00 NY
STALE_N=int(stale.sum()); STALE_FLAT=int(((d.high==d.low)&stale).sum())
d=d[~stale].reset_index(drop=True); ny=ny[~stale].reset_index(drop=True); day=day[~stale].reset_index(drop=True)
n=len(d)
o,h,l,c=(d[x].to_numpy(float) for x in ("open","high","low","close"))
T=np.array([int(x.timestamp()) for x in d.t]); hour=(T//3600)%24
dd_=pd.to_datetime(day); week=(dd_-pd.to_timedelta(dd_.dt.weekday,unit="D")).to_numpy()
day=dd_.to_numpy()
ny17=((ny.dt.hour==17)&(ny.dt.minute==0)).to_numpy()
spread=np.where(ny17,2.5,np.where((hour>=7)&(hour<20),0.6,1.0))*PIP
SE=0.2*PIP; SS=0.5*PIP
# eligibility of an ENTRY bar e (signal bar e-1)
mon=pd.to_datetime(week)
wstart=np.array([int(dt.datetime.combine((m-pd.Timedelta(days=1)).date(),dt.time(17),NY).timestamp()) for m in mon])
wlast=np.array([int(dt.datetime.combine((m+pd.Timedelta(days=4)).date(),dt.time(15),NY).timestamp()) for m in mon])
elig=(T-wstart>=7200)&(T<wlast)
elig[0]=False
elig[1:]&=(T[1:]-T[:-1]-3600)<=300
# events
ev=pd.read_csv(f"{REPO}/owner_inputs/history_events_long.csv")
ev["ts"]=pd.to_datetime(ev.ts_utc,utc=True); ev=ev[ev.ts<CUT+pd.Timedelta("2h")]
evt=np.unique([int(x.timestamp()) for x in ev.ts])
near=np.zeros(n,bool)
for x in evt: near|=(T<=x+7200)&(T+3600>x-7200)
# --- reference levels known at bar k
g=pd.DataFrame(dict(day=day,week=week,h=h,l=l,hour=hour))
dg=g.groupby("day").agg(h=("h","max"),l=("l","min")); wg=g.groupby("week").agg(h=("h","max"),l=("l","min"))
asia=g[g.hour<7].groupby("day").agg(h=("h","max"),l=("l","min"),n=("h","size"))
REF={}
for name,tab,key in (("PD",dg.shift(1),g.day),("PW",wg.shift(1),g.week),("ASIA",asia,g.day)):
    REF[name]=(tab.h.reindex(key).to_numpy(), tab.l.reindex(key).to_numpy())
# ASIA only usable once the session is complete (07:00 UTC up to the NY 17:00 day end)
ah,al=REF["ASIA"]; usable=(hour>=7)&(hour<=22)&~((hour>=21)&(ny.dt.hour.to_numpy()>=17))
REF["ASIA"]=(np.where(usable,ah,np.nan),np.where(usable,al,np.nan))
TOL=1e-9
def signals(kind,ref):
    """list of (k, side, ref_mid); first qualifying bar per (day, reference side)"""
    rh,rl=REF[ref]; out=[]
    with np.errstate(invalid="ignore"):
        for upper in (True,False):
            pierce=(h-rh>=1.2*PIP-TOL) if upper else (rl-l>=1.2*PIP-TOL)
            if kind=="FAIL": cond=pierce&((c<rh-TOL) if upper else (c>rl+TOL)); side=-1 if upper else 1
            else:            cond=pierce&((c>rh+TOL) if upper else (c<rl-TOL)); side=1 if upper else -1
            seen=set()
            for k in np.flatnonzero(cond):
                if day[k] in seen: continue
                seen.add(day[k]); out.append((int(k),side,(rh[k]+rl[k])/2))
    return sorted(out)

def sim(E,s,risk,rew):
    """entry bars E (array), side s, stop distance / target distance in price from the entry price.
    returns net pips (nan = still open at data end), exit bar, reason"""
    E=np.asarray(E); m=len(E)
    W=E[:,None]+np.arange(24); inr=W<n; Wc=np.minimum(W,n-1)
    valid=inr&(week[Wc]==week[E][:,None])
    entry=o[E]+spread[E]+SE if s==1 else o[E]-SE
    stop=(entry-s*risk)[:,None]; tgt=(entry+s*rew)[:,None]
    ask=0.0 if s==1 else spread[Wc]
    oo,hh,ll,cc=o[Wc]+ask,h[Wc]+ask,l[Wc]+ask,c[Wc]+ask
    hs=valid&((ll<=stop+TOL) if s==1 else (hh>=stop-TOL))
    ht=valid&((hh>=tgt-TOL) if s==1 else (ll<=tgt+TOL))
    hit=hs|ht; any_=hit.any(1); j=np.where(any_,hit.argmax(1),valid.sum(1)-1)
    r=np.arange(m)
    gap=s*(oo[r,j]-stop[:,0])<=TOL
    px=np.where(any_, np.where(hs[r,j], np.where(gap,oo[r,j],stop[:,0])-s*SS, tgt[:,0]), cc[r,j])
    why=np.where(any_, np.where(hs[r,j],np.where(gap,"STOP_GAP","STOP"),"TARGET"),
                 np.where(valid.sum(1)==24,"TIME","WEEK"))
    open_=(~any_)&(valid.sum(1)<24)&(Wc[r,j]==n-1)
    pips=np.where(open_,np.nan,s*(px-entry)/PIP)
    return pips,Wc[r,j],why

def trades(kind,ref,tg):
    out=[]; drop=dict(ineligible=0,beyond_stop=0,no_t3=0,open_end=0)
    for k,s,mid in signals(kind,ref):
        e=k+1
        if e>=n or not elig[e]: drop["ineligible"]+=1; continue
        stop=(l[k]-2*PIP) if s==1 else (h[k]+2*PIP)
        if s*(o[e]-stop)<=TOL: drop["beyond_stop"]+=1; continue
        entry=o[e]+spread[e]+SE if s==1 else o[e]-SE
        risk=s*(entry-stop)
        if tg=="T1": rew=risk
        elif tg=="T2": rew=2*risk
        elif kind=="FAIL":
            rew=s*(mid-entry)
            if rew<=TOL: drop["no_t3"]+=1; continue
        else:
            rew=abs(entry-mid)      # true breakout: same distance, projected with the break
        p,x,why=sim([e],s,risk,rew)
        if np.isnan(p[0]): drop["open_end"]+=1; continue
        out.append(dict(k=k,e=e,s=s,risk=risk,rew=rew,pips=float(p[0]),R=float(p[0]*PIP/risk),x=int(x[0]),why=str(why[0])))
    return out,drop

MONTHS=sorted(d.t.dt.strftime("%Y-%m").unique()); ms=d.t.dt.strftime("%Y-%m").to_numpy()
mi=np.array([MONTHS.index(m) for m in ms]); NM=len(MONTHS)
span=(T[-1]+3600-T[0])/86400/30.4375
SUB=np.array([0 if m<="2024-08" else (1 if m<="2025-01" else 2) for m in MONTHS])
rng=np.random.default_rng(20261223)
BOOT=rng.integers(0,NM,(2000,NM))
BC=np.stack([np.bincount(b,minlength=NM) for b in BOOT]).astype(float)   # 2000 x NM multiplicities
NSEED=1000
SL={"ALL":np.ones(n,bool),"NOEV":None,"LON":(hour>=7)&(hour<16),"REST":~((hour>=7)&(hour<16))}
def in_slice(sl,k,e):
    if sl=="NOEV": return not (near[k] or near[e])
    return bool(SL[sl][e])
def wilson(w,N,z=1.959964):
    p=w/N; q=1+z*z/N; ctr=(p+z*z/(2*N))/q; hw=z*np.sqrt(p*(1-p)/N+z*z/(4*N*N))/q
    return [float(ctr-hw),float(ctr+hw)]
pools={}
def pool(sl,hr):
    key=(sl=="NOEV",hr)
    if key not in pools:
        m=elig&(hour==hr)
        if sl=="NOEV": m=m&~near&~np.r_[False,near[:-1]]
        pools[key]=np.flatnonzero(m)
    return pools[key]
cache={}
def stats(tr,sl,cid):
    N=len(tr)
    if N==0: return dict(n=0)
    tr=sorted(tr,key=lambda t:(t["x"],t["e"]))
    R=np.array([t["R"] for t in tr]); P=np.array([t["pips"] for t in tr]); em=mi[[t["e"] for t in tr]]
    cnt=np.bincount(em,minlength=NM); sR=np.bincount(em,R,NM); sP=np.bincount(em,P,NM)
    den=BC@cnt; ok=den>0
    ci=lambda s:[float(x) for x in np.percentile((BC@s)[ok]/den[ok],[2.5,97.5])]
    streak=cur=0
    for p in P:
        cur=cur+1 if p<=0 else 0; streak=max(streak,cur)
    eq=np.r_[0,np.cumsum(R)]
    neg=-P[P<0].sum(); tot=float(R.sum())
    sub=[]
    for q in range(3):
        m=SUB[em]==q
        sub.append(dict(n=int(m.sum()),R=float(R[m].mean()) if m.any() else None,pips=float(P[m].mean()) if m.any() else None))
    out=dict(n=N,permonth=N/span,win=float((P>0).mean()),wilson=wilson(int((P>0).sum()),N),
        be=float(np.mean([(t["risk"]+SS)/(t["rew"]+t["risk"]+SS) for t in tr])),
        pips=float(P.mean()),pips_ci=ci(sP),R=float(R.mean()),R_ci=ci(sR),
        pf=float(P[P>0].sum()/neg) if neg>0 else None,streak=streak,worst=float(R.min()),
        dd=float((np.maximum.accumulate(eq)-eq).max()),tail=int((R<-1.2-1e-9).sum()),totR=tot,
        best_month=MONTHS[int(sR.argmax())],best_R=float(sR.max()),share=float(sR.max()/tot) if tot>0 else None,
        sub=sub,all3=all(x["R"] is not None and x["R"]>0 for x in sub),
        med_risk=float(np.median([t["risk"]/PIP for t in tr])),med_rew=float(np.median([t["rew"]/PIP for t in tr])),
        why={w:sum(t["why"]==w for t in tr) for w in ("TARGET","STOP","STOP_GAP","TIME","WEEK")})
    # random control: same entry hour, side, stop and target distances
    r=np.random.default_rng([20261223,cid])
    SR=np.zeros((NSEED,NM)); SP=np.zeros((NSEED,NM)); CN=np.zeros((NSEED,NM))
    rows=np.arange(NSEED)
    for t in tr:
        E=pool(sl,int(hour[t["e"]]))
        key=(sl=="NOEV",int(hour[t["e"]]),t["s"],t["risk"],t["rew"])
        if key not in cache:
            p,_,_=sim(E,t["s"],t["risk"],t["rew"]); good=~np.isnan(p); cache[key]=(E[good],p[good])
        E,p=cache[key]
        j=r.integers(0,len(E),NSEED); m=mi[E[j]]
        np.add.at(SR,(rows,m),p[j]*PIP/t["risk"]); np.add.at(SP,(rows,m),p[j]); np.add.at(CN,(rows,m),1)
    mR=SR.sum(1)/N; mP=SP.sum(1)/N
    out["rand"]=dict(R=float(mR.mean()),pips=float(mP.mean()),lo=float(np.percentile(mR,2.5)),hi=float(np.percentile(mR,97.5)),
                     pct=float(100*((mR<out["R"]).mean()+0.5*(mR==out["R"]).mean())))
    DEN=CN@BC.T; V=(SR@BC.T)/np.where(DEN>0,DEN,np.nan)
    q=np.nanpercentile(V,[2.5,97.5],axis=1)
    al=np.ones(NSEED,bool)
    for s_ in range(3):
        m=SUB==s_; al&=(CN[:,m].sum(1)>0)&(SR[:,m].sum(1)>0)
    out["chance"]=dict(above=float((q[0]>0).mean()),below=float((q[1]<0).mean()),all3=float(al.mean()))
    return out

res=dict(cells={},drops={},all_trades={})
cid=0
for kind in ("FAIL","BREAK"):
    for ref in ("PD","PW","ASIA"):
        for tg in ("T1","T2","T3"):
            tr,drop=trades(kind,ref,tg)
            res["drops"][f"{kind}|{ref}|{tg}"]=dict(drop,signals=len(signals(kind,ref)))
            res["all_trades"][f"{kind}|{ref}|{tg}"]=tr
            for sl in SL:
                cid+=1
                res["cells"][f"{kind}|{ref}|{tg}|{sl}"]=stats([t for t in tr if in_slice(sl,t["k"],t["e"])],sl,cid)
# independent scalar re-simulation of every real trade
def scalar(t):
    e,s=t["e"],t["s"]; entry=o[e]+spread[e]+SE if s==1 else o[e]-SE
    stop=entry-s*t["risk"]; tgt=entry+s*t["rew"]
    for i in range(e,n):
        a=0 if s==1 else spread[i]
        oo,hh,ll,cc=o[i]+a,h[i]+a,l[i]+a,c[i]+a
        if (ll<=stop+TOL if s==1 else hh>=stop-TOL):
            return s*((oo if s*(oo-stop)<=TOL else stop)-s*SS-entry)/PIP
        if (hh>=tgt-TOL if s==1 else ll<=tgt+TOL): return s*(tgt-entry)/PIP
        if i-e==23 or (i+1<n and week[i+1]!=week[e]): return s*(cc-entry)/PIP
bad=sum(abs(scalar(t)-t["pips"])>1e-6 for v in res["all_trades"].values() for t in v)
tk=np.diff(np.unique(np.round(np.r_[o,h,l,c],6))); tk=tk[(tk>5e-5)]
ticks=d.high.to_numpy()
res["meta"]=dict(raw_n=raw_n,n=n,stale=STALE_N,stale_flat=STALE_FLAT,first=str(d.t.iloc[0]),last=str(d.t.iloc[-1]),span=span,
    months=NM,events=int(len(evt)),near=int(near.sum()),elig=int(elig.sum()),mismatch=int(bad),
    tick_med=float(np.median(tk[tk<2e-4])/PIP),
    asia_days=int(len(asia)),asia_short=int((asia.n<7).sum()),runtime=time.time()-T0)
res.pop("all_trades")
json.dump(res,open(f"{OUT}/res.json","w"))
print(res["meta"]); print(json.dumps(res["drops"]))
for k,v in res["cells"].items():
    if v["n"]: print(k,v["n"],"win %.0f be %.0f R %+.3f [%+.3f,%+.3f] pips %+.2f pct %.0f"%(100*v["win"],100*v["be"],v["R"],*v["R_ci"],v["pips"],v["rand"]["pct"]),["%+.2f"%x["R"] if x["R"] is not None else None for x in v["sub"]],"dd %.0f tail %d"%(v["dd"],v["tail"]))
