import pandas as pd, numpy as np
CSV="/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv"
full=pd.read_csv(CSV); full["t"]=pd.to_datetime(full["t_utc"],utc=True)
print("file rows",len(full),"monotonic",full.t.is_monotonic_increasing,"dups",full.t.duplicated().sum(),"last",full.t.max())
df=full[full.t<pd.Timestamp("2025-07-01",tz="UTC")].reset_index(drop=True); n=len(df); print("used",n)
o,h,l,c=(df[x].values for x in ["open","high","low","close"])
ny=df.t.dt.tz_convert("America/New_York"); bucket=(ny.dt.weekday*24+ny.dt.hour).values
pc=np.r_[o[0],c[:-1]]
shape=np.log(np.stack([o,h,l,c],1)/pc[:,None])
ts=((df.t-pd.Timestamp("1970-01-01",tz="UTC")).dt.total_seconds()).values
gap=np.r_[True,np.diff(ts)>5400]
def atr14(h,l,c):
    p=np.r_[c[0],c[:-1]]; tr=np.maximum(h-l,np.maximum(abs(h-p),abs(l-p))); tr[gap]=(h-l)[gap]
    a=np.full(len(c),np.nan); x=tr[:14].mean(); a[13]=x
    for i in range(14,len(c)): x=(x*13+tr[i])/14; a[i]=x
    a[:69]=np.nan; return a
def zig(h,l,c,a,mult):
    # simple causal ATR zigzag: reversal when price retraces mult*ATR from running extreme; returns leg durations (extreme-to-extreme)
    piv=[];d=0;i0=69;hi=h[i0];ih=i0;lo=l[i0];il=i0
    for i in range(i0,len(c)):
        if d>=0 and h[i]>hi: hi=h[i];ih=i
        if d<=0 and l[i]<lo: lo=l[i];il=i
        th=mult*a[i]
        if d>=0 and hi-l[i]>=th and i>ih:
            piv.append(ih); d=-1; lo=l[i]; il=i
        elif d<=0 and h[i]-lo>=th and i>il:
            piv.append(il); d=1; hi=h[i]; ih=i
    return np.diff(piv)
def touch(h,l,c,a):
    s20=pd.Series(c).rolling(20).mean().values; s75=pd.Series(c).rolling(75).mean().values
    sl=np.r_[np.full(10,np.nan),s75[10:]-s75[:-10]]
    iv=[];res=0;tot=0
    for s in(1,-1):
        with np.errstate(invalid="ignore"):
            tr=(s*(c-s75)>0)&(s*(s20-s75)>0)&(s*sl>0)
            near=l if s==1 else h
            d=s*(near-s20)-0.1*a
            wrong=s*(c-s75)<0
        sep=pd.Series((d>0).astype(float)).rolling(5).sum().shift(1).values==5
        ev=np.flatnonzero(tr&(d<=0)&sep)
        for x,y in zip(ev,ev[1:]):
            if not wrong[x:y+1].any(): iv.append(y-x)
        for k in ev:
            j=k-1
            while j>0 and d[j-1]>0: j-=1
            ext=h[j:k].max() if s==1 else l[j:k].min()
            for i in range(k,len(c)):
                if wrong[i]: tot+=1;break
                if i>k and (h[i]>ext if s==1 else l[i]<ext): tot+=1;res+=1;break
    iv=np.array(iv)
    return np.median(iv),iv.std(ddof=1)/iv.mean(),res/tot,len(iv),tot
def acf(x,L=120):
    x=x-x.mean();d=(x*x).sum();return np.array([(x[k:]*x[:-k]).sum()/d for k in range(1,L+1)])
def pg(x):
    x=x-x.mean();return (np.abs(np.fft.rfft(x))**2/(x*x).sum())[1:]
def analyse(o,h,l,c):
    a=atr14(h,l,c); r=np.diff(np.log(c)); out={}
    for m in(1.5,3,6):
        d=zig(h,l,c,a,m); out[f"zcv{m}"]=d.std(ddof=1)/d.mean(); out[f"zmed{m}"]=np.median(d); out[f"zn{m}"]=len(d)
    out["t_med"],out["t_cv"],out["t_res"],out["t_n"],out["t_tot"]=touch(h,l,c,a)
    out["acf_r"]=acf(r);out["acf_a"]=acf(abs(r));out["pg_r"]=pg(r);out["pg_a"]=pg(abs(r))
    return out
real=analyse(o,h,l,c)
rng=np.random.default_rng(777); S=[]
# volatility-by-bucket check
r_real=shape[:,3]
for it in range(200):
    perm=np.arange(n)
    for g in np.unique(bucket):
        idx=np.flatnonzero(bucket==g); perm[idx]=rng.permutation(idx)
    s=shape[perm]; cc=o[0]*np.exp(np.cumsum(s[:,3])); p=np.r_[o[0],cc[:-1]]
    oo,hh,ll=(p*np.exp(s[:,i]) for i in(0,1,2))
    if it==0:
        v1=pd.Series(abs(r_real)).groupby(bucket).mean(); v2=pd.Series(abs(np.log(cc/p))).groupby(bucket).mean()
        print("bucket mean|r| max abs diff real vs surrogate:",float((v1-v2).abs().max()), "buckets",len(v1),"min bucket size",pd.Series(bucket).value_counts().min())
    S.append(analyse(oo,hh,ll,cc))
for k in real:
    if k.startswith(("acf","pg")): continue
    v=np.array([s[k] for s in S]); print(f"{k}: real {real[k]:.3f} sur mean {v.mean():.3f} band {np.percentile(v,2.5):.3f}..{np.percentile(v,97.5):.3f}")
per=(n-1)/np.arange(1,len(real["pg_r"])+1); sel=(per>=2)&(per<=500)
for k in("acf_r","acf_a"):
    M=np.array([s[k] for s in S]); lo,hi=np.percentile(M,[2.5,97.5],0); out=(real[k]<lo)|(real[k]>hi)
    mu=M.mean(0);sd=M.std(0,ddof=1); thr=np.percentile(np.abs((M-mu)/sd).max(1),95); g=np.abs((real[k]-mu)/sd)>thr
    print(k,"pointwise outside",out.sum(),"of 120 (expect ~6); lags",(np.flatnonzero(out)+1).tolist()[:30],"global",(np.flatnonzero(g)+1).tolist()[:20], "acf lag1,24",real[k][0].round(4),real[k][23].round(4),"sur",mu[0].round(4),mu[23].round(4))
for k in("pg_r","pg_a"):
    M=np.array([s[k] for s in S]); mu=M.mean(0); thr=np.percentile((M/mu)[:,sel].max(1),95); ratio=real[k]/mu; g=sel&(ratio>thr)
    mean_all=real[k][sel].mean()
    i=np.flatnonzero(sel)[np.argmax(real[k][sel])]
    print(k,"global-significant vs surrogate:",g.sum(),[(round(per[j],1),round(ratio[j],1)) for j in np.flatnonzero(g)][:10],"| top raw peak period",round(per[i],1),"x mean",round(real[k][i]/mean_all,1), "surrogate has same peak ratio",round(mu[i]/mu[sel].mean(),1))
