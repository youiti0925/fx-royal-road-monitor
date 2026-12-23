import json, time
from multiprocessing import Pool
import numpy as np
from common import *

T0=time.time()
b = load(); n=len(b)
ny = [clock.local_dt(int(t), clock.NY) for t in b.t]
bucket = np.array([d.weekday()*24+d.hour for d in ny])
prev = np.r_[b.o[0], b.c[:-1]]
shape = np.log(np.stack([b.o,b.h,b.l,b.c],1)/prev[:,None])   # each bar relative to previous close
groups = [np.flatnonzero(bucket==g) for g in np.unique(bucket)]
NSUR=200; SEED0=20261223
LAGS=120

def surrogate(seed, mode):
    rng=np.random.default_rng(SEED0+seed+(0 if mode=="bucket" else 100000))
    perm=np.arange(n)
    if mode=="bucket":
        for g in groups: perm[g]=rng.permutation(g)
    else:
        perm=rng.permutation(n)
    s=shape[perm]
    c=b.o[0]*np.exp(np.cumsum(s[:,3])); p=np.r_[b.o[0],c[:-1]]
    o,h,l=(p*np.exp(s[:,i]) for i in (0,1,2))
    h=np.maximum.reduce([h,o,c]); l=np.minimum.reduce([l,o,c])
    return B._make("H1",b.t,b.t_close,o,h,l,c,b.n_src)

def acf(x):
    x=x-x.mean(); d=(x*x).sum()
    return np.array([(x[k:]*x[:-k]).sum()/d for k in range(1,LAGS+1)])

def pgram(x):
    x=x-x.mean(); P=np.abs(np.fft.rfft(x))**2/(x*x).sum()
    return P[1:]

HBINS=[1,3,6,10,15,20,30,45,70,100,150,250,100000]
def stats(x):
    x=np.asarray(x,float)
    if len(x)<2: return dict(n=len(x),median=np.nan,q25=np.nan,q75=np.nan,cv=np.nan,mean=np.nan)
    return dict(n=len(x),median=float(np.median(x)),q25=float(np.percentile(x,25)),q75=float(np.percentile(x,75)),
                cv=float(x.std(ddof=1)/x.mean()),mean=float(x.mean()))

def zig(bb):
    ws=W.compute_waves(bb,PIP,W.C1_WAVE_PARAMS)
    out={}
    for j,name in enumerate(W.WAVE_LEVELS):
        piv=ws.by_level[j]
        legs=[g for k,g in enumerate(ws.legs[j]) if not (piv[k].warmup or piv[k+1].warmup)]
        dur=[g.bars for g in legs]; size=[abs(g.p1-g.p0)/PIP for g in legs]
        out[name]=dict(dur=stats(dur),size=stats(size),
                       hist=(np.histogram(dur,bins=HBINS)[0]/max(len(dur),1)).tolist())
    return out

def rhythm(bb):
    c,h,l=bb.c,bb.h,bb.l
    a=atr14(bb); m20=sma(c,20); m75=sma(c,75)
    slope=np.r_[np.full(10,np.nan), m75[10:]-m75[:-10]]
    res={}
    intervals=[]; dres=[]; dfail=[]; nres=nfail=nopen=0; dist_new=[]; dist_75=[]
    for side in (1,-1):
        with np.errstate(invalid="ignore"):
            trend=(side*(c-m75)>0)&(side*(m20-m75)>0)&(side*slope>0)
            near=l if side==1 else h
            sep=side*(near-m20) > 0.1*a
            touch=side*(near-m20) <= 0.1*a
            wrong=side*(c-m75)<0
        ev=[k for k in range(5,len(c)) if trend[k] and touch[k] and sep[k-5:k].all()]
        for x,y in zip(ev,ev[1:]):
            if not wrong[x:y+1].any(): intervals.append(y-x)
        for k in ev:
            s=k-1
            while s>0 and sep[s-1]: s-=1
            ext = h[s:k].max() if side==1 else l[s:k].min()
            worst = l[k] if side==1 else h[k]
            out=None
            for i in range(k,len(c)):
                worst = min(worst,l[i]) if side==1 else max(worst,h[i])
                new = (h[i]>ext) if side==1 else (l[i]<ext)
                if i==k: new=False   # touch bar: order inside the bar unknown
                if wrong[i]: out="fail"; break
                if new: out="res"; break
            if out is None: nopen+=1; continue
            depth=side*(ext-worst)/a[k]
            if out=="res": nres+=1; dres.append(depth)
            else: nfail+=1; dfail.append(depth)
            dist_new.append(side*(ext-c[k])/a[k]); dist_75.append(side*(c[k]-m75[k])/a[k])
    tot=nres+nfail
    return dict(interval=stats(intervals), depth_res=stats(dres), depth_fail=stats(dfail),
                depth_all=stats(dres+dfail), n=tot, nopen=nopen, frac=nres/tot if tot else np.nan,
                dist_new=float(np.median(dist_new)), dist_75=float(np.median(dist_75)))

def analyse(bb):
    r=np.diff(np.log(bb.c))
    return dict(zig=zig(bb), rhythm=rhythm(bb), acf_r=acf(r), acf_a=acf(np.abs(r)),
                pg_r=pgram(r), pg_a=pgram(np.abs(r)))

def job(a):
    return analyse(surrogate(*a))

if __name__=="__main__":
    real=analyse(b)
    with Pool() as p:
        sur=p.map(job,[(i,"bucket") for i in range(NSUR)])
        full=p.map(job,[(i,"full") for i in range(NSUR)])
    band=lambda v: (float(np.mean(v)), float(np.percentile(v,2.5)), float(np.percentile(v,97.5)))
    res=dict(n_bars=n, first=str(ny[0]), t_first=int(b.t[0]), t_last=int(b.t[-1]), zig={}, rhythm={}, spec={})
    for lv in W.WAVE_LEVELS:
        res["zig"][lv]={}
        for q in ("dur","size"):
            res["zig"][lv][q]={k:dict(real=real["zig"][lv][q][k], sur=band([s["zig"][lv][q][k] for s in sur])) for k in ("n","median","q25","q75","cv","mean")}
        H=np.array([s["zig"][lv]["hist"] for s in sur])
        res["zig"][lv]["hist"]=[(real["zig"][lv]["hist"][i],)+band(H[:,i]) for i in range(H.shape[1])]
    for k,v in real["rhythm"].items():
        if isinstance(v,dict):
            res["rhythm"][k]={kk:dict(real=v[kk],sur=band([s["rhythm"][k][kk] for s in sur])) for kk in v}
        else:
            res["rhythm"][k]=dict(real=v,sur=band([s["rhythm"][k] for s in sur]))
    nf=len(real["pg_r"]); period=(len(b)-1)/np.arange(1,nf+1)
    for key in ("acf_r","acf_a","pg_r","pg_a"):
        for name,S in (("bucket",sur),("full",full)):
            M=np.array([s[key] for s in S]); x=real[key]
            mu=M.mean(0); sd=M.std(0,ddof=1)
            sel=np.ones(len(x),bool)
            if key.startswith("pg"): sel=(period>=2)&(period<=500)
            z=(x-mu)/sd
            zs=(M-mu)/sd
            if key.startswith("acf"):
                lo,hi=np.percentile(M,[2.5,97.5],0); out=(x<lo)|(x>hi)
                gthr=float(np.percentile(np.abs(zs[:,sel]).max(1),95)); g=sel&(np.abs(z)>gthr)
                axis=np.arange(1,LAGS+1)
            else:  # one sided for spectrum
                hi=np.percentile(M,97.5,0); out=(x>hi)&sel
                ratio=x/mu; gthr=float(np.percentile((M/mu)[:,sel].max(1),95)); g=sel&(ratio>gthr)
                axis=period
            res["spec"][f"{key}|{name}"]=dict(
                n_tested=int(sel.sum()), n_point=int((out&sel).sum()),
                point=[(float(axis[i]),float(x[i]),float(mu[i]),float(z[i])) for i in np.flatnonzero(out&sel)],
                n_global=int(g.sum()), glob=[(float(axis[i]),float(x[i]),float(mu[i]),float(z[i])) for i in np.flatnonzero(g)])
    r=np.diff(np.log(b.c))
    res["acf_values"]={k:{l:(float(real[k][l-1]), float(np.mean([s[k][l-1] for s in sur])), float(np.mean([s[k][l-1] for s in full]))) for l in (1,2,3,6,12,24,48,72,96,120)} for k in ("acf_r","acf_a")}
    json.dump(res,open(OUT/"part_a.json","w"),indent=1)
    print("done",n,time.time()-T0)
