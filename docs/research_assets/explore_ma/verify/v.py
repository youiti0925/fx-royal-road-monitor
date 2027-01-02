# independent verifier: plain pandas/numpy, no repo imports
import pandas as pd, numpy as np, json, sys
from zoneinfo import ZoneInfo
CSV="/home/user/fx-royal-road-monitor/data/ohlc/yf_eurusd_h1_730d_20261222.csv"
CUT=pd.Timestamp("2025-07-01",tz="UTC")
rows=[]
with open(CSV) as f:
    hdr=f.readline()
    for line in f:
        p=line.strip().split(",")
        if pd.Timestamp(p[0])>=CUT: break
        rows.append(p)
df=pd.DataFrame(rows,columns=["t","o","h","l","c"]); df["t"]=pd.to_datetime(df["t"],utc=True)
for x in "ohlc": df[x]=df[x].astype(float)
assert df.t.is_monotonic_increasing and df.t.max()<CUT
n=len(df); print("bars",n,df.t.min(),df.t.max())
o,h,l,c=(df[x].values for x in "ohlc"); t=df.t
PIP=1e-4
ATR_MODE=sys.argv[1] if len(sys.argv)>1 else "repo"
# ATR14 Wilder (causal)
ts=((t-pd.Timestamp("1970-01-01",tz="UTC")).dt.total_seconds()).values.astype(np.int64)
pc=np.r_[np.nan,c[:-1]]
tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc))); 
gap=np.r_[True,(ts[1:]-ts[:-1])>3600+1800]
if ATR_MODE=="repo": tr[gap]=(h-l)[gap]
else: tr[0]=h[0]-l[0]
atr=np.full(n,np.nan); a=tr[:14].mean(); atr[13]=a
for i in range(14,n):
    a=(a*13+tr[i])/14; atr[i]=a
if ATR_MODE=="repo": atr[:69]=np.nan
cs=pd.Series(c)
sma20=cs.rolling(20).mean().values; sma75=cs.rolling(75).mean().values
ema21=np.full(n,np.nan); e=c[:21].mean(); ema21[20]=e
for i in range(21,n): e=e+2/22*(c[i]-e); ema21[i]=e
ema21[:104]=np.nan
MA={"SMA20":sma20,"EMA21":ema21,"SMA75":sma75}
# NY clock
ny=t.dt.tz_convert("America/New_York")
sh=ny+pd.Timedelta(hours=7)        # shifted so NY17:00 -> midnight (wall clock shift)
shl=sh.dt.tz_localize(None)
dkey=shl.dt.normalize()
wd=dkey.dt.weekday
# Fri17+ (shifted Saturday) and Sunday before 17 (shifted Sunday) -> Monday
dkey=dkey+pd.to_timedelta(np.where(wd==5,2,np.where(wd==6,1,0)),unit="D")
h4key=dkey.astype(str)+"_"+(shl.dt.hour//4).astype(str)
h4key=np.where(wd.isin([5,6]),dkey.astype(str)+"_0",h4key)
close_t=ts+3600
def htf(key):
    g=pd.DataFrame({"k":key,"c":c,"ct":close_t,"i":np.arange(n)}).groupby("k",sort=False).agg(c=("c","last"),last=("i","last"),cnt=("i","size"))
    return g
H4=htf(h4key); D1=htf(dkey.values)
# a HTF bar is "completed as of close of k" if its last H1 bar index <=k AND the next H1 bar (k+1) is in a different bucket,
# i.e. last==k  -> available at k; conservatively approximated: completed if last<=k
def asof(G):
    last=G["last"].values
    idx=np.searchsorted(last,np.arange(n),side="right")-1   # last completed bucket index
    return idx
h4sma=pd.Series(H4.c.values).rolling(20).mean().values
d1sma=pd.Series(D1.c.values).rolling(20).mean().values
i4=asof(H4); i1=asof(D1)
h4slope=np.where(i4>=5,h4sma[np.maximum(i4,0)]-h4sma[np.maximum(i4-5,0)],np.nan)
d1diff=np.where(i1>=0,D1.c.values[np.maximum(i1,0)]-d1sma[np.maximum(i1,0)],np.nan)
slope75=np.r_[np.full(10,np.nan),sma75[10:]-sma75[:-10]]
def filt(f,s):
    if f=="F0": return np.ones(n,bool)
    with np.errstate(invalid="ignore"):
        f1=(s*(c-sma75)>0)&(s*(sma20-sma75)>0)&(s*slope75>0)
        if f=="F1": return f1
        return f1&(s*h4slope>0)&(s*d1diff>0)
def trig(kind,ma,s):
    m=MA[ma]; near=l if s==1 else h
    d=s*(near-m)-0.1*atr          # >0 separated ; <=0 touch
    sep=pd.Series((d>0).astype(float)).rolling(5).sum().shift(1).values==5
    out=(d<=0)&sep
    if kind=="P_REJECT": out=out&(s*(c-m)>0)&(s*(c-o)>0)
    return out
# week structure (NY): week start Sunday 17:00, Friday cutoff 16:55
wk=(dkey - pd.to_timedelta(dkey.dt.weekday,unit="D")).values   # monday of the trading week (shifted)
nyh=ny.dt.hour.values; nywd=ny.dt.weekday.values
# hours since week start: shifted clock, Monday 00:00 shifted = Sunday 17:00 NY
hrs_from_ws=((shl-pd.to_datetime(wk)).dt.total_seconds()/3600).values
# friday 17:00 NY = shifted Saturday 00:00 = 120h
def spread_pips(i):
    hh=nyh[i]; w=nywd[i]
    if hh in ROLL or (w==6 and 17<=hh<19): return 2.5   # H1 opens at :00, window 16:55-18:05 -> 17:00 bar
    uh=t.dt.hour.values[i]
    return 0.6 if 7<=uh<20 else 1.0
ROLL=(17,18) if (len(sys.argv)<3) else (17,)
SP=np.array([spread_pips(i) for i in range(n)])*PIP
ROLL=(17,18) if (len(sys.argv)<3) else (17,)
SE=0.2*PIP; SS=0.5*PIP
elig=np.zeros(n,bool)
for k in range(1,n-1):
    e=k+1
    elig[k]=(hrs_from_ws[e]>=2) and (hrs_from_ws[e]<118) and (ts[e]-ts[k]==3600) and not np.isnan(atr[k])
def sim(k,s,ex):
    e=k+1
    entry=o[e]+SP[e]+SE if s==1 else o[e]-SE
    if ex in("X20","X30"):
        d=(20 if ex=="X20" else 30)*PIP; stop=entry-s*d; tgt=entry+s*d; rr=1; risk=d
    else:
        stop=min(l[k],l[k-1])-0.5*atr[k] if s==1 else max(h[k],h[k-1])+0.5*atr[k]
        if s*(o[e]-stop)<=0: return None
        risk=s*(entry-stop); rr=1 if ex=="XS1" else 2; tgt=entry+s*rr*risk
    for i in range(e,n):
        ad=0 if s==1 else SP[i]
        O,Hh,L,C=o[i]+ad,h[i]+ad,l[i]+ad,c[i]+ad
        if i>e and wk[i]!=wk[e]: px,why=O,"WK";break
        if i>e and s*(O-stop)<=0: px,why=O-s*SS,"GAP";break
        if (L<=stop if s==1 else Hh>=stop): px,why=stop-s*SS,"STOP";break
        if (Hh>=tgt if s==1 else L<=tgt): px,why=tgt,"TGT";break
        if hrs_from_ws[i]+1>=120: px,why=C,"FRI";break
        if i-e+1>=48: px,why=C,"TIME";break
        if i+1<n and wk[i+1]!=wk[e]: px,why=C,"FRI";break
    else: return None
    pips=s*(px-entry)/PIP; rp=risk/PIP
    return pips/rp,pips,(rp+.5)/(rr*rp+rp+.5),why,i
cache={}
def get(k,s,ex):
    key=(k,s,ex)
    if key not in cache: cache[key]=sim(k,s,ex)
    return cache[key]
def cell(maskf,ex):
    out=[]
    for s in(1,-1):
        for k in np.flatnonzero(maskf(s)&elig):
            r=get(int(k),s,ex)
            if r: out.append((int(k),s)+r)
    return out
def summ(tr):
    if not tr: return "n=0"
    R=np.array([x[2] for x in tr]);P=np.array([x[3] for x in tr]);be=np.mean([x[4] for x in tr])
    return f"n={len(tr)} win={np.mean(P>0):.3f} be={be:.3f} R={R.mean():+.3f} pips={P.mean():+.2f} worst={R.min():.2f}"
res={}
EX=["X20","X30","XS1","XS2"]
if __name__=="__main__":
    for kind in("P_TOUCH","P_REJECT"):
      for ma in MA:
        for f in("F0","F1","F2"):
            for ex in EX:
                tr=cell(lambda s:trig(kind,ma,s)&filt(f,s),ex)
                res[f"{kind}|{ma}|{f}|{ex}"]=tr
                if ma=="SMA20": print(kind,ma,f,ex,summ(tr))
                if f!="F0":
                    ct=cell(lambda s:trig(kind,ma,s)&filt(f,-s),ex); res[f"C|{kind}|{ma}|{f}|{ex}"]=ct
                    if ma=="SMA20": print("   counter",summ(ct))
    for f in("F0","F1","F2"):
        for ex in EX:
            tr=cell(lambda s:filt(f,s),ex); res[f"E|{f}|{ex}"]=tr; print("every",f,ex,summ(tr))
    import pickle; pickle.dump(dict(res=res,month=t.dt.strftime("%Y-%m").values,ts=ts),open(f"res_{ATR_MODE}.pkl","wb"))
