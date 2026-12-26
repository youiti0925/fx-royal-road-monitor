"""Independent walk-forward for GBM S10 / S15 (own purge, weights, calibration, selection, trading; shares only X.npy and meta.npz).
usage: a_wf.py S10|S15 SEED"""
import sys, json, numpy as np, pandas as pd, lightgbm as lgb
from scipy.optimize import minimize
A='../trackA/out/cache/'; shape,seed=sys.argv[1],int(sys.argv[2]); q={'S10':0,'S15':1}[shape]; T={'S10':1.,'S15':1.5}[shape]
M=dict(np.load(A+'meta.npz')); X=np.load(A+'X.npy',mmap_mode='r'); t=M['t']; ts=pd.to_datetime(t*60,unit='s'); Y=ts.year.values
g=M['pips'][:,q]; U=M['U']; ex=M['exit'][:,q]; y=(g>.3).astype(float); PR=['USDJPY','EURUSD','GBPUSD','AUDUSD','EURJPY','GBPJPY','AUDJPY']
def wts(ix):
    w=np.zeros(len(ix)); df=pd.DataFrame(dict(p=M['pair'][ix],s=M['side'][ix]))
    for _,k in df.groupby(['p','s']).indices.items():
        a=t[ix[k]]+1; b=ex[ix[k]]; sa,sb=np.sort(a),np.sort(b)
        w[k]=1/np.maximum(np.searchsorted(sa,b,'right')-np.searchsorted(sb,a,'left'),1)
    return w
P={}; te={}
for K in range(2016,2024):
    s=np.busday_offset(f'{K}-01-01',-5,roll='forward').astype('datetime64[m]').astype(int)
    tr=np.flatnonzero(t+545<s); te[K]=np.flatnonzero(Y==K); assert ex[tr].max()<s and Y[tr].max()<K
    b=lgb.train(dict(objective='binary',learning_rate=.03,num_leaves=15,min_data_in_leaf=2000,feature_fraction=.5,bagging_fraction=.5,bagging_freq=1,lambda_l2=50.,deterministic=True,force_row_wise=True,seed=seed,num_threads=1,verbosity=-1),lgb.Dataset(np.asarray(X[tr]),y[tr],weight=wts(tr)),300)
    A_=np.asarray(X[te[K]]); P[K]=[b.predict(A_,num_iteration=n) for n in (100,300)]
L=lambda p:np.log(p/(1-p)); S=lambda z:1/(1+np.exp(-z))
def sim(ix,e,cut):
    k=np.flatnonzero(e>=cut); k=k[np.lexsort((-e[k],t[ix[k]]))]; op=[]; out=[]
    for i in k:
        r=ix[i]; op=[o for o in op if o[3]>=t[r]]; pn=PR[M['pair'][r]]; s=int(M['side'][r]); B,Q=(pn[:3],s),(pn[3:],-s)
        if len(op)>=3 or any(o[2]==pn for o in op): continue
        if any(sum(c in o[:2] for o in op)>=2 for c in (B,Q)): continue
        op.append((B,Q,pn,ex[r])); out.append(r)
    return np.array(out,int)
def dt(v,d):
    s=pd.Series(v-v.mean()).groupby(d).sum(); G=len(s); return v.mean()/(np.sqrt((s**2).sum()*G/(G-1))/len(v))
tot=[]; t5=[]; ch={}
for K in range(2018,2024):
    ix=np.r_[te[K-2],te[K-1]]; w=wts(ix); pin=[np.r_[P[K-2][h],P[K-1][h]] for h in (0,1)]
    ll=[-(w*(y[ix]*np.log(p)+(1-y[ix])*np.log(1-p))).sum()/w.sum() for p in pin]; h=int(np.argmin(ll)); z=L(pin[h])
    f=lambda b:(-(w*(y[ix]*(b[0]*z+b[1])-np.logaddexp(0,b[0]*z+b[1]))).sum()/w.sum())
    b=minimize(f,[1,0],method='Nelder-Mead',options=dict(xatol=1e-7,fatol=1e-13,maxiter=4000)).x
    be=(1+.8/U)/(1+T); e=S(b[0]*z+b[1])-be[ix]; eT=S(b[0]*L(P[K][h])+b[1])-be[te[K]]; best=None
    for fr in (.1,.05,.02,.01,.005):
        c=np.quantile(e,1-fr); tk=[sim(ix[Y[ix]==k],e[Y[ix]==k],c) for k in (K-2,K-1)]; a=np.concatenate(tk); v=(g[a]-.8)/U[a]
        if fr==.05: t5.append(sim(te[K],eT,c))
        if min(map(len,tk))>=100 and v.mean()>0:
            s=dt(v,t[a]//1440)
            if best is None or s>best[0]: best=(s,fr,c)
    ch[K]=best and best[1]
    if best: tot.append(sim(te[K],eT,best[2]))
def rep(n,a):
    if not len(a): print(n,'no trades'); return
    v=g[a]-.3; W=v>0; tm=[dt(u,k) for u in (v,v/U[a]) for k in (t[a]//1440,(t[a]//1440+3)//7)]
    print(f'{shape} seed {seed} {n}: n {len(a)} win {100*W.mean():.1f} BE {100*-v[~W].mean()/(v[W].mean()-v[~W].mean()):.1f} net {v.mean():+.2f}/{v.mean()-.5:+.2f} R {(v/U[a]).mean():+.3f} t {min(tm):+.2f} years {({int(k):(int((Y[a]==k).sum()),round(float(v[Y[a]==k].mean()),2)) for k in np.unique(Y[a])})}')
a=np.concatenate(tot) if tot else np.zeros(0,int); rep('selected',a); rep('top5',np.concatenate(t5)); print(' cuts',ch)
if seed==20261223:
    z=np.load(A+f'pred/GBM_{shape}_real.npz')['traded']; print(' same trades as trackA:',len(np.intersect1d(a,z)),'of',len(z))
