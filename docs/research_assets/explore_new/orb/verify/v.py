import pandas as pd, numpy as np, json, itertools, time, sys
from zoneinfo import ZoneInfo
T0=time.time()
PIP=1e-4
CSV="/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv"
EVF="/home/user/fx-royal-road-monitor/owner_inputs/history_events_long.csv"
CUT=pd.Timestamp("2025-07-01",tz="UTC")
SESS={"LDN":(list(range(0,7)),list(range(7,12)),16),"NY":(list(range(7,12)),list(range(12,16)),20)}
RR={"S1":1.0,"S2":0.5,"S3":1.0}

class Data:
    def __init__(s, df, extra_cost=0.0):
        df=df.sort_values("t_utc").reset_index(drop=True)
        s.df=df; s.t=df.t_utc; s.o=df.open.values; s.h=df.high.values; s.l=df.low.values; s.c=df.close.values
        s.n=len(df)
        s.hour=df.t_utc.dt.hour.values; s.date=df.t_utc.dt.strftime("%Y-%m-%d").values
        s.dow=df.t_utc.dt.dayofweek.values
        s.month=df.t_utc.dt.strftime("%Y-%m").values
        ny=df.t_utc.dt.tz_convert(ZoneInfo("America/New_York"))
        sp=np.where((s.hour>=7)&(s.hour<=19),0.6,1.0); sp=np.where(ny.dt.hour.values==17,2.5,sp)
        s.sp=(sp+extra_cost)*PIP
        # trading week id: week of (t + 7h shifted) -> use gaps > 24h as week breaks
        ts=((df.t_utc-pd.Timestamp("1970-01-01",tz="UTC")).dt.total_seconds()).astype("int64").values
        s.ts=ts
        brk=np.r_[True,np.diff(ts)>24*3600]
        s.wk=np.cumsum(brk)
        first=pd.Series(ts).groupby(s.wk).transform("min").values; last=pd.Series(ts).groupby(s.wk).transform("max").values
        s.entry_ok=(ts-first>=2*3600)&(last+3600-ts>2*3600)   # not in first 2 bars or last 2 bars of week
        # ATR14 Wilder, plain (TR with prev close, no gap special-casing except first)
        tr=np.maximum(s.h-s.l,np.maximum(np.abs(s.h-np.r_[s.c[0],s.c[:-1]]),np.abs(s.l-np.r_[s.c[0],s.c[:-1]])))
        gap=np.r_[True,np.diff(ts)>3600+1800]; tr=np.where(gap,s.h-s.l,tr)
        atr=np.full(s.n,np.nan); a=tr[:14].mean(); atr[13]=a
        for i in range(14,s.n): a=(a*13+tr[i])/14; atr[i]=a
        atr[:69]=np.nan
        s.atr=atr
        s.idx={(s.date[i],int(s.hour[i])):i for i in range(s.n)}
        s.days=sorted(set(s.date))
        # daily close per weekday date
        dc={}
        for i in range(s.n):
            if s.dow[i]<5: dc[s.date[i]]=s.c[i]
        s.wdays=sorted(dc); s.dc=dc

def evdays():
    ev=pd.read_csv(EVF); tt=pd.to_datetime(ev.ts_utc,utc=True); ev=ev[tt<CUT]; tt=tt[tt<CUT]
    return set(tt[tt.dt.hour<16].dt.strftime("%Y-%m-%d"))

def dayinfo(D,sname,EV):
    orh,win,xh=SESS[sname]; out={}; widths=[]
    import bisect
    for d in D.days:
        ii=[D.idx.get((d,x)) for x in orh]
        if any(i is None for i in ii): continue
        hi=max(D.h[i] for i in ii); lo=min(D.l[i] for i in ii); w=hi-lo
        narrow=len(widths)>=20 and w<np.median(widths[-20:])
        p=bisect.bisect_left(D.wdays,d)
        pd_=0
        if p>=2:
            diff=D.dc[D.wdays[p-1]]-D.dc[D.wdays[p-2]]
            pd_=1 if diff>1e-9 else (-1 if diff<-1e-9 else 0)
        out[d]=dict(hi=hi,lo=lo,w=w,narrow=bool(narrow),pdir=pd_,quiet=d not in EV)
        widths.append(w)
    return out

def signals(D,sname,I):
    orh,win,xh=SESS[sname]; sig=[]
    for d,v in I.items():
        for hr in win:
            k=D.idx.get((d,hr))
            if k is None: continue
            sb=1 if D.c[k]>v["hi"] else (-1 if D.c[k]<v["lo"] else 0)
            if sb==0: continue
            e=k+1
            if e<D.n and D.ts[e]-D.ts[k]==3600 and D.date[e]==d and D.entry_ok[e] and not np.isnan(D.atr[k]):
                sig.append((d,k,e,sb))
            break
    return sig

def sim(D,e,side,ex,dist,xh,tie_stop=True):
    """dist: for S1/S2 distance from entry-bar open (bid) to the stop level; S3: ATR from fill.
    returns (R,pips,exit_idx,risk_pips,why,samebar)"""
    o,h,l,c,sp=D.o,D.h,D.l,D.c,D.sp
    fill = o[e]+sp[e]+0.2*PIP if side==1 else o[e]-0.2*PIP
    if ex=="S3": stop=fill-side*dist
    else:
        if dist<=0: return None
        stop=o[e]-side*dist
    risk=abs(fill-stop); tgt=fill+side*RR[ex]*risk
    i=e; same=False
    while True:
        a = 0.0 if side==1 else sp[i]      # exit quote: long sells bid, short buys ask
        O,H,L,C=o[i]+a,h[i]+a,l[i]+a,c[i]+a
        if side==1:
            gap = i>e and O<=stop; hs = L<=stop; ht = H>=tgt
        else:
            gap = i>e and O>=stop; hs = H>=stop; ht = L<=tgt
        if gap: px=O-side*0.5*PIP; why="GAP"; break
        if hs and ht: same=True
        if hs and (tie_stop or not ht): px=stop-side*0.5*PIP; why="STOP"; break
        if ht: px=tgt; why="TGT"; break
        j=i+1
        if j>=D.n or D.date[j]!=D.date[e] or D.hour[j]>=xh or D.wk[j]!=D.wk[e]: px=C; why="TIME"; break
        i=j
    pips=side*(px-fill)/PIP
    return (pips/(risk/PIP),pips,i,risk/PIP,why,same)

def trades(D,sname,I,sig,mode,ex,**kw):
    xh=SESS[sname][2]; out=[]
    for d,k,e,sb in sig:
        v=I[d]; s=sb if mode=="break" else -sb
        if ex=="S3": dist=D.atr[k]; q=1.0
        else:
            lvl=(v["hi"]+v["lo"])/2 if ex=="S1" else (v["lo"] if sb==1 else v["hi"])
            dist=sb*(D.o[e]-lvl); q=dist/v["w"]
        r=sim(D,e,s,ex,dist,xh,**kw)
        if r is None: continue
        out.append(dict(d=d,k=k,e=e,sb=sb,s=s,q=q,R=r[0],pips=r[1],x=r[2],risk=r[3],why=r[4],same=r[5],month=D.month[e]))
    return out

def passes(v,sb,fl):
    return (not fl[0] or v["narrow"]) and (not fl[1] or v["pdir"]==sb) and (not fl[2] or v["quiet"])

def load(cut=CUT):
    df=pd.read_csv(CSV); df["t_utc"]=pd.to_datetime(df.t_utc,utc=True)
    if cut is not None: df=df[df.t_utc<cut]
    return df
