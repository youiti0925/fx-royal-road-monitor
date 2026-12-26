import pandas as pd, numpy as np, json, sys, time
CSV="/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv"
PIP=1e-4; EPS=1e-9
def load(cut="2025-07-01T00:00:00Z"):
    df=pd.read_csv(CSV); df["t"]=pd.to_datetime(df["t_utc"],utc=True)
    df=df[df["t"]<pd.Timestamp(cut)].reset_index(drop=True)
    return df
def prep(df):
    d={}
    t=df["t"]; ny=t.dt.tz_convert("America/New_York")
    d["o"],d["h"],d["l"],d["c"]=[df[x].to_numpy(float) for x in ("open","high","low","close")]
    n=len(df); d["n"]=n
    ep=np.array([int(x.timestamp()) for x in t]); d["ep"]=ep
    hr=t.dt.hour.to_numpy(); d["hour"]=hr
    sp=np.where((hr>=7)&(hr<20),0.6,1.0); sp[(ny.dt.hour==17).to_numpy()]=2.5; d["sp"]=sp*PIP
    # trading day: NY+7h date; Sat/Sun shifted-days fold into Monday
    sh=(ny.dt.tz_localize(None)+pd.Timedelta(hours=7))
    day=sh.dt.normalize(); wd=day.dt.weekday
    day=day+pd.to_timedelta(np.where(wd==5,2,np.where(wd==6,1,0)),unit="D")
    d["day"]=day.to_numpy()
    wk=(day-pd.to_timedelta(day.dt.weekday,unit="D")).to_numpy(); d["wk"]=wk
    # hours since week start (Sunday 17:00 NY) and until Friday 17:00 NY, in NY wall clock of shifted time
    wk_start_sh=pd.Series(wk)  # Monday 00:00 shifted == Sunday 17:00 NY
    # use real epoch: compute week start epoch by localizing Sunday 17:00 NY
    ws=(pd.Series(wk)-pd.Timedelta(hours=7)).dt.tz_localize("America/New_York")
    we=(pd.Series(wk)+pd.Timedelta(days=5)-pd.Timedelta(hours=7)).dt.tz_localize("America/New_York")
    wse=np.array([int(x.timestamp()) for x in ws]); wee=np.array([int(x.timestamp()) for x in we])
    d["since"]=ep-wse; d["until"]=wee-ep
    # prev-day H/L for a bar: H/L of previous trading day group (min 1 bar)
    g=pd.DataFrame({"day":d["day"],"h":d["h"],"l":d["l"]}).groupby("day").agg(h=("h","max"),l=("l","min"),n=("h","size"))
    d["daytab"]=g
    ph=g["h"].shift(1); pl=g["l"].shift(1)
    d["pdh_e"]=ph.reindex(d["day"]).to_numpy(); d["pdl_e"]=pl.reindex(d["day"]).to_numpy()  # as seen by a bar in that day
    # ATR14 Wilder
    h,l,c=d["h"],d["l"],d["c"]
    tr=np.empty(n); tr[0]=h[0]-l[0]
    for i in range(1,n):
        if ep[i]-ep[i-1]>3600+1800: tr[i]=h[i]-l[i]
        else: tr[i]=max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))
    atr=np.full(n,np.nan); a=tr[:14].mean(); 
    for i in range(13,n):
        if i>13: a=(a*13+tr[i])/14
        if i>=69: atr[i]=a
    d["atr"]=atr
    d["sma"]=pd.Series(c).rolling(20).mean().to_numpy()
    elig=np.zeros(n,bool)
    for e in range(1,n):
        elig[e]=d["since"][e]>=7200 and d["until"][e]>7200 and ep[e]-ep[e-1]==3600 and not np.isnan(atr[e-1])
    d["elig"]=elig
    last=np.zeros(n,bool); last[:-1]=wk[1:]!=wk[:-1]; d["lastwk"]=last   # last bar of dataset is not known to be week end
    d["month"]=df["t"].dt.strftime("%Y-%m").to_numpy()
    return d

def levels(d,kind,k):
    c=d["c"][k]; a=d["atr"][k]; e=k+1
    if kind=="PDH": cand=[d["pdh_e"][e]]
    elif kind=="PDL": cand=[d["pdl_e"][e]]
    elif kind=="SMA20": cand=[d["sma"][k]]
    else:
        base=np.floor(c/0.005+1e-6)*0.005
        if abs(base-c)<1e-7: cand=[base+0.005,base-0.005]   # close exactly on level: use neighbours (matches operator choice)
        else: cand=[base+0.005,base]
    out=[]
    for L in cand:
        if np.isnan(L): continue
        if c<L-EPS and L-c<=a+EPS: out.append((-1,L))
        elif c>L+EPS and c-L<=a+EPS: out.append((1,L))
    return out

def fillpx(d,e,s,L,thr):
    o,h,l,sp=d["o"][e],d["h"][e],d["l"][e],d["sp"][e]
    if s==1:
        if l+sp<=L-thr+EPS:
            return (min(L,o+sp), o+sp<=L+EPS)
    else:
        if h>=L+thr-EPS:
            return (max(L,o), o>=L-EPS)
    return None

def simulate(d,e,s,entry,T,S,intrabar,upper=False,timeout=12):
    o,h,l,c,sp=d["o"],d["h"],d["l"],d["c"],d["sp"]
    stop=entry-s*S*PIP; tgt=entry+s*T*PIP
    for j in range(e,d["n"]):
        add=sp[j] if s==-1 else 0.0   # shorts exit at ask
        O,H,Lo,C=o[j]+add,h[j]+add,l[j]+add,c[j]+add
        if j>e:
            if d["wk"][j]!=d["wk"][e]: return (s*(O-entry)/PIP,j,"WK")   # should not happen
            if (s==1 and O<=stop+EPS) or (s==-1 and O>=stop-EPS):
                return (s*(O-s*0.5*PIP-entry)/PIP,j,"GAP")
        hs = Lo<=stop+EPS if s==1 else H>=stop-EPS
        if j==e and intrabar and not upper: ht = (C>=tgt-EPS) if s==1 else (C<=tgt+EPS)
        else: ht = H>=tgt-EPS if s==1 else Lo<=tgt+EPS
        if hs: return (-(S+0.5),j,"STOP")
        if ht: return (float(T),j,"TGT")
        if d["lastwk"][j] or d["until"][j]<=3600: return (s*(C-entry)/PIP,j,"WK")
        if j-e+1>=timeout: return (s*(C-entry)/PIP,j,"TIME")
    return None

def run(d,kind,fv,T,S,upper=False,nmax=None):
    n=d["n"] if nmax is None else nmax
    tr=[]; busy=-1
    for k in range(n-1):
        e=k+1
        if not d["elig"][e] or k<busy: continue
        got=[]
        for s,L in levels(d,kind,k):
            f=fillpx(d,e,s,L,1.2*PIP if fv=="STRICT" else 0.0)
            if f: got.append((abs(L-d["o"][e]),s,L,f))
        if not got: continue
        _,s,L,(px,gap)=min(got)
        if fv=="MARKET":
            en=e+1
            if en>=d["n"] or not d["elig"][en]: continue
            px=d["o"][en]+d["sp"][en]+0.2*PIP if s==1 else d["o"][en]-0.2*PIP
            r=simulate(d,en,s,px,T,S,False)
        else:
            en=e; r=simulate(d,e,s,px,T,S,not gap,upper)
        if r is None: continue
        tr.append(dict(e=en,s=s,L=L,px=px,pips=r[0],x=r[1],why=r[2],gap=gap,thru=fillpx(d,e,s,L,1.2*PIP) is not None))
        busy=r[1]
    return tr
EXITS=[("T10S10",10,10),("T15S15",15,15),("T10S20",10,20)]
LEVELS=["PDH","PDL","SMA20","RN50"]; FILLS=["OPT","STRICT","MARKET"]
SUBS=[("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")]
def wilson(w,n,z=1.959964):
    p=w/n; den=1+z*z/n; return ((p+z*z/2/n)-z*np.sqrt(p*(1-p)/n+z*z/4/n/n))/den,((p+z*z/2/n)+z*np.sqrt(p*(1-p)/n+z*z/4/n/n))/den
def stats(d,tr,S,rng):
    P=np.array([t["pips"] for t in tr]); m=np.array([d["month"][t["e"]] for t in tr])
    months=sorted(set(d["month"])); idx=np.array([months.index(x) for x in m])
    cnt=np.bincount(idx,minlength=len(months)); sm=np.bincount(idx,P,len(months))
    B=rng.integers(0,len(months),(2000,len(months)))
    bm=sm[B].sum(1)/np.maximum(cnt[B].sum(1),1)
    w=(P>0).sum(); n=len(P)
    sub=[P[(m>=a)&(m<=b)].mean() for a,b in SUBS]
    R=P/S; eq=np.r_[0,np.cumsum(R)]
    st=0;cur=0
    for p in P:
        cur=cur+1 if p<=0 else 0; st=max(st,cur)
    return dict(n=n,win=w/n,wil=wilson(w,n),pips=P.mean(),ci=np.percentile(bm,[2.5,97.5]).tolist(),sub=sub,
        pf=P[P>0].sum()/-P[P<=0].sum(),worst=R.min(),dd=(np.maximum.accumulate(eq)-eq).max(),tail=int((R<-1.2).sum()),streak=st,
        bestshare=(sm.max()/P.sum()) if P.sum()>0 else None)
