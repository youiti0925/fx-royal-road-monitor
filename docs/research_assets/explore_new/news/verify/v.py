import json, sys, time, itertools
import numpy as np, pandas as pd
T0=time.time()
ROOT="/home/user/fx-royal-road-monitor/"
PIP=1e-4
def load(cut="2025-07-01T00:00:00Z"):
    d=pd.read_csv(ROOT+"data/ohlc/yf_eurusd_h1_730d_20261222.csv")
    d["t"]=pd.to_datetime(d.t_utc,utc=True)
    d=d[d.t<pd.Timestamp(cut)].reset_index(drop=True)
    return d
def atr14(h,l,c,ts,gaprule=True,warm=70):
    n=len(h); tr=np.empty(n)
    for i in range(n):
        if i==0 or (gaprule and ts[i]-ts[i-1]>3600+1800): tr[i]=h[i]-l[i]
        else: tr[i]=max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))
    out=np.full(n,np.nan); a=tr[:14].mean()
    for i in range(13,n):
        if i>13: a=(a*13+tr[i])/14
        if i+1>=warm: out[i]=a
    return out
class M: pass
def prep(d,gaprule=True,warm=70):
    m=M(); m.n=len(d)
    m.o,m.h,m.l,m.c=[d[x].to_numpy(float) for x in ("open","high","low","close")]
    m.T=d.t; m.ts=(d.t.astype("int64")//10**9).to_numpy() if str(d.t.dtype).endswith("ns, UTC]") else np.array([int(x.timestamp()) for x in d.t])
    m.atr=atr14(m.h,m.l,m.c,m.ts,gaprule,warm)
    ny=d.t.dt.tz_convert("America/New_York")
    m.hour=d.t.dt.hour.to_numpy(); m.nyh=ny.dt.hour.to_numpy()
    sp=np.where((m.hour>=7)&(m.hour<=19),0.6,1.0); sp[m.nyh==17]=2.5; m.sp=sp*PIP
    # trading week: Sunday 17:00 NY start; shift NY time by +7h -> week = Mon00..Fri24 in shifted clock
    sh=(ny+pd.Timedelta(hours=7)).dt.tz_localize(None)
    wk0=sh.dt.normalize()-pd.to_timedelta(sh.dt.weekday,unit="D")   # Monday 00:00 shifted = Sunday 17:00 NY
    m.week=wk0.to_numpy()
    m.h_from_start=((sh-wk0).dt.total_seconds()/3600).to_numpy()
    m.h_to_end=120-m.h_from_start    # Friday 17:00 NY = 120h after start (ignoring DST shift inside week: wall clock)
    # next 17:00 NY after bar open (wall clock): day index in shifted clock
    m.nyday=sh.dt.normalize().to_numpy()
    m.month=d.t.dt.strftime("%Y-%m").to_numpy()
    return m
def sim(m,k,s,ex,stop_first=True):
    """signal bar k, entry at open k+1. returns dict"""
    e=k+1; A=m.atr[k-1]
    entry=m.o[e]+m.sp[e]+0.2*PIP if s==1 else m.o[e]-0.2*PIP
    mult=1.5 if ex=="TS15" else 2.0
    stop=entry-s*mult*A; tgt=entry+s*1.5*A if ex=="TS15" else None
    i=e
    while True:
        a=0.0 if s==1 else m.sp[i]   # short exits at ask
        O,H,L,C=m.o[i]+a,m.h[i]+a,m.l[i]+a,m.c[i]+a
        if i>e and ((s==1 and O<=stop) or (s==-1 and O>=stop)): px=O-s*0.5*PIP; why="GAP"; break
        hit_s=(L<=stop) if s==1 else (H>=stop)
        hit_t=tgt is not None and ((H>=tgt) if s==1 else (L<=tgt))
        if hit_s: px=stop-s*0.5*PIP; why="STOP"; break
        if hit_t: px=tgt; why="TGT"; break
        last=(i+1>=m.n) or (m.week[i+1]!=m.week[e]) or (m.h_to_end[i]<=1.0+1e-9)
        if last: px=C; why="WEEK"; break
        if ex=="H4" and i-e+1==4: px=C; why="TIME"; break
        if ex=="H12" and i-e+1==12: px=C; why="TIME"; break
        if ex=="NY17" and (m.nyday[i+1]!=m.nyday[e]): px=C; why="TIME"; break
        i+=1
    pips=s*(px-entry)/PIP; rp=mult*A/PIP
    return dict(k=k,s=s,pips=pips,R=pips/rp,why=why,exit_i=i,rp=rp,month=m.month[e],hour=int(m.hour[e]),entry=entry,px=px)
def eligible(m,k):
    e=k+1
    return k>=1 and e<m.n and m.ts[e]-m.ts[k]==3600 and not np.isnan(m.atr[k-1]) and m.h_from_start[e]>=2-1e-9 and m.h_to_end[e]>=2+1-1e-9+0 -1  # entry bar opens >=2h before week end
FAM={"Non-Farm Employment Change":"NFP","CPI m/m":"CPI","Federal Funds Rate":"FOMC","FOMC Statement":"FOMC","FOMC Press Conference":"FOMC","Main Refinancing Rate":"ECB","Monetary Policy Statement":"ECB","ECB Press Conference":"ECB"}
def events():
    ev=pd.read_csv(ROOT+"owner_inputs/history_events_long.csv")
    ev["ts"]=pd.to_datetime(ev.ts_utc,utc=True); ev=ev[ev.ts<pd.Timestamp("2025-07-01",tz="UTC")].copy()
    ev["fam"]=ev.name.map(FAM); ev["unv"]=ev.checked_by.str.contains("unverified"); ev["bar"]=ev.ts.dt.floor("h")
    return ev
EXITS=["H4","H12","NY17","TS15"]
if __name__=="__main__":
    d=load(); m=prep(d)
    print("bars",m.n,d.t.min(),d.t.max())
    ev=events(); print("rows",len(ev),"unv",int(ev.unv.sum()),"ts groups",ev.ts.nunique(),"verified ts",ev[~ev.unv].ts.nunique(),"fam NaN",ev.fam.isna().sum())
    idx={int(x):i for i,x in enumerate(m.ts)}
    g=ev[~ev.unv].groupby(["fam","bar"]).size().reset_index()
    print("bar events",len(g), g.fam.value_counts().to_dict())
    E=[]
    for r in g.itertuples():
        e=idx.get(int(r.bar.timestamp()))
        if e is None: print("missing bar",r); continue
        ok=eligible(m,e)
        re=(m.c[e]-m.o[e])/m.atr[e-1] if not np.isnan(m.atr[e-1]) else np.nan
        E.append(dict(fam=r.fam,bar=str(r.bar),e=e,ok=bool(ok),re=float(re),rng=(m.h[e]-m.l[e])/PIP,rng_prev=(m.h[e-1]-m.l[e-1])/PIP,rng_next=(m.h[e+1]-m.l[e+1])/PIP))
    Ed=pd.DataFrame(E); pd.set_option("display.width",250); pd.set_option("display.max_rows",500)
    print(Ed.to_string())
    print("usable",Ed[Ed.ok].fam.value_counts().to_dict())
    print("median rng prev/e/next",Ed.rng_prev.median(),Ed.rng.median(),Ed.rng_next.median())
    months=sorted(set(m.month)); MI={x:i for i,x in enumerate(months)}
    rng=np.random.default_rng(7); W=np.stack([np.bincount(rng.integers(0,len(months),len(months)),minlength=len(months)) for _ in range(2000)]).astype(float)
    def boot(v,mo):
        mi=np.array([MI[x] for x in mo]); s=np.bincount(mi,v,len(months)); c=np.bincount(mi,minlength=len(months))
        den=W@c; ok=den>0; return np.percentile((W@s)[ok]/den[ok],[2.5,97.5])
    def sub(mo): return 0 if mo<="2024-08" else 1 if mo<="2025-01" else 2
    op=json.load(open("../result.json")); opc={(c["fam"],c["rule"],c["X"],c["exit"]):c for c in op["cells"]}
    rows=[]; trades={}
    for f in ["NFP","CPI","FOMC","ECB"]:
      for rule in ["CONT","REV"]:
        for X in [0.5,1.0,1.5]:
          for ex in EXITS:
            tr=[]
            for r in E:
                if r["fam"]!=f or not r["ok"] or abs(r["re"])<X: continue
                s=int(np.sign(r["re"]))*(1 if rule=="CONT" else -1)
                tr.append(sim(m,r["e"],s,ex))
            t=pd.DataFrame(tr); trades[(f,rule,X,ex)]=t
            R=t.R.to_numpy(); P=t.pips.to_numpy(); ci=boot(R,t.month); cp=boot(P,t.month)
            sp=[P[[sub(x)==j for x in t.month]] for j in range(3)]
            o_=opc[(f,rule,X,ex)]
            rows.append(dict(fam=f,rule=rule,X=X,ex=ex,n=len(t),win=(P>0).mean(),pips=P.mean(),R=R.mean(),lo=ci[0],hi=ci[1],plo=cp[0],phi=cp[1],worst=R.min(),
                s1=sp[0].mean() if len(sp[0]) else np.nan,s2=sp[1].mean() if len(sp[1]) else np.nan,s3=sp[2].mean() if len(sp[2]) else np.nan,
                n1=len(sp[0]),n2=len(sp[1]),n3=len(sp[2]),
                op_n=o_["n"],op_R=o_["R"],op_pips=o_["pips"],op_lo=o_["R_ci"][0],op_hi=o_["R_ci"][1],op_pct=o_["ctl"]["pct"]))
    res=pd.DataFrame(rows)
    res["dR"]=res.R-res.op_R; res["dP"]=res.pips-res.op_pips
    print("max |dR|",res.dR.abs().max(),"max |dP|",res.dP.abs().max(),"n mismatch",(res.n!=res.op_n).sum())
    print("CI diff max",(res.lo-res.op_lo).abs().max(),(res.hi-res.op_hi).abs().max())
    print(res.round(3).to_string())
    res.to_pickle("res.pkl"); pd.to_pickle(trades,"trades.pkl"); Ed.to_pickle("E.pkl")
    print("all above",(res.lo>0).sum(),"all below",(res.hi<0).sum(),"all3 pips",((res.s1>0)&(res.s2>0)&(res.s3>0)).sum())
    print("rt",time.time()-T0)
