import sys, json, numpy as np, pandas as pd
CUT=pd.Timestamp(sys.argv[1] if len(sys.argv)>1 else "2025-07-01",tz="UTC")
ROOT="/home/user/fx-royal-road-monitor"
d=pd.read_csv(ROOT+"/data/ohlc/yf_eurusd_h1_730d_20261222.csv")
d["t"]=pd.to_datetime(d.t_utc,utc=True); nall=len(d)
d=d[d.t<CUT].sort_values("t").reset_index(drop=True)
assert d.t.max()<pd.Timestamp("2025-07-01",tz="UTC")
ny=d.t.dt.tz_convert("America/New_York"); ld=d.t.dt.tz_convert("Europe/London")
sh=ny.dt.tz_localize(None)+pd.Timedelta(hours=7)        # Sun17:00NY -> Mon 00:00
inweek=sh.dt.weekday<5
print("rows total",nall,"loaded",len(d),"last",d.t.max(),"outside week",(~inweek).sum())
d=d[inweek].reset_index(drop=True); ny=ny[inweek].reset_index(drop=True); ld=ld[inweek].reset_index(drop=True); sh=sh[inweek].reset_index(drop=True)
wk0=(sh.dt.normalize()-pd.to_timedelta(sh.dt.weekday,unit="D"))
hrs_in=((sh-wk0)/pd.Timedelta(hours=1)).to_numpy()
wk=wk0.to_numpy().astype("int64")
elig=(hrs_in>=2)&(hrs_in<118)
ep=(d.t.astype("int64")//10**9).to_numpy() if str(d.t.dtype).endswith("ns, UTC]") else np.array([x.timestamp() for x in d.t])
ep=np.array([x.timestamp() for x in d.t])
o,h,l,c=[d[x].to_numpy() for x in "open high low close".split()]
uh=d.t.dt.hour.to_numpy(); nyh=ny.dt.hour.to_numpy(); ldh=ld.dt.hour.to_numpy()
P=1e-4
sp=np.where((uh>=7)&(uh<=19),0.6,1.0); sp[nyh==17]=2.5
n=len(d)
def trade(e,side,Tout):
    """returns net pips, cost pips, reason, exit idx"""
    if not elig[e]: return None
    if side==1: ent=o[e]+(sp[e]+0.2)*P; stop=ent-40*P
    else: ent=o[e]-0.2*P; stop=ent+40*P
    i=e
    while i<n:
        if wk[i]!=wk[e]:   # forced exit at close of last bar of week
            j=i-1; px=c[j]+(0 if side==1 else sp[j]*P); why="WEEK"; cost=(sp[e] if side==1 else sp[j])+0.2; xi=j; break
        a=0 if side==1 else sp[i]*P
        if i>e:
            if side==1 and o[i]<=stop: px=o[i]-0.5*P; why="GAP"; cost=sp[e]+0.7; xi=i; break
            if side==-1 and o[i]+a>=stop: px=o[i]+a+0.5*P; why="GAP"; cost=sp[i]+0.7; xi=i; break
            if ep[i]>=Tout: px=o[i]+a; why="TIME"; cost=(sp[e] if side==1 else sp[i])+0.2; xi=i; break
        if side==1 and l[i]<=stop: px=stop-0.5*P; why="STOP"; cost=sp[e]+0.7; xi=i; break
        if side==-1 and h[i]+a>=stop: px=stop+0.5*P; why="STOP"; cost=sp[i]+0.7; xi=i; break
        i+=1
    else: return None
    return side*(px-ent)/P, cost, why, xi
# precompute per bar, side, duration
def allbars(side,dur):
    out=np.full(n,np.nan); cst=np.full(n,np.nan); why=[None]*n; xi=np.full(n,-1)
    for e in range(n):
        r=trade(e,side,ep[e]+dur*3600)
        if r: out[e],cst[e],why[e],xi[e]=r
    return out,cst,why,xi
ev=pd.read_csv(ROOT+"/owner_inputs/history_events_long.csv"); evt=pd.to_datetime(ev.ts_utc,utc=True); evt=evt[evt<CUT]
SL=set(evt.dt.tz_convert("Europe/London").dt.date); SN=set(evt.dt.tz_convert("America/New_York").dt.date)
lddate=ld.dt.date.to_numpy(); nydate=ny.dt.date.to_numpy()
ym=d.t.dt.strftime("%Y-%m").to_numpy()
months=sorted(set(ym)); mi=np.array([months.index(x) for x in ym]); NM=len(months)
span=(ep[-1]+3600-ep[0])/86400/30.4375
rng=np.random.default_rng(7); BOOT=rng.integers(0,NM,(2000,NM))
def wilson(w,N,z=1.959964):
    p=w/N; D=1+z*z/N; c_=(p+z*z/(2*N))/D; hw=z*np.sqrt(p*(1-p)/N+z*z/(4*N*N))/D; return c_-hw,c_+hw
def subof(m): return 0 if m<="2024-08" else (1 if m<="2025-01" else 2)
sub=np.array([subof(x) for x in ym])
CACHE={}
def res(side,dur):
    if (side,dur) not in CACHE: CACHE[(side,dur)]=allbars(side,dur)
    return CACHE[(side,dur)]
SPEC={"W1":("L",7,[(4,-1)]),"W2":("L",8,[(8,-1)]),"W3":("N",11,[(5,1)]),"W4":("L",16,[(5,1)]),"W5":("L",8,[(8,-1),(5,1)])}
def series(legs,mirror):
    """net, gross per start bar for the (possibly 2-leg) cycle"""
    net=np.zeros(n); cst=np.zeros(n); stops=np.zeros(n); T=ep.copy(); idx=np.arange(n); ok=np.ones(n,bool); xi=np.arange(n)
    for dur,s in legs:
        s2=-s if mirror else s
        a,cc,why,x=res(s2,dur)
        # leg start bar: bar with ep==T
        j=np.searchsorted(ep,T); j2=np.clip(j,0,n-1); ok&=(j<n)&(ep[j2]==T)
        v=a[j2]; ok&=~np.isnan(v); net+=np.where(ok,v,0); cst+=np.where(ok,cc[j2],0)
        stops+=np.array([1 if (why[k] in("STOP","GAP")) else 0 for k in j2]); xi=x[j2]
        T=T+dur*3600
    net[~ok]=np.nan
    return net,cst,stops,xi
OUT={}; TR={}
for name,(tz,h0,legs) in SPEC.items():
    for mirror in (False,True):
        net,cst,stops,xi=series(legs,mirror)
        hh=ldh if tz=="L" else nyh; dd=lddate if tz=="L" else nydate; S=SL if tz=="L" else SN
        base=(hh==h0)&~np.isnan(net)
        isS=np.array([x in S for x in dd])
        for exS in (False,True):
            sel=base&~(isS&exS); ix=np.flatnonzero(sel)
            p=net[ix]; g=p+cst[ix]; R=p/40; m=mi[ix]; N=len(p)
            cnt=np.bincount(m,minlength=NM); den=cnt[BOOT].sum(1)
            def ci(v): s_=np.bincount(m,v,NM); return np.percentile(s_[BOOT].sum(1)/den,[2.5,97.5])
            W=(p>0).sum(); aw=p[p>0].mean(); al=-p[p<=0].mean()
            st=cur=0
            for q in p:
                cur=cur+1 if q<=0 else 0; st=max(st,cur)
            eq=np.r_[0,np.cumsum(R)]; sR=np.bincount(m,R,NM)
            subs=[p[sub[ix]==k].mean() for k in range(3)]; subg=[g[sub[ix]==k].mean() for k in range(3)]
            # control: random start bars (any hour), same cycle, same count, 1000 seeds
            pool=net[~np.isnan(net)]; poolg=(net+cst)[~np.isnan(net)]
            r2=np.random.default_rng(11); pk=r2.integers(0,len(pool),(1000,N))
            cm=pool[pk].mean(1); cg=poolg[pk].mean(1)
            # spec control: same hour-of-day(UTC)+side, random among all bars of those UTC hours
            um=uh[ix]; acc=np.zeros(1000)
            for u in np.unique(um):
                pl=net[(uh==u)&~np.isnan(net)]; k=(um==u).sum(); acc+=pl[r2.integers(0,len(pl),(1000,k))].sum(1)
            acc/=N
            # rank among 24 local start hours
            hm=np.array([np.nanmean(net[hh==q]) for q in range(24)])
            key=f"{name}|{'mirror' if mirror else 'base'}|{'exS' if exS else 'all'}"
            OUT[key]=dict(n=int(N),pm=N/span,win=W/N,wl=list(wilson(W,N)),be=al/(al+aw),gross=g.mean(),cost=cst[ix].mean(),pips=p.mean(),ci=list(ci(p)),R=R.mean(),Rci=list(ci(R)),gci=list(ci(g)),
              pf=p[p>0].sum()/-p[p<0].sum(),streak=st,worst=R.min(),dd=(np.maximum.accumulate(eq)-eq).max(),n12=int((R<-1.2).sum()),bestshare=sR.max()/R.sum(),
              sub=subs,subg=subg,ctl_any=float((cm<p.mean()).mean()*100),ctl_any_mean=cm.mean(),ctl_any_g=float((cg<g.mean()).mean()*100),ctl_spec=float((acc<p.mean()).mean()*100),
              rank=int((hm>hm[h0]).sum()+1),nstop=int(stops[ix].sum()))
            TR[key]=[(str(d.t[i]),round(float(net[i]),6),int(xi[i])) for i in ix]
            v=OUT[key]
            print(f"{key:18s} n={N} win={W/N:.3f} be={v['be']:.3f} gross={g.mean():+.2f} cost={v['cost']:.2f} net={p.mean():+.2f} [{v['ci'][0]:+.2f},{v['ci'][1]:+.2f}] pf={v['pf']:.2f} sub={[round(x,2) for x in subs]} subg={[round(x,2) for x in subg]} ctlAny={v['ctl_any']:.0f}/{v['ctl_any_g']:.0f} (m{cm.mean():+.2f}) ctlSpec={v['ctl_spec']:.0f} rank={v['rank']} stop={v['nstop']} worst={R.min():.2f} dd={v['dd']:.1f} n12={v['n12']} streak={st}")
tag=sys.argv[2] if len(sys.argv)>2 else "full"
json.dump(dict(out=OUT,tr=TR),open(f"v_{tag}.json","w"),default=float)
if tag=="full":
    # Part 1
    r=np.full(n,np.nan); r[1:]=np.where(np.diff(ep)==3600,np.log(c[1:]/c[:-1])*c[:-1]/P,np.nan)
    def bh(ps,q=0.1):
        ps=np.array(ps); m=len(ps); od=np.argsort(ps); ok=ps[od]<=q*np.arange(1,m+1)/m
        return sorted(od[:np.max(np.where(ok)[0])+1].tolist()) if ok.any() else []
    allp=[]
    for nm,hh,dts in (("UTC",uh,d.t),("NY",nyh,ny)):
        mm=dts.dt.strftime("%Y-%m").to_numpy(); ms=sorted(set(mm)); mx=np.array([ms.index(x) for x in mm]); K=len(ms)
        B=np.random.default_rng(3).integers(0,K,(2000,K)); ps=[]
        s3=np.array([subof(x) for x in mm])
        for q in range(24):
            s=(hh==q)&~np.isnan(r); v=r[s]; cnt=np.bincount(mx[s],minlength=K); sm=np.bincount(mx[s],v,K)
            bm=sm[B].sum(1)/cnt[B].sum(1); pv=min(1,2*min((bm<=0).sum()+1,(bm>=0).sum()+1)/2001); ps.append(pv)
            print(nm,q,len(v),f"mean={v.mean():+.2f} med={np.median(v):+.2f} [{np.percentile(bm,2.5):+.2f},{np.percentile(bm,97.5):+.2f}] p={pv:.4f}",[round(v[s3[s]==k].mean(),2) for k in range(3)])
        print(nm,"BH",bh(ps)); allp+=ps
    print("BH48",bh(allp))
