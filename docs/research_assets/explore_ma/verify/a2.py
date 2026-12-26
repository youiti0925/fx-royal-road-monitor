# alternative nulls that keep volatility clustering: (i) random sign flip per bar, (ii) shuffle whole trading days
import numpy as np, pandas as pd, re
src=open("a.py").read().split("real=analyse(o,h,l,c)")[0]
exec(src)
real=analyse(o,h,l,c)
rng=np.random.default_rng(99)
day=((ny+pd.Timedelta(hours=7)).dt.strftime("%Y-%m-%d")).values
def build(s):
    cc=o[0]*np.exp(np.cumsum(s[:,3])); p=np.r_[o[0],cc[:-1]]
    return [p*np.exp(s[:,i]) for i in(0,1,2)]+[cc]
for name in("signflip","signflip_by_day"):
    S=[]
    for it in range(200):
        if name=="signflip": sg=rng.choice([-1,1],n)
        else:
            u=pd.factorize(day)[0]; sg=rng.choice([-1,1],u.max()+1)[u]
        s=shape*sg[:,None]; s=np.where(sg[:,None]<0,s[:,[0,2,1,3]],s)
        oo,hh,ll,cc=build(s); S.append(analyse(oo,hh,ll,cc))
    print(name)
    for k in("zcv1.5","zcv3","zcv6","t_med","t_cv","t_res","t_n"):
        v=np.array([x[k] for x in S]); print(f"  {k}: real {real[k]:.3f} null mean {v.mean():.3f} band {np.percentile(v,2.5):.3f}..{np.percentile(v,97.5):.3f}")
    for k in("acf_r",):
        M=np.array([x[k] for x in S]); lo,hi=np.percentile(M,[2.5,97.5],0); out=(real[k]<lo)|(real[k]>hi)
        mu=M.mean(0);sd=M.std(0,ddof=1); thr=np.percentile(np.abs((M-mu)/sd).max(1),95); g=np.abs((real[k]-mu)/sd)>thr
        print("  return ACF pointwise outside:",out.sum(),"of 120; global:",(np.flatnonzero(g)+1).tolist())
    M=np.array([x["pg_r"] for x in S]); mu=M.mean(0); thr=np.percentile((M/mu)[:,sel].max(1),95) if 'sel' in dir() else None
per=(n-1)/np.arange(1,len(real["pg_r"])+1)
