import csv, json, time, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd

T0=time.time()
ROOT="/tmp/claude-0/s/297670254253/scratchpad/explore_new/regime/verify/op_"
CSV="/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv"
CUT=dt.datetime(2025,3,20,15,tzinfo=dt.timezone.utc)
NY=ZoneInfo("America/New_York"); PIP=1e-4; SE=0.2*PIP; SS=0.5*PIP; TO=24

# ---- load, truncated at the cut: later rows are never parsed
rows=[]
with open(CSV,newline="") as f:
    for r in csv.DictReader(f):
        ts=dt.datetime.fromisoformat(r["t_utc"])
        if ts>=CUT: break
        rows.append((int(ts.timestamp()),float(r["open"]),float(r["high"]),float(r["low"]),float(r["close"])))
d=pd.DataFrame(rows,columns=["t","o","h","l","c"])
assert d.t.max()<CUT.timestamp() and d.t.is_monotonic_increasing
t,o,h,l,c=(d[x].to_numpy() for x in "tohlc"); n=len(d); tc=t+3600

# ---- indicators
gap=np.r_[True,(t[1:]-tc[:-1])>1800]
pc=np.r_[c[0],c[:-1]]
tr=np.where(gap,h-l,np.maximum.reduce([h-l,abs(h-pc),abs(l-pc)]))
atr=np.full(n,np.nan); a=tr[:14].mean()
for i in range(13,n):
    if i>13: a=(a*13+tr[i])/14
    if i>=69: atr[i]=a
sma20=d.c.rolling(20).mean().to_numpy()
prev_max=d.c.shift(1).rolling(24).max().to_numpy(); prev_min=d.c.shift(1).rolling(24).min().to_numpy()
ad=d.c.diff().abs()
ER={N:((d.c-d.c.shift(N)).abs()/ad.rolling(N).sum()).to_numpy() for N in (24,48)}

# ---- calendar, costs
def wk(x):
    u=dt.datetime.fromtimestamp(int(x),NY)
    day=u.date()-dt.timedelta(days=(u.weekday()+1)%7)
    if u.weekday()==6 and u.hour<17: day-=dt.timedelta(days=7)
    start=dt.datetime.combine(day,dt.time(17),tzinfo=NY)
    end=dt.datetime.combine(day+dt.timedelta(days=5),dt.time(17),tzinfo=NY)
    return int(start.timestamp()),int(end.timestamp())
W=np.array([wk(x) for x in t]); week,wend=W[:,0],W[:,1]
hour=(t//3600)%24
nyh=np.array([dt.datetime.fromtimestamp(int(x),NY).hour for x in t])
spread=np.where(nyh==17,2.5,np.where((hour>=7)&(hour<20),0.6,1.0))*PIP
ym=np.array([dt.datetime.fromtimestamp(int(x),dt.timezone.utc).strftime("%Y-%m") for x in t])
MONTHS=sorted(set(ym)); mi=np.searchsorted(MONTHS,ym); NM=len(MONTHS)
SUBS=[("P1","2024-03","2024-08"),("P2","2024-09","2025-01"),("P3","2025-02","2025-06")]
subm=np.array([[lo<=m<=hi for m in MONTHS] for _,lo,hi in SUBS])
span=(tc[-1]-t[0])/86400/30.4375

# elig[k]: a signal at the close of bar k may be entered at the open of k+1
elig=np.zeros(n,bool)
e=np.arange(1,n)
elig[:-1]=(t[e]-week[e]>=7200)&(t[e]<wend[e]-7200)&(t[e]-tc[e-1]<=300)&~np.isnan(atr[:-1])

# ---- forward windows per entry bar (TO bars)
IDX=np.minimum(np.arange(n)[:,None]+np.arange(TO)[None,:],n-1)
EXISTS=(np.arange(n)[:,None]+np.arange(TO)[None,:])<n

def sim(k,s,dist):
    """vectorised. k signal bars, s sides, dist = target distance = stop distance from the fill (price).
    returns R, pips, exit bar, reason(0 target,1 stop,2 gap stop,3 time,4 week end,-1 unresolved)"""
    e=k+1; M=len(k)
    entry=np.where(s==1,o[e]+spread[e]+SE,o[e]-SE)
    stop=entry-s*dist; tgt=entry+s*dist
    I=IDX[e]; J=np.arange(TO)
    ask=np.where(s[:,None]==1,0.0,spread[I])
    oo,hh,ll,cc=o[I]+ask,h[I]+ask,l[I]+ask,c[I]+ask
    sx=s[:,None]; st=stop[:,None]; tg=tgt[:,None]; we=wend[e][:,None]
    late=(J>0)&(t[I]>=we)
    gs=(J>0)&(sx*(oo-st)<=0)
    hs=np.where(sx==1,ll<=st,hh>=st)
    ht=np.where(sx==1,hh>=tg,ll<=tg)
    nxt=np.minimum(I+1,n-1)
    wkend=(tc[I]>=we)
    tout=np.broadcast_to(J==TO-1,I.shape)
    lastw=((I+1)<n)&(week[nxt]!=week[e][:,None])
    ev=(late|gs|hs|ht|wkend|tout|lastw)&EXISTS[e]
    has=ev.any(1); j=ev.argmax(1); r=np.arange(M)
    g=lambda A:A[r,j]
    conds=[g(late),g(gs),g(hs),g(ht),g(wkend),g(tout),g(lastw)]
    px=np.select(conds,[g(oo),g(oo)-s*SS,stop-s*SS,tgt,g(cc),g(cc),g(cc)])
    why=np.select(conds,[4,2,1,0,4,3,4])
    why=np.where(has,why,-1)
    pips=np.where(has,s*(px-entry)/PIP,np.nan)
    return pips/(dist/PIP),pips,np.where(has,I[r,j],n),why

# ---- terciles from P1 only
p1=(ym>="2024-03")&(ym<="2024-08")
TER={}; THR={}; TSHARE={}
for N in (24,48):
    x=ER[N][p1]; x=x[~np.isnan(x)]
    q1,q2=np.quantile(x,[1/3,2/3]); THR[N]=(float(q1),float(q2))
    ter=np.where(np.isnan(ER[N]),-1,np.where(ER[N]<=q1,0,np.where(ER[N]<=q2,1,2)))
    TER[N]=ter
    TSHARE[N]={nm:[float((ter[(ym>=lo)&(ym<=hi)&(ter>=0)]==i).mean()) for i in range(3)] for nm,lo,hi in SUBS}

# ---- signals: side per bar and target distance (at the bar, before fill)
with np.errstate(invalid="ignore"):
    SIG={}
    for Z in (1.5,2.0,2.5):
        SIG[f"FADE{Z}"]=np.where(c-sma20>Z*atr,-1,np.where(sma20-c>Z*atr,1,0))
    SIG["FOLLOW"]=np.where(c>prev_max,1,np.where(c<prev_min,-1,0))

skipped={}
def run_cell(sig,N,ter):
    side=SIG[sig]
    ks=np.flatnonzero((side!=0)&elig&(TER[N]==ter))
    s=side[ks]
    if sig.startswith("FADE"):
        e=ks+1; entry=np.where(s==1,o[e]+spread[e]+SE,o[e]-SE)
        dist=s*(sma20[ks]-entry)
        ok=dist>0; skipped[f"{sig}|{N}|{ter}"]=int((~ok).sum()); ks,s,dist=ks[ok],s[ok],dist[ok]
    else:
        dist=1.5*atr[ks]
    R,P,x,why=sim(ks,s,dist)
    keep=[]; busy=-1
    for i in range(len(ks)):
        if ks[i]<busy: continue
        busy=x[i]
        if why[i]>=0: keep.append(i)
    keep=np.array(keep,int)
    return dict(k=ks[keep],s=s[keep],dist=dist[keep],R=R[keep],P=P[keep],x=x[keep],why=why[keep])

rng=np.random.default_rng(20261223)
BOOT=rng.integers(0,NM,(2000,NM))
BW=np.array([np.bincount(b,minlength=NM) for b in BOOT],float)

def wilson(w,nn,z=1.959964):
    p=w/nn; q=1+z*z/nn; m=(p+z*z/(2*nn))/q; hw=z*np.sqrt(p*(1-p)/nn+z*z/(4*nn*nn))/q
    return [float(m-hw),float(m+hw)]

POOL={hr:np.flatnonzero(elig[:-1]&(hour[1:]==hr)) for hr in range(24)}

def stats(tr):
    o_=np.lexsort((tr["k"],tr["x"]))
    tr={k:v[o_] for k,v in tr.items()}
    R,P,k=tr["R"],tr["P"],tr["k"]; nn=len(k)
    if nn==0: return dict(n=0)
    em=mi[k+1]
    cnt=np.bincount(em,minlength=NM).astype(float); sR=np.bincount(em,R,NM); sP=np.bincount(em,P,NM)
    den=BW@cnt; ok=den>0
    ci=lambda v:[float(z) for z in np.percentile((BW@v)[ok]/den[ok],[2.5,97.5])]
    wins=int((P>0).sum())
    streak=cur=0
    for p in P:
        cur=cur+1 if p<=0 else 0; streak=max(streak,cur)
    eq=np.r_[0,np.cumsum(R)]
    D=tr["dist"]/PIP
    be=float(np.mean((D+0.5)/(2*D+0.5)))
    gw=P[P>0].mean() if wins else np.nan; gl=-P[P<=0].mean() if nn-wins else np.nan
    subs={}
    for j,(nm,lo,hi) in enumerate(SUBS):
        m=subm[j][em]
        subs[nm]=dict(n=int(m.sum()),R=float(R[m].mean()) if m.any() else None,pips=float(P[m].mean()) if m.any() else None,
                      win=float((P[m]>0).mean()) if m.any() else None)
    tot=float(R.sum())
    return dict(n=nn,permonth=nn/span,win=wins/nn,wilson=wilson(wins,nn),be=be,be_real=float(gl/(gw+gl)),
        pips=float(P.mean()),pips_ci=ci(sP),R=float(R.mean()),R_ci=ci(sR),
        pf=float(P[P>0].sum()/-P[P<0].sum()),streak=streak,worst=float(R.min()),worst_pips=float(P.min()),
        dd=float((np.maximum.accumulate(eq)-eq).max()),ntail=int((R<-1.2).sum()),totR=tot,
        best_R=float(sR.max()),best_month=MONTHS[int(sR.argmax())],share=float(sR.max()/tot) if tot>0 else None,
        sub=subs,dist_med=float(np.median(D)),dist_min=float(D.min()),
        why={w:int((tr["why"]==i).sum()) for i,w in enumerate(["target","stop","gap","time","weekend"])},
        nlong=int((tr["s"]==1).sum()))

NSEED=2
def control(tr,real,seed):
    """random entry bars matched on entry hour and side; same exit (FOLLOW 1.5ATR; FADE each real trade's distance in ATR units)"""
    rg=np.random.default_rng(seed)
    k,s=tr["k"],tr["s"]; nn=len(k)
    mult=tr["dist"]/atr[k]
    hr=hour[k+1]
    K=np.empty((NSEED,nn),int)
    for v in np.unique(hr):
        m=hr==v; p=POOL[v]; K[:,m]=p[rg.integers(0,len(p),(NSEED,int(m.sum())))]
    R=np.empty((NSEED,nn)); P=np.empty((NSEED,nn))
    for a0 in range(0,NSEED,50):
        kk=K[a0:a0+50].ravel(); ss=np.tile(s,len(K[a0:a0+50])); dd=np.tile(mult,len(K[a0:a0+50]))*atr[kk]
        r,p,_,_=sim(kk,ss,dd)
        R[a0:a0+50]=r.reshape(-1,nn); P[a0:a0+50]=p.reshape(-1,nn)
    valid=~np.isnan(R); R0=np.nan_to_num(R); P0=np.nan_to_num(P)
    mR=R0.sum(1)/valid.sum(1); mP=P0.sum(1)/valid.sum(1)
    em=mi[K+1]; flat=(np.arange(NSEED)[:,None]*NM+em).ravel()
    cnt=np.bincount(flat,valid.ravel().astype(float),NSEED*NM).reshape(NSEED,NM).T
    sR=np.bincount(flat,R0.ravel(),NSEED*NM).reshape(NSEED,NM).T
    den=BW@cnt; boot=(BW@sR)/np.where(den>0,den,np.nan)
    lo,hi=np.nanpercentile(boot,[2.5,97.5],axis=0)
    allpos=np.ones(NSEED,bool)
    for j in range(3): allpos&=(sR[subm[j]].sum(0)>0)
    return dict(R=float(mR.mean()),pips=float(mP.mean()),lo=float(np.percentile(mR,2.5)),hi=float(np.percentile(mR,97.5)),
                pct=float((mR<real["R"]).mean()*100),pct_pips=float((mP<real["pips"]).mean()*100),
                p_above=float((lo>0).mean()),p_below=float((hi<0).mean()),p_allpos=float(allpos.mean()))

CELLS={}; TRADES={}
for N in (24,48):
    for Z in (1.5,2.0,2.5):
        for i,T in enumerate(("low","mid","high")):
            TRADES[f"FADE|{N}|{Z}|{T}"]=run_cell(f"FADE{Z}",N,i)
    for i,T in enumerate(("low","mid","high")):
        TRADES[f"FOLLOW|{N}|-|{T}"]=run_cell("FOLLOW",N,i)
    for Z in (1.5,2.0,2.5):
        A,B=TRADES[f"FADE|{N}|{Z}|low"],TRADES[f"FOLLOW|{N}|-|high"]
        TRADES[f"SWITCH|{N}|{Z}|-"]={x:np.concatenate([A[x],B[x]]) for x in A}
assert len(TRADES)==30
for j,(key,tr_) in enumerate(TRADES.items()):
    st=stats(tr_); st["ctl"]=control(tr_,st,1000+j); CELLS[key]=st

# ---- independent scalar re-check of every real trade
def scalar(k,s,dist):
    e=k+1; entry=o[e]+spread[e]+SE if s==1 else o[e]-SE; stop=entry-s*dist; tg=entry+s*dist
    for i in range(e,min(e+TO,n)):
        ask=0 if s==1 else spread[i]; oo,hh,ll,cc=o[i]+ask,h[i]+ask,l[i]+ask,c[i]+ask
        if i>e and t[i]>=wend[e]: px=oo; break
        if i>e and s*(oo-stop)<=0: px=oo-s*SS; break
        if (ll<=stop if s==1 else hh>=stop): px=stop-s*SS; break
        if (hh>=tg if s==1 else ll<=tg): px=tg; break
        if tc[i]>=wend[e] or i-e==TO-1 or (i+1<n and week[i+1]!=week[e]): px=cc; break
    return s*(px-entry)/PIP,i
chk=0
for tr_ in TRADES.values():
    for k,s,dd,p,x in zip(tr_["k"],tr_["s"],tr_["dist"],tr_["P"],tr_["x"]):
        p2,x2=scalar(k,s,dd); assert abs(p2-p)<1e-9 and x2==x; chk+=1

meta=dict(rows=n,first=str(pd.to_datetime(t[0],unit="s")),last=str(pd.to_datetime(t[-1],unit="s")),span=span,
          thr=THR,tshare=TSHARE,skipped=skipped,checked=chk,elig=int(elig.sum()),months=NM,
          step=float(np.median(np.diff(np.unique(np.round(c,6))))/PIP),runtime=time.time()-T0)
json.dump(dict(meta=meta,cells=CELLS),open(ROOT+"pre_result.json","w"),indent=1)
print(meta)
for k,v in CELLS.items():
    print(f"{k:18s} n={v['n']:4d} win={v['win']*100:4.1f} be={v['be']*100:4.1f}/{v['be_real']*100:4.1f} pips={v['pips']:+5.2f} R={v['R']:+.3f} [{v['R_ci'][0]:+.3f},{v['R_ci'][1]:+.3f}] pip_ci[{v['pips_ci'][0]:+.2f},{v['pips_ci'][1]:+.2f}] pf={v['pf']:.2f} pct={v['ctl']['pct']:.0f} ctlR={v['ctl']['R']:+.3f} sub="+" ".join(f"{s['R']:+.2f}({s['n']})" for s in v['sub'].values())+f" worst={v['worst']:.2f} tail={v['ntail']} dmin={v['dist_min']:.1f}")
import pickle
pickle.dump(dict(TRADES=TRADES,spread=spread,atr=atr,week=week,wend=wend,elig=elig,t=t),open(ROOT+"trades_pre.pkl","wb"))
