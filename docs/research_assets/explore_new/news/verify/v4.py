import numpy as np, pandas as pd, time
from v import *
d=load(); m=prep(d); ev=events(); idx={int(x):i for i,x in enumerate(m.ts)}
E=pd.read_pickle("E.pkl"); trades=pd.read_pickle("trades.pkl")
months=sorted(set(m.month)); MI={x:i for i,x in enumerate(months)}; SUB=np.array([0 if x<="2024-08" else 1 if x<="2025-01" else 2 for x in months])
evbars={idx[int(x.timestamp())] for x in ev.bar if int(x.timestamp()) in idx}
pool={}
for k in range(1,m.n-1):
    if k in evbars or not eligible(m,k): continue
    for s in (1,-1):
        for ex in EXITS:
            y=sim(m,k,s,ex); pool.setdefault((ex,s,y["hour"]),[]).append((y["R"],y["pips"],MI[y["month"]]))
pool={k:np.array(v) for k,v in pool.items()}
rng=np.random.default_rng(5); NS=1000; NB=1000
W=np.stack([np.bincount(rng.integers(0,16,16),minlength=16) for _ in range(NB)]).astype(float)
ea=eb=e3=0
for key,t in trades.items():
    X=np.stack([pool[(key[3],x.s,x.hour)][rng.integers(0,len(pool[(key[3],x.s,x.hour)]),NS)] for x in t.itertuples()],1)
    R,P,M=X[:,:,0],X[:,:,1],X[:,:,2].astype(int)
    S=np.zeros((NS,16)); C=np.zeros((NS,16)); r=np.repeat(np.arange(NS),R.shape[1])
    np.add.at(S,(r,M.ravel()),R.ravel()); np.add.at(C,(r,M.ravel()),1)
    den=C@W.T; q=np.where(den>0,(S@W.T)/np.where(den>0,den,1),np.nan); lo,hi=np.nanpercentile(q,[2.5,97.5],axis=1)
    ea+=(lo>0).mean(); eb+=(hi<0).mean()
    a=np.ones(NS,bool)
    for j in range(3):
        mm=SUB[M]==j; a&=(mm.sum(1)>0)&((P*mm).sum(1)>0)
    e3+=a.mean()
print("expected by chance: CI above",round(ea,2),"CI below",round(eb,2),"all3",round(e3,2))
