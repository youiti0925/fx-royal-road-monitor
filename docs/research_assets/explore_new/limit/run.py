import csv, json, time, datetime as dt, sys
sys.dont_write_bytecode = True
sys.path.insert(0, "/home/user/fx-royal-road-monitor/src")
from zoneinfo import ZoneInfo
import numpy as np
from fx_monitor.market import bars as B, clock
from fx_monitor.structure import waves as W
from fx_monitor.structure.indicators_series import sma

T0=time.time()
CSV="/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv"
OUT="/tmp/claude-0/s/297670254253/scratchpad/explore_new/limit/"
UTC=dt.timezone.utc
CUT=int(dt.datetime(2025,7,1,tzinfo=UTC).timestamp())
PIP=1e-4; EPS=1e-9
rows=[]
with open(CSV,newline="") as f:
    for r in csv.DictReader(f):
        if int(dt.datetime.fromisoformat(r["t_utc"]).timestamp())>=CUT: break
        rows.append((r["t_utc"],r["open"],r["high"],r["low"],r["close"]))
b=B._from_rows("H1",rows); n=len(b); assert b.t.max()<CUT
o,h,l,c=b.o,b.h,b.l,b.c; tc=b.t_close
a=W.wilder_atr14(b,W.gap_flags(b)); sma20=sma(c,20)
d1=B.resample(b,"D1")
i1=[B.completed_upto(d1,int(x))-1 for x in tc]
pdh=np.array([d1.h[i] if i>=0 else np.nan for i in i1]); pdl=np.array([d1.l[i] if i>=0 else np.nan for i in i1])
week=np.array([clock.trading_week_start(int(x)) for x in b.t])
fri=np.array([clock.friday_cutoff(int(x)) for x in b.t])
NY=ZoneInfo("America/New_York")
def spread_of(t):
    if dt.datetime.fromtimestamp(t,NY).hour==17: return 2.5
    return 0.6 if 7<=(t//3600)%24<20 else 1.0
sp=np.array([spread_of(int(x)) for x in b.t])*PIP
SE=0.2*PIP; SS=0.5*PIP
# entry-bar eligibility (index = entry bar e; decision bar e-1)
elig=np.zeros(n,bool)
for e in range(1,n):
    t=int(b.t[e])
    elig[e]=(t-week[e]>=7200) and (t<fri[e]+300-7200) and b.t[e]-tc[e-1]<=300 and not np.isnan(a[e-1])
hour=(b.t//3600)%24
month=[dt.datetime.fromtimestamp(int(x),UTC).strftime("%Y-%m") for x in b.t]
MONTHS=sorted(set(month)); mi=np.array([MONTHS.index(m) for m in month])
span=(tc[-1]-b.t[0])/86400/30.4375
SUBS=[("P1","2024-03","2024-08"),("P2","2024-09","2025-01"),("P3","2025-02","2025-06")]
BOOT=np.random.default_rng(20261223).integers(0,len(MONTHS),(2000,len(MONTHS)))
EXITS=[("T10S10",10,10),("T15S15",15,15),("T10S20",10,20)]
LEVELS=["PDH","PDL","SMA20","RN50"]; FILLS=["OPT","STRICT","MARKET"]
TIMEOUT=12

def orders(level,k):
    """resting orders decided at close of bar k: list of (side, price). side +1 buy, -1 sell"""
    if level=="RN50":
        g=0.005
        up=(np.floor(c[k]/g+1e-6)+1)*g; dn=(np.ceil(c[k]/g-1e-6)-1)*g
        cand=[up,dn]
    else:
        cand=[{"PDH":pdh,"PDL":pdl,"SMA20":sma20}[level][k]]
    out=[]
    for L in cand:
        if np.isnan(L): continue
        d=L-c[k]
        if EPS<d<=a[k]+EPS: out.append((-1,float(L)))
        elif EPS<-d<=a[k]+EPS: out.append((1,float(L)))
    return out

def fill(e,s,L,through):
    """returns (entry price, gap_fill) or None"""
    if s==1:
        if l[e]+sp[e] > L-through+EPS: return None
        oa=o[e]+sp[e]
        return (oa,True) if oa<=L+EPS else (L,False)
    if h[e] < L+through-EPS: return None
    return (o[e],True) if o[e]>=L-EPS else (L,False)

UPPER=False
def sim(e,s,entry,T,S,intrabar):
    """intrabar=True: limit filled inside bar e (not at its open). returns (pips, exit_bar, why)"""
    stop=entry-s*S*PIP; tgt=entry+s*T*PIP
    for i in range(e,n):
        ask=0.0 if s==1 else sp[i]
        oo,hh,ll,cc=o[i]+ask,h[i]+ask,l[i]+ask,c[i]+ask
        if i>e and b.t[i]>=fri[e]: px,why=oo,"FRI"; break
        if i>e and s*(oo-stop)<=EPS: px,why=oo-s*SS,"STOP_GAP"; break
        hs = ll<=stop+EPS if s==1 else hh>=stop-EPS
        if i==e and intrabar and not UPPER: ht = s*(cc-tgt)>=-EPS      # only the close is surely after the fill
        else: ht = hh>=tgt-EPS if s==1 else ll<=tgt+EPS
        if hs: px,why=stop-s*SS,"STOP"; break
        if ht: px,why=tgt,"TARGET"; break
        if tc[i]>=fri[e]: px,why=cc,"FRI"; break
        if i-e+1>=TIMEOUT: px,why=cc,"TIME"; break
        if i+1<n and week[i+1]!=week[e]: px,why=cc,"FRI"; break
    else: return None
    return (s*(px-entry)/PIP, i, why)

def market_price(e,s): return o[e]+sp[e]+SE if s==1 else o[e]-SE

def run(level,fv,T,S):
    """one position at a time per cell"""
    trades=[]; busy=-1; nord=0; dropped=0
    for k in range(n-1):
        e=k+1
        if not elig[e] or k<busy: continue      # position still open at close of k
        od=orders(level,k)
        if not od: continue
        nord+=1
        got=[]
        for s,L in od:
            f=fill(e,s,L,1.2*PIP if fv=="STRICT" else 0.0)
            if f: got.append((abs(L-o[e]),s,L,f))
        if not got: continue
        _,s,L,(px,gap)=min(got)
        if fv=="MARKET":
            en=e+1
            if en>=n or not elig[en]: continue
            r=sim(en,s,market_price(en,s),T,S,False)
        else:
            en=e; r=sim(e,s,px,T,S,not gap)
        if r is None: dropped+=1; continue
        pips,x,why=r
        d=dict(e=en,s=s,L=L,pips=pips,x=x,why=why,gap=gap,thru=bool(fill(e,s,L,1.2*PIP)),
               entry_bar_exit=(x==en),
               mark=float(s*(c[e]+(sp[e] if s==-1 else 0)-px)/PIP),
               tgt_skipped=bool(fv!="MARKET" and not gap and why!="TARGET" and x>=e and
                                ((h[e]>=px+T*PIP-EPS) if s==1 else (l[e]+sp[e]<=px-T*PIP+EPS))))
        trades.append(d); busy=x
    return trades,nord,dropped

# control pools: every eligible bar, both sides, market at open
POOL={}
for name,T,S in EXITS:
    for slip in (0,1):
        for s in (1,-1):
            for e in np.flatnonzero(elig):
                px=o[e]+sp[e]+slip*SE if s==1 else o[e]-slip*SE
                r=sim(int(e),s,px,T,S,False)
                if r: POOL.setdefault((name,slip,s,int(hour[e])),[]).append((r[0],r[0]>0))
POOL={k:np.array(v,float) for k,v in POOL.items()}

def wilson(w,nn,z=1.959964):
    p=w/nn; d=1+z*z/nn; ctr=(p+z*z/(2*nn))/d; hw=z*np.sqrt(p*(1-p)/nn+z*z/(4*nn*nn))/d
    return [ctr-hw,ctr+hw]

def stats(tr,S):
    nn=len(tr)
    if nn==0: return dict(n=0)
    tr=sorted(tr,key=lambda t:(t["x"],t["e"]))
    P=np.array([t["pips"] for t in tr]); R=P/S
    em=np.array([mi[t["e"]] for t in tr])
    cnt=np.bincount(em,minlength=len(MONTHS)); sR=np.bincount(em,R,len(MONTHS))
    den=cnt[BOOT].sum(1); ok=den>0
    rm=sR[BOOT].sum(1)[ok]/den[ok]
    ciR=[float(x) for x in np.percentile(rm,[2.5,97.5])]
    w=int((P>0).sum()); streak=cur=0
    for p in P:
        cur=cur+1 if p<=0 else 0; streak=max(streak,cur)
    eq=np.r_[0,np.cumsum(R)]; dd=float((np.maximum.accumulate(eq)-eq).max())
    neg=-P[P<=0].sum(); tot=float(R.sum())
    aw=P[P>0].mean() if w else np.nan; al=-P[P<=0].mean() if w<nn else np.nan
    sub={}
    for nm,lo,hi in SUBS:
        x=np.array([t["pips"] for t in tr if lo<=month[t["e"]]<=hi])
        sub[nm]=dict(n=len(x),pips=float(x.mean()) if len(x) else None,R=float(x.mean()/S) if len(x) else None,
                     win=float((x>0).mean()) if len(x) else None)
    return dict(n=nn,permonth=nn/span,win=w/nn,wilson=wilson(w,nn),be_real=float(al/(aw+al)), pips=float(P.mean()), pips_ci=[x*S for x in ciR], R=float(R.mean()), R_ci=ciR,
        pf=float(P[P>0].sum()/neg) if neg>0 else None, streak=streak, worst=float(R.min()), dd=dd,
        ntail=int((R<-1.2).sum()), totR=tot, best=float(sR.max()), bestm=MONTHS[int(sR.argmax())],
        conc=float(sR.max()/tot) if tot>0 else None, sub=sub,
        why={k:sum(t["why"]==k for t in tr) for k in ("TARGET","STOP","STOP_GAP","TIME","FRI")},
        nL=sum(t["s"]==1 for t in tr), gapfill=sum(t["gap"] for t in tr), entrybar=sum(t["entry_bar_exit"] for t in tr),
        tgt_skipped=sum(t["tgt_skipped"] for t in tr))

res={}; diag={}
for level in LEVELS:
    for name,T,S in EXITS:
        for fv in FILLS:
            tr,nord,dropped=run(level,fv,T,S)
            st=stats(tr,S); st["orders"]=nord; st["dropped"]=dropped
            st["be"]=(S+0.5)/(T+S+0.5)
            slip=1 if fv=="MARKET" else 0
            rng=np.random.default_rng(20261223)
            groups={}
            for t in tr: groups[(t["s"],int(hour[t["e"]]))]=groups.get((t["s"],int(hour[t["e"]])),0)+1
            sP=np.zeros(1000); sW=np.zeros(1000)
            for (s,hr),cnt in sorted(groups.items()):
                pool=POOL[(name,slip,s,hr)]
                pick=pool[rng.integers(0,len(pool),(1000,cnt))]
                sP+=pick[:,:,0].sum(1); sW+=pick[:,:,1].sum(1)
            sP/=len(tr); sW/=len(tr)
            st["ctl"]=dict(pips=float(sP.mean()),lo=float(np.percentile(sP,2.5)),hi=float(np.percentile(sP,97.5)),
                           win=float(sW.mean()),pct=float((sP<st["pips"]).mean()*100))
            res[f"{level}|{name}|{fv}"]=st
            def m(x,key="pips"): return [len(x), float(np.mean([t[key] for t in x])) if x else None]
            diag[f"{level}|{name}|{fv}"]=dict(thru=m([t for t in tr if t["thru"]]),touch_only=m([t for t in tr if not t["thru"]]),
                mark=m(tr,"mark"))
# diagnostic bound (not a variant): count an entry-bar target whenever that bar's extreme reaches it and the stop is not hit
UPPER=True
for level in LEVELS:
    for name,T,S in EXITS:
        for fv in ("OPT","STRICT"):
            tr,_,_=run(level,fv,T,S); st=stats(tr,S)
            res[f"{level}|{name}|{fv}"]["upper"]=dict(n=st["n"],pips=st["pips"],ci=st["pips_ci"],win=st["win"],sub=[x["pips"] for x in st["sub"].values()])
UPPER=False
# baseline: all eligible bars, both sides
base={name:{f"slip{sl}":float(np.concatenate([v[:,0] for k,v in POOL.items() if k[0]==name and k[1]==sl]).mean()) for sl in (0,1)} for name,_,_ in EXITS}
json.dump(dict(res=res,diag=diag,base=base,n=n,span=span,months=MONTHS,n_elig=int(elig.sum()),
    first=rows[0][0],last=rows[-1][0],secs=time.time()-T0),open(OUT+"res.json","w"),indent=1)
for k,v in res.items():
    print(f"{k:22s} n={v['n']:5d} ord={v['orders']:5d} win={v['win']:.3f} be={v['be']:.3f}/{v['be_real']:.3f} pips={v['pips']:+.2f} [{v['pips_ci'][0]:+.2f},{v['pips_ci'][1]:+.2f}] ctl={v['ctl']['pips']:+.2f} pct={v['ctl']['pct']:.0f} sub="+" ".join(f"{s['pips']:+.2f}" for s in v['sub'].values())+f" gapf={v['gapfill']} eb={v['entrybar']} skip={v['tgt_skipped']} tail={v['ntail']}")
for k,v in diag.items(): print(k,v)
for k,v in res.items():
    if 'upper' in v: print(k,v['upper'])
print(base, time.time()-T0, n, span)
