import json, datetime as dt, time
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd
T0=time.time()
ROOT="/home/user/fx-royal-road-monitor"
OUT="/tmp/claude-0/s/297670254253/scratchpad/explore_new/timeofday/verify/op_2025-01-04_"
PIP=1e-4; CUT="2025-01-04"
NY=ZoneInfo("America/New_York"); LDN=ZoneInfo("Europe/London"); UTC=dt.timezone.utc
NB=200; NS=50; SEED=20261223

# ---- load (truncate at load: ISO strings, same format) ----
import csv
rows=[]
with open(ROOT+"/data/ohlc/yf_eurusd_h1_730d_20261222.csv",newline="") as f:
    for r in csv.DictReader(f):
        if r["t_utc"][:10]>=CUT: break
        rows.append(r)
d=pd.DataFrame(rows)
for x in ["open","high","low","close"]: d[x]=d[x].astype(float)
d["t"]=pd.to_datetime(d.t_utc,utc=True)
assert d.t.max()<pd.Timestamp(CUT,tz="UTC"); n_loaded=len(d)
def week_start(t):
    x=t.astimezone(NY); td=x.date()+dt.timedelta(days=1 if x.hour>=17 else 0)
    while True:
        s=td-dt.timedelta(days=1)          # calendar day whose 17:00 opens trading day td
        if s.weekday()==6: break
        td=td-dt.timedelta(days=1)
    return dt.datetime(s.year,s.month,s.day,17,tzinfo=NY)
tt=[x.to_pydatetime() for x in d.t]
ws=[week_start(x) for x in tt]
def fri17(w):
    f=w.date()+dt.timedelta(days=5); return dt.datetime(f.year,f.month,f.day,17,tzinfo=NY)
fr=[fri17(w) for w in ws]
ep=np.array([x.timestamp() for x in tt])
wse=np.array([w.timestamp() for w in ws]); fre=np.array([w.timestamp() for w in fr])
keep=ep<fre
d=d[keep].reset_index(drop=True); ep=ep[keep]; wse=wse[keep]; fre=fre[keep]; tt=[x for x,k in zip(tt,keep) if k]
n=len(d); n_dropped=n_loaded-n
o,h,l,c=[d[x].to_numpy() for x in ["open","high","low","close"]]
uh=np.array([x.hour for x in tt]); ny=[x.astimezone(NY) for x in tt]; ldn=[x.astimezone(LDN) for x in tt]
nyh=np.array([x.hour for x in ny])
spread=np.where((uh>=7)&(uh<20),0.6,1.0); spread[nyh==17]=2.5; spread=spread*PIP
MONTHS=sorted({x.strftime("%Y-%m") for x in tt}); NM=len(MONTHS)
SUBS=[("P1","2024-03","2024-08"),("P2","2024-09","2025-01"),("P3","2025-02","2025-06")]
rng=np.random.default_rng(SEED)

# ================= Part 1 =================
r=np.full(n,np.nan); oo_=np.full(n,np.nan)
for k in range(n):
    if k>0 and ep[k]-ep[k-1]==3600: r[k]=np.log(c[k]/c[k-1])*c[k-1]/PIP
    if k+1<n and ep[k+1]-ep[k]==3600: oo_[k]=np.log(o[k+1]/o[k])*o[k]/PIP
def boot(vals, months_idx, months_list, median=False):
    """month-block bootstrap. returns mean/median, CI, p"""
    ok=~np.isnan(vals); v=vals[ok]; m=months_idx[ok]
    if len(v)==0: return None
    groups=[v[m==i] for i in months_list]
    K=len(groups); pick=rng.integers(0,K,(NB,K))
    cnt=np.array([len(g) for g in groups]); sm=np.array([g.sum() for g in groups])
    den=cnt[pick].sum(1); good=den>0
    bm=sm[pick].sum(1)[good]/den[good]
    p=min(1.0,2*min((np.sum(bm<=0)+1),(np.sum(bm>=0)+1))/(len(bm)+1))
    out=dict(n=len(v),mean=float(v.mean()),lo=float(np.percentile(bm,2.5)),hi=float(np.percentile(bm,97.5)),p=float(p),med=float(np.median(v)))
    if median:
        md=np.array([np.median(np.concatenate([groups[i] for i in row])) for row, g in zip(pick,good) if g])
        out["mlo"]=float(np.percentile(md,2.5)); out["mhi"]=float(np.percentile(md,97.5))
    # month-cluster t (supplementary)
    G=int((cnt>0).sum())
    if G>2:
        u=sm-v.mean()*cnt; se=np.sqrt(G/(G-1)*np.sum(u**2))/len(v)
        out["t"]=float(v.mean()/se) if se>0 else 0.0; out["G"]=G
    return out
import math
HAVE=True
def t2p(t,df):   # two-sided Student-t p by numerical integration (no scipy here)
    x=np.linspace(abs(t),abs(t)+200,400001)
    k=math.exp(math.lgamma((df+1)/2)-math.lgamma(df/2))/math.sqrt(df*math.pi)
    y=k*(1+x*x/df)**(-(df+1)/2)
    return float(min(1.0,2*np.sum((y[1:]+y[:-1])/2*np.diff(x))))
def bh(ps,q=0.10):
    ps=np.array(ps); m=len(ps); o_=np.argsort(ps); ok=ps[o_]<=q*np.arange(1,m+1)/m
    k=np.max(np.where(ok)[0])+1 if ok.any() else 0
    return sorted(o_[:k].tolist())
P1={}
for tz,hours,loc in (("UTC",uh,tt),("NY",nyh,ny)):
    mon=np.array([MONTHS.index(x.strftime("%Y-%m")) if x.strftime("%Y-%m") in MONTHS else -1 for x in loc])
    assert (mon>=0).all()
    dow=np.array([x.weekday() for x in loc])
    res={}
    for hh in range(24):
        sel=hours==hh
        e=dict(all=boot(r[sel],mon[sel],range(NM),median=True))
        e["oo"]=boot(oo_[sel],mon[sel],range(NM))
        for nm,lo,hi in SUBS:
            ids=[i for i,m in enumerate(MONTHS) if lo<=m<=hi]
            s2=sel&np.isin(mon,ids)
            e[nm]=boot(r[s2],mon[s2],ids,median=True)
        for w in range(7):
            s2=sel&(dow==w)
            e[f"d{w}"]=boot(r[s2],mon[s2],range(NM),median=True) if s2.sum()>0 else None
        if HAVE and e["all"]: e["all"]["pt"]=t2p(e["all"]["t"],e["all"]["G"]-1)
        res[hh]=e
    P1[tz]=res
BH={tz:bh([P1[tz][h_]["all"]["p"] for h_ in range(24)]) for tz in P1}
BHt={tz:bh([P1[tz][h_]["all"]["pt"] for h_ in range(24)]) for tz in P1} if HAVE else None
BH48=bh([P1[tz][h_]["all"]["p"] for tz in ("UTC","NY") for h_ in range(24)])

# ================= Part 2 =================
ev=pd.read_csv(ROOT+"/owner_inputs/history_events_long.csv")
ev=ev[ev.ts_utc<CUT]
ev=ev[ev.ts_utc>="2024-03-01"]
evt=pd.to_datetime(ev.ts_utc,utc=True)
SDAYS={"L":{x.astimezone(LDN).date() for x in evt},"N":{x.astimezone(NY).date() for x in evt}}
idx={}
for tag,loc in (("L",ldn),("N",ny)):
    idx[tag]={(x.date(),x.hour):i for i,x in enumerate(loc)}
dates={"L":sorted({x.date() for x in ldn}),"N":sorted({x.date() for x in ny})}
def eligible(e): return ep[e]-wse[e]>=7200 and ep[e]<fre[e]-7200
STOP=40*PIP; SE=0.2*PIP; SS=0.5*PIP
def sim(e,s,T_out):
    if not eligible(e): return None
    entry=o[e]+spread[e]+SE if s==1 else o[e]-SE
    stop=entry-s*STOP
    i=e; px=None
    while i<n:
        if i>e and wse[i]!=wse[e]: xi,px,why,cost_sp=i-1,c[i-1]+(0 if s==1 else spread[i-1]),"FRI",spread[i-1]; break
        ask=0.0 if s==1 else spread[i]
        opx=o[i]+ask
        if i>e and s*(opx-stop)<=0: xi,px,why,cost_sp=i,opx-s*SS,"STOP_GAP",spread[i]; break
        if i>e and ep[i]>=T_out: xi,px,why,cost_sp=i,opx,"TIME",spread[i]; break
        hit=(l[i]+ask<=stop) if s==1 else (h[i]+ask>=stop)
        if hit: xi,px,why,cost_sp=i,stop-s*SS,"STOP",spread[i]; break
        i+=1
    if px is None: return None
    net=s*(px-entry)/PIP
    cost=(spread[e] if s==1 else cost_sp)/PIP+0.2+(0.5 if why.startswith("STOP") else 0)
    return dict(e=e,x=xi,net=net,gross=net+cost,cost=cost,why=why,xopen=(why in("TIME","STOP_GAP")))
# strategy: tz, legs = (start hour, end hour, side)
S={"W1":("L",[(7,11,-1)]),"W2":("L",[(8,16,-1)]),"W3":("N",[(11,16,1)]),"W4":("L",[(16,21,1)]),
   "W5":("L",[(8,16,-1),(16,21,1)])}
DESC={"W1":"ロンドン 07→11時 売り","W2":"ロンドン 08→16時 売り","W3":"NY 11→16時 買い",
      "W4":"ロンドン 16→21時 買い","W5":"W2 の後に W4(1日1組)"}
def at(tz,date,hour):
    z=LDN if tz=="L" else NY
    return dt.datetime(date.year,date.month,date.day,hour,tzinfo=z).timestamp()
def cycle(tz,date,legs,mirror):
    out=[]
    for a,b_,s in legs:
        e=idx[tz].get((date,a))
        if e is None: return None
        x=sim(e,-s if mirror else s,at(tz,date,b_))
        if x is None: return None
        out.append(x)
    return combine(out,date)
def combine(out,date):
    return dict(date=date,e=out[0]["e"],x=out[-1]["x"],net=sum(q["net"] for q in out),gross=sum(q["gross"] for q in out),
                cost=sum(q["cost"] for q in out),whys=[q["why"] for q in out])
def shifted(tz,date,legs,mirror,start):
    """same durations/sides, entry at local hour `start` on the same local date"""
    e=idx[tz].get((date,start))
    if e is None: return None
    out=[]; T=ep[e]
    for a,b_,s in legs:
        j=np.searchsorted(ep,T)
        if j>=n or ep[j]!=T: return None
        T=T+(b_-a)*3600
        x=sim(int(j),-s if mirror else s,T)
        if x is None: return None
        out.append(x)
    return combine(out,date)
def wilson(w,N,z=1.959964):
    p=w/N; D=1+z*z/N; ctr=(p+z*z/(2*N))/D; hw=z*np.sqrt(p*(1-p)/N+z*z/(4*N*N))/D
    return ctr-hw,ctr+hw
span=(ep[-1]+3600-ep[0])/86400/30.4375
BOOT=np.random.default_rng(SEED).integers(0,NM,(NB,NM))
def mon_of(t): return ny_or(t)
CELLS={}; TRADES={}
for name,(tz,legs) in S.items():
    for mirror in (False,True):
        allt=[t for t in (cycle(tz,D,legs,mirror) for D in dates[tz]) if t]
        for exS in (False,True):
            tr=[t for t in allt if not (exS and t["date"] in SDAYS[tz])]
            tr.sort(key=lambda t:(t["x"],t["e"]))
            P=np.array([t["net"] for t in tr]); G=np.array([t["gross"] for t in tr]); R=P/40
            mo=np.array([MONTHS.index(t["date"].strftime("%Y-%m")) for t in tr]); N=len(tr)
            cnt=np.bincount(mo,minlength=NM); den=cnt[BOOT].sum(1)
            def ci(v):
                s_=np.bincount(mo,v,NM); return [float(z) for z in np.percentile(s_[BOOT].sum(1)/den,[2.5,97.5])]
            W=int((P>0).sum()); aw=P[P>0].mean(); al=-P[P<=0].mean()
            st=cur=0
            for p in P:
                cur=cur+1 if p<=0 else 0; st=max(st,cur)
            eq=np.r_[0,np.cumsum(R)]; sR=np.bincount(mo,R,NM); tot=R.sum()
            sub={}
            for nm,lo,hi in SUBS:
                m_=np.array([lo<=t["date"].strftime("%Y-%m")<=hi for t in tr])
                sub[nm]=dict(n=int(m_.sum()),pips=float(P[m_].mean()),R=float(R[m_].mean()),gross=float(G[m_].mean()))
            # control A: matched UTC entry hour + side, drawn from all days with the same exit
            pool={}
            for t in allt: pool.setdefault(int(uh[t["e"]]),[]).append(t["net"])
            need={}
            for t in tr: need[int(uh[t["e"]])]=need.get(int(uh[t["e"]]),0)+1
            g=np.random.default_rng(SEED); acc=np.zeros(NS)
            for hr,k_ in sorted(need.items()):
                pl=np.array(pool[hr]); acc+=pl[g.integers(0,len(pl),(NS,k_))].sum(1)
            acc/=N
            # control B: shifted start hour on the same dates
            M=np.full((N,24),np.nan); MG=M.copy()
            for i,t in enumerate(tr):
                for hr in range(24):
                    q=shifted(tz,t["date"],legs,mirror,hr)
                    if q: M[i,hr]=q["net"]; MG[i,hr]=q["gross"]
            g=np.random.default_rng(SEED+1); accB=np.zeros(NS); accBG=np.zeros(NS)
            for i in range(N):
                av=np.flatnonzero(~np.isnan(M[i])); j=av[g.integers(0,len(av),NS)]
                accB+=M[i,j]; accBG+=MG[i,j]
            accB/=N; accBG/=N
            hm=np.nanmean(M,0); hg=np.nanmean(MG,0); h0=legs[0][0]
            key=(name,mirror,exS)
            CELLS[key]=dict(n=N,pm=N/span,win=W/N,wl=wilson(W,N),be=float(al/(al+aw)),aw=float(aw),al=float(al),
                pips=float(P.mean()),pips_ci=ci(P),R=float(R.mean()),R_ci=ci(R),gross=float(G.mean()),gross_ci=ci(G),
                cost=float(np.mean([t["cost"] for t in tr])),
                pf=float(P[P>0].sum()/-P[P<0].sum()),streak=st,worst=float(R.min()),worst_date=str(tr[int(R.argmin())]["date"]),
                dd=float((np.maximum.accumulate(eq)-eq).max()),n12=int((R<-1.2).sum()),
                totR=float(tot),bestR=float(sR.max()),bestm=MONTHS[int(sR.argmax())],
                sub=sub,pctA=float((acc<P.mean()).mean()*100),A_mean=float(acc.mean()),A_lo=float(np.percentile(acc,2.5)),A_hi=float(np.percentile(acc,97.5)),
                pctB=float((accB<P.mean()).mean()*100),B_mean=float(accB.mean()),pctBG=float((accBG<G.mean()).mean()*100),BG_mean=float(accBG.mean()),
                rank=int((hm>hm[h0]).sum()+1),rankG=int((hg>hg[h0]).sum()+1),nstop=sum(w.startswith("STOP") for t in tr for w in t["whys"]),
                nfri=sum(w=="FRI" for t in tr for w in t["whys"]))
            TRADES[key]=tr
json.dump(dict(P1=P1,BH=BH,BHt=BHt,BH48=BH48,cells={f"{k[0]}|{'mirror' if k[1] else 'base'}|{'exS' if k[2] else 'all'}":v for k,v in CELLS.items()},
  n_loaded=n_loaded,n=n,n_dropped=n_dropped,first=str(d.t.iloc[0]),last=str(d.t.iloc[-1]),span=span,nev=len(ev),
  nSL=len(SDAYS["L"]),DESC=DESC,months=MONTHS,have=HAVE),open(OUT+"res.json","w"),indent=1,default=float)
json.dump({f"{k[0]}|{'mirror' if k[1] else 'base'}|{'exS' if k[2] else 'all'}":[(str(t["date"]),float(ep[t["e"]]),float(ep[t["x"]]),round(t["net"],6),t["whys"]) for t in v] for k,v in TRADES.items()},open(OUT+"trades.json","w"))
raise SystemExit
print("done",time.time()-T0)
for k,v in CELLS.items():
    print(k,v["n"],round(v["win"],3),round(v["be"],3),round(v["gross"],2),round(v["pips"],2),[round(z,2) for z in v["pips_ci"]],[round(v["sub"][s]["pips"],2) for s in v["sub"]],round(v["pctA"]),round(v["pctB"]),round(v["pctBG"]),v["rank"],v["rankG"],v["nstop"],v["nfri"],v["n12"])
for tz in P1:
    print(tz,BH[tz],BHt and BHt[tz])
    for h_ in range(24):
        a=P1[tz][h_]["all"]; print(h_,a["n"],round(a["mean"],2),round(a["lo"],2),round(a["hi"],2),round(a["p"],4),round(a.get("pt",-1),4),round(P1[tz][h_]["oo"]["mean"],2),[round(P1[tz][h_][s]["mean"],2) for s in ("P1","P2","P3")])
print(BH48,n_loaded,n,n_dropped)
json.dump({f"{k[0]}|{'mirror' if k[1] else 'base'}|{'exS' if k[2] else 'all'}":[(str(t["date"]),float(ep[t["e"]]),float(ep[t["x"]]),round(t["net"],6),t["whys"]) for t in v] for k,v in TRADES.items()},open(OUT+"trades.json","w"))
