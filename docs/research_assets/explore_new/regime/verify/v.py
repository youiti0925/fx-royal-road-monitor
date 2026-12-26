import pandas as pd, numpy as np, json, sys, time
T0=time.time()
CSV="/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv"
PIP=1e-4
def load(cut="2025-07-01T00:00:00Z"):
    d=pd.read_csv(CSV); d["t"]=pd.to_datetime(d.t_utc,utc=True)
    d=d[d.t<pd.Timestamp(cut)].reset_index(drop=True)
    return d
def prep(d):
    d=d.copy()
    n=len(d); o,h,l,c=(d[x].to_numpy() for x in ["open","high","low","close"])
    # ATR14 Wilder, standard TR with prev close (no gap special-casing) -> my own choice differs from operator
    pc=np.r_[np.nan,c[:-1]]
    tr=np.nanmax(np.c_[h-l,np.abs(h-pc),np.abs(l-pc)],axis=1)
    if MODE_GAPTR:
        dtm=d.t.diff().dt.total_seconds().to_numpy(); g=np.r_[True,dtm[1:]>5400]
        tr=np.where(g,h-l,tr)
    atr=np.full(n,np.nan); atr[13]=tr[:14].mean()
    for i in range(14,n): atr[i]=(atr[i-1]*13+tr[i])/14
    atr[:WARM]=np.nan
    d["atr"]=atr
    d["sma"]=d.close.rolling(20).mean()
    d["pmax"]=d.close.rolling(24).max().shift(1); d["pmin"]=d.close.rolling(24).min().shift(1)
    for N in (24,48):
        num=(d.close-d.close.shift(N)).abs(); den=d.close.diff().abs().rolling(N).sum()
        d[f"er{N}"]=num/den
    ny=d.t.dt.tz_convert("America/New_York")
    d["nyh"]=ny.dt.hour; d["uh"]=d.t.dt.hour
    d["spr"]=np.where(d.nyh==17,2.5,np.where((d.uh>=7)&(d.uh<=19),0.6,1.0))
    # trading week: starts Sunday 17:00 NY; id = date of (ny - 17h) week-start Sunday
    sh=ny-pd.Timedelta(hours=17)          # wall-clock shift: FX day
    naive=sh.dt.tz_localize(None)
    wd=(naive.dt.dayofweek+1)%7           # Sunday=0
    wstart=(naive.dt.normalize()-pd.to_timedelta(wd,unit="D"))
    d["wk"]=wstart
    # hours since week start / until week end in NY wall clock (week = Sun17 -> Fri17 = 120h)
    hrs=(naive-wstart).dt.total_seconds()/3600
    d["hin"]=hrs; d["hleft"]=120-hrs      # bar opens hleft hours before week end
    d["ym"]=d.t.dt.strftime("%Y-%m")
    return d
def simulate(D,k,s,dist):
    """scalar; entry at open k+1; returns pips, exit idx or None if unresolved"""
    o,h,l,c,spr,wk,HL=D
    e=k+1; n=len(o)
    if s==1: entry=o[e]+(spr[e]+0.2)*PIP
    else: entry=o[e]-0.2*PIP
    stop=entry-s*dist; tgt=entry+s*dist
    for i in range(e,e+24):
        if i>=n: return None,None,None
        add=0.0 if s==1 else spr[i]*PIP    # shorts exit on ask
        oo,hh,ll,cc=o[i]+add,h[i]+add,l[i]+add,c[i]+add
        if i>e:
            if wk[i]!=wk[e]: return s*(oo-entry)/PIP,i,"wk"   # should not happen (forced at last bar)
            if s*(oo-stop)<=0: return s*(oo-s*0.5*PIP-entry)/PIP,i,"gap"
        hit_s = ll<=stop if s==1 else hh>=stop
        hit_t = hh>=tgt if s==1 else ll<=tgt
        if hit_s: return s*(stop-s*0.5*PIP-entry)/PIP,i,"stop"
        if hit_t: return s*(tgt-entry)/PIP,i,"tgt"
        last_of_week = (i+1<n and (wk[i+1]!=wk[i] or (FRI17 and HL[i+1]<=0))) or (FRI17 and HL[i]<=1)
        if last_of_week: return s*(cc-entry)/PIP,i,"wkend"
        if i==e+23: return s*(cc-entry)/PIP,i,"time"
        if i+1>=n: return None,None,None
def run(d,terc_from=None):
    n=len(d)
    D=tuple(d[x].to_numpy() for x in ["open","high","low","close","spr"])+(d.wk.to_numpy(),d.hleft.to_numpy())
    o,h,l,c,spr,wk,HL=D
    atr,sma=d.atr.to_numpy(),d.sma.to_numpy()
    tsec=d.t.astype("int64").to_numpy()//10**9 if str(d.t.dtype).endswith("ns, UTC]") else (d.t-pd.Timestamp(0,tz="UTC")).dt.total_seconds().to_numpy().astype(np.int64)
    cont=np.r_[tsec[1:]-tsec[:-1]==3600,False]
    hin,hleft=d.hin.to_numpy(),d.hleft.to_numpy()
    ok=np.zeros(n,bool)
    ok[:-1]=cont[:-1]&(hin[1:]>=2)&(hleft[1:]>2)&~np.isnan(atr[:-1])
    p1=(d.ym>="2024-03")&(d.ym<="2024-08")
    thr={}; ter={}
    for N in (24,48):
        er=d[f"er{N}"]
        q=terc_from[N] if terc_from else tuple(er[p1].dropna().quantile([1/3,2/3]))
        thr[N]=q; ter[N]=np.where(er.isna(),-1,np.where(er<=q[0],0,np.where(er<=q[1],1,2)))
    sig={}
    with np.errstate(invalid="ignore"):
        for Z in (1.5,2.0,2.5):
            sig[("FADE",Z)]=np.where(c-sma>Z*atr,-1,np.where(sma-c>Z*atr,1,0))
        sig[("FOLLOW",None)]=np.where(c>d.pmax.to_numpy(),1,np.where(c<d.pmin.to_numpy(),-1,0))
    cells={}
    for N in (24,48):
        for (typ,Z),sg in sig.items():
            for ti,tn in enumerate(["low","mid","high"]):
                tr=[]; free=-1
                for k in np.flatnonzero((sg!=0)&ok&(ter[N]==ti)):
                    if k<free: continue
                    s=int(sg[k]); e=k+1
                    if typ=="FADE":
                        entry=o[e]+(spr[e]+0.2)*PIP if s==1 else o[e]-0.2*PIP
                        dist=s*(sma[k]-entry)
                        if dist<=0: continue
                    else: dist=1.5*atr[k]
                    p,x,why=simulate(D,k,s,dist)
                    if p is None: free=n+1; continue
                    free=x
                    tr.append((k,s,dist/PIP,p,p/(dist/PIP),x,why))
                cells[(typ,N,Z,tn)]=pd.DataFrame(tr,columns=["k","s","D","P","R","x","why"])
    return cells,thr,ok,D
def boot_ci(df,d,B=2000,seed=7):
    ym=d.ym.to_numpy()[df.k.to_numpy()+1]
    months=sorted(d.ym.unique()); M=len(months)
    idx={m:i for i,m in enumerate(months)}
    mi=np.array([idx[m] for m in ym])
    cnt=np.bincount(mi,minlength=M).astype(float)
    out={}
    rng=np.random.default_rng(seed)
    w=np.array([np.bincount(rng.integers(0,M,M),minlength=M) for _ in range(B)],float)
    for col in ("R","P"):
        s=np.bincount(mi,df[col].to_numpy(),M)
        den=w@cnt; v=(w@s)[den>0]/den[den>0]
        out[col]=np.percentile(v,[2.5,97.5])
    return out
def subs(df,d):
    ym=d.ym.to_numpy()[df.k.to_numpy()+1]
    r=[]
    for lo,hi in [("2024-03","2024-08"),("2024-09","2025-01"),("2025-02","2025-06")]:
        m=(ym>=lo)&(ym<=hi); r.append((int(m.sum()),df.R[m].mean() if m.any() else np.nan, df.P[m].mean() if m.any() else np.nan))
    return r
def summ(df,d):
    n=len(df); w=(df.P>0).sum(); b=boot_ci(df,d)
    df2=df.sort_values(["x","k"]); eq=np.r_[0,df2.R.cumsum()]
    st=cur=0
    for p in df2.P:
        cur=cur+1 if p<=0 else 0; st=max(st,cur)
    return dict(n=n,win=w/n,P=df.P.mean(),R=df.R.mean(),Rci=b["R"],Pci=b["P"],pf=df.P[df.P>0].sum()/-df.P[df.P<0].sum(),
        worst=df.R.min(),dd=(np.maximum.accumulate(eq)-eq).max(),streak=st,tail=int((df.R<-1.2).sum()),sub=subs(df,d),
        be=np.mean((df.D+0.5)/(2*df.D+0.5)))
if __name__=="__main__":
    MODE_GAPTR=int(sys.argv[1]) if len(sys.argv)>1 else 1
    WARM=int(sys.argv[2]) if len(sys.argv)>2 else 70
    FRI17=int(sys.argv[3]) if len(sys.argv)>3 else 1
    d=prep(load()); print(len(d),d.t.max())
    cells,thr,ok,D=run(d); print(thr, ok.sum())
    op=json.load(open("../result.json"))["cells"]
    res={}
    for N in (24,48):
        for Z in (1.5,2.0,2.5):
            a,b=cells[("FADE",N,Z,"low")],cells[("FOLLOW",N,None,"high")]
            cells[("SWITCH",N,Z,"-")]=pd.concat([a,b],ignore_index=True)
    for key,df in cells.items():
        s=summ(df,d)
        ok_=f"{key[0]}|{key[1]}|{key[2] if key[2] else '-'}|{key[3]}"
        q=op[ok_]
        flag="" if (s['n']==q['n'] and abs(s['R']-q['R'])<5e-4 and abs(s['P']-q['pips'])<5e-3) else "  <-- DIFF"
        print(f"{ok_:18s} n={s['n']:4d}/{q['n']:4d} win={s['win']*100:4.1f} be={s['be']*100:.1f} P={s['P']:+.2f}/{q['pips']:+.2f} R={s['R']:+.3f}/{q['R']:+.3f} ci[{s['Rci'][0]:+.3f},{s['Rci'][1]:+.3f}]/[{q['R_ci'][0]:+.3f},{q['R_ci'][1]:+.3f}] pf={s['pf']:.2f} worst={s['worst']:.2f}/{q['worst']:.2f} dd={s['dd']:.1f}/{q['dd']:.1f} st={s['streak']}/{q['streak']} tail={s['tail']}/{q['ntail']} sub="+" ".join(f"{r:+.3f}({m})" for m,r,_ in s['sub'])+flag)
    pd.to_pickle(cells,f"cells_{MODE_GAPTR}_{WARM}_{FRI17}.pkl")
    print("rt",time.time()-T0)
