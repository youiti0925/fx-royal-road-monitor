import json, time, datetime as dt
import numpy as np
from common import *

T0=time.time()
b=load(); n=len(b); o,h,l,c=b.o,b.h,b.l,b.c
a=atr14(b)
sma20,sma75,ema21=sma(c,20),sma(c,75),ema(c,21)
MAS={"SMA20":sma20,"EMA21":ema21,"SMA75":sma75}
h4=B.resample(b,"H4"); d1=B.resample(b,"D1")
h4m=sma(h4.c,20); d1m=sma(d1.c,20)
tc=b.t_close
# higher timeframes: only bars completed as of bar k close
i4=np.array([B.completed_upto(h4,int(x))-1 for x in tc]); i1=np.array([B.completed_upto(d1,int(x))-1 for x in tc])
h4s=np.full(n,np.nan); d1s=np.full(n,np.nan)
for k in range(n):
    if i4[k]>=5: h4s[k]=h4m[i4[k]]-h4m[i4[k]-5]
    if i1[k]>=0: d1s[k]=d1.c[i1[k]]-d1m[i1[k]]
slope=np.r_[np.full(10,np.nan), sma75[10:]-sma75[:-10]]
FILT={}
with np.errstate(invalid="ignore"):
    for s in (1,-1):
        f1=(s*(c-sma75)>0)&(s*(sma20-sma75)>0)&(s*slope>0)
        FILT[("F0",s)]=np.ones(n,bool); FILT[("F1",s)]=f1; FILT[("F2",s)]=f1&(s*h4s>0)&(s*d1s>0)

def trig(kind,maname,s):
    m=MAS[maname]; near=l if s==1 else h
    with np.errstate(invalid="ignore"):
        sep=s*(near-m)>0.1*a
        touch=s*(near-m)<=0.1*a
        rej=(s*(c-m)>0)&(s*(c-o)>0)
    out=np.zeros(n,bool)
    for k in range(5,n): out[k]=touch[k] and sep[k-5:k].all()
    return out&rej if kind=="P_REJECT" else out

# eligibility of entry bar k+1
week=np.array([clock.trading_week_start(int(x)) for x in b.t])
fri=np.array([clock.friday_cutoff(int(x)) for x in b.t])
elig=np.zeros(n,bool)
for k in range(n-1):
    e=k+1; t=int(b.t[e])
    elig[k] = (t-week[e]>=2*3600) and (t < fri[e]+300-2*3600) and b.t[e]-tc[k]<=300 and not np.isnan(a[k])
spread=np.array([spread_pips(int(x),COST_AUTO) for x in b.t])*PIP
SE=COST_AUTO.slip_entry_pips*PIP; SS=COST_AUTO.slip_stop_pips*PIP
EXITS=["X20","X30","XS1","XS2"]; EXITS=["X20","X30","XS1","XS2"]
TIMEOUT=48

def sim(k,s,ex):
    """signal bar k, side s; returns (R, pips, exit_bar, risk_pips, breakeven, reason) or None"""
    e=k+1
    entry=o[e]+spread[e]+SE if s==1 else o[e]-SE
    if ex[1]!="S":
        d=(20 if ex=="X20" else 30)*PIP
        stop=entry-s*d; tgt=entry+s*d; rr=1.0; risk=d
    else:
        stop=(min(l[k],l[k-1])-0.5*a[k]) if s==1 else (max(h[k],h[k-1])+0.5*a[k])
        if s*(o[e]-stop)<=0: return None
        risk=s*(entry-stop); rr=1.0 if ex=="XS1" else 2.0; tgt=entry+s*rr*risk
    px=None
    for i in range(e,n):
        ask=0.0 if s==1 else spread[i]      # longs close on bid, shorts on ask
        oo,hh,ll,cc=o[i]+ask,h[i]+ask,l[i]+ask,c[i]+ask
        if i>e and b.t[i]>=fri[e]:          # data gap past the Friday cutoff
            px,why=oo,"FRI"; break
        if i>e and s*(oo-stop)<=0: px,why=oo-s*SS,"STOP_GAP"; break
        hs = ll<=stop if s==1 else hh>=stop
        ht = hh>=tgt if s==1 else ll<=tgt
        if hs: px,why=stop-s*SS,"STOP"; break
        if ht: px,why=tgt,"TARGET"; break
        if tc[i]>=fri[e]: px,why=cc,"FRI"; break
        if i-e+1>=TIMEOUT: px,why=cc,"TIME"; break
        if i+1<n and week[i+1]!=week[e]: px,why=cc,"FRI"; break
    if px is None: return None            # still open at the data cut: dropped
    pips=s*(px-entry)/PIP; rp=risk/PIP; ss=SS/PIP
    be=(rp+ss)/(rr*rp+rp+ss)
    return (pips/rp, pips, i, rp, be, why)

CACHE={(k,s,ex):sim(k,s,ex) for ex in EXITS for s in (1,-1) for k in np.flatnonzero(elig)}
month=[dt.datetime.fromtimestamp(int(x),dt.timezone.utc).strftime("%Y-%m") for x in b.t]
hour=(b.t//3600)%24
MONTHS=sorted(set(month)); mi=np.array([MONTHS.index(m) for m in month])
span_months=(b.t_close[-1]-b.t[0])/86400/30.4375
SUBS=[("P1","2024-03","2024-08"),("P2","2024-09","2025-01"),("P3","2025-02","2025-06")]
rng0=np.random.default_rng(20261223)
BOOT=rng0.integers(0,len(MONTHS),(10000,len(MONTHS)))

def wilson(w,nn,z=1.959964):
    if nn==0: return (np.nan,np.nan)
    p=w/nn; d=1+z*z/nn; ctr=(p+z*z/(2*nn))/d; hw=z*np.sqrt(p*(1-p)/nn+z*z/(4*nn*nn))/d
    return (ctr-hw,ctr+hw)

def stats(trades):
    """trades: list of (k,s,result)"""
    nn=len(trades)
    if nn==0: return dict(n=0)
    trades=sorted(trades,key=lambda t:(t[2][2],t[0]))      # by exit bar
    R=np.array([t[2][0] for t in trades]); P=np.array([t[2][1] for t in trades])
    em=np.array([mi[t[0]+1] for t in trades])
    cnt=np.bincount(em,minlength=len(MONTHS)); sR=np.bincount(em,R,len(MONTHS)); sP=np.bincount(em,P,len(MONTHS))
    den=cnt[BOOT].sum(1); ok=den>0
    ci=lambda s: [float(x) for x in np.percentile(s[BOOT].sum(1)[ok]/den[ok],[2.5,97.5])]
    wins=int((P>0).sum())
    streak=cur=0
    for p in P:
        cur=cur+1 if p<=0 else 0; streak=max(streak,cur)
    eq=np.r_[0,np.cumsum(R)]; dd=float((np.maximum.accumulate(eq)-eq).max())
    neg=-P[P<0].sum(); tot=float(R.sum())
    subs={}
    for name,lo,hi in SUBS:
        x=np.array([t[2][0] for t in trades if lo<=month[t[0]+1]<=hi]); y=np.array([t[2][1] for t in trades if lo<=month[t[0]+1]<=hi])
        subs[name]=dict(n=len(x), win=float((y>0).mean()) if len(x) else None, R=float(x.mean()) if len(x) else None,
                        pips=float(y.mean()) if len(x) else None, sumR=float(x.sum()))
    tail=[(dt.datetime.fromtimestamp(int(b.t[t[0]+1]),dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
           dt.datetime.fromtimestamp(int(b.t[t[2][2]]),dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
           "L" if t[1]==1 else "S", round(float(t[2][0]),2), t[2][5]) for t in trades if t[2][0]<-1.2]
    return dict(n=nn, win=wins/nn, wilson=wilson(wins,nn), be=float(np.mean([t[2][4] for t in trades])),
        R=float(R.mean()), R_ci=ci(sR), pips=float(P.mean()), pips_ci=ci(sP),
        pf=float(P[P>0].sum()/neg) if neg>0 else None, permonth=nn/span_months, streak=streak,
        worst=float(R.min()), dd=dd, totR=tot, best_month=float(sR.max()), best_name=MONTHS[int(sR.argmax())],
        conc=float(sR.max()/tot) if tot>0 else None, sub=subs, ntail=len(tail), tail=tail,
        why={w:sum(t[2][5]==w for t in trades) for w in ("TARGET","STOP","STOP_GAP","TIME","FRI")})

def collect(mask,s,ex):
    return [(int(k),s,CACHE[(k,s,ex)]) for k in np.flatnonzero(mask&elig) if CACHE[(k,s,ex)] is not None]

TR={(kd,m,s):trig(kd,m,s) for kd in ("P_TOUCH","P_REJECT") for m in MAS for s in (1,-1)}
main={}; counter={}; rand={}; every={}
POOL={}
for f in ("F0","F1","F2"):
    for ex in EXITS:
        for s in (1,-1):
            for k,_,r in collect(FILT[(f,s)],s,ex):
                POOL.setdefault((f,ex,s,int(hour[k+1])),[]).append((r[0],r[1]>0,r[1]))
        every[f"{f}|{ex}"]=stats(collect(FILT[(f,1)],1,ex)+collect(FILT[(f,-1)],-1,ex))
POOL={k:np.array(v,float) for k,v in POOL.items()}
NSEED=2000
for kd in ("P_TOUCH","P_REJECT"):
  for m in MAS:
    for f in ("F0","F1","F2"):
      for ex in EXITS:
        key=f"{kd}|{m}|{f}|{ex}"
        tr=sum((collect(TR[(kd,m,s)]&FILT[(f,s)],s,ex) for s in (1,-1)),[])
        main[key]=stats(tr)
        if f!="F0":
            counter[key]=stats(sum((collect(TR[(kd,m,s)]&FILT[(f,-s)],s,ex) for s in (1,-1)),[]))
        if tr:
            rng=np.random.default_rng(20261223)
            groups={}
            for k,s,_ in tr: groups[(s,int(hour[k+1]))]=groups.get((s,int(hour[k+1])),0)+1
            sR=np.zeros(NSEED); sW=np.zeros(NSEED); sP=np.zeros(NSEED)
            for (s,hr),cnt in sorted(groups.items()):
                pool=POOL[(f,ex,s,hr)]
                pick=pool[rng.integers(0,len(pool),(NSEED,cnt))]
                sR+=pick[:,:,0].sum(1); sW+=pick[:,:,1].sum(1); sP+=pick[:,:,2].sum(1)
            sR/=len(tr); sW/=len(tr); sP/=len(tr)
            rand[key]=dict(R=float(sR.mean()), lo=float(np.percentile(sR,2.5)), hi=float(np.percentile(sR,97.5)),
                           win=float(sW.mean()), pips=float(sP.mean()), pct=float((sR<main[key]["R"]).mean()))
json.dump(dict(main=main,counter=counter,rand=rand,every=every,span_months=span_months,
               months=MONTHS,n=n,n_elig=int(elig.sum())), open(OUT/"part_b.json","w"))
print("done",time.time()-T0, span_months, int(elig.sum()), len(main), len(counter), len(rand), len(every))
