"""Descriptive: which blocks of grounds the model used on years it had not seen (2018-23). Not a selection step.
usage: imp.py S10|S07"""
import sys, json, numpy as np, lightgbm as lgb
A='../trackA/out/cache/'; sh=sys.argv[1]; q={'S10':0,'S07':2}[sh]
M=np.load(A+'meta.npz'); t=M['t']; assert t.max()<np.datetime64('2024-01-01','m').astype(np.int64)
X=np.load(A+'X.npy',mmap_mode='r'); J=json.load(open(A+'cols.json')); B=np.array(J['blocks']); BL=list(dict.fromkeys(B))
y=(M['pips'][:,q]-.3>0).astype(float); ex=M['exit'][:,q]; pr=M['pair']; sd=M['side']; net=M['pips'][:,q]-.3
Y=t.astype('datetime64[m]').astype('datetime64[Y]').astype(int)+1970
def auc(y,p):
    o=np.argsort(p,kind='stable'); r=np.empty(len(p)); r[o]=np.arange(1,len(p)+1); u,i,c=np.unique(p,return_inverse=True,return_counts=True); r=(np.bincount(i,r)/c)[i]; n=y.sum(); return (r[y>0].sum()-n*(n+1)/2)/(n*(len(y)-n))
trees=json.load(open(A+f'pred/GBM_{sh}_real.json'))['folds']
par=dict(objective='binary',learning_rate=.03,num_leaves=15,min_data_in_leaf=2000,feature_fraction=.5,bagging_fraction=.5,bagging_freq=1,lambda_l2=50.,deterministic=True,force_row_wise=True,seed=20261223,num_threads=1,verbosity=-1)
def wt(ix):
    w=np.zeros(len(ix)); k=pr[ix]*2+(sd[ix]>0)
    for g in np.unique(k):
        m=np.flatnonzero(k==g); a,b=t[ix[m]]+1,ex[ix[m]]; w[m]=1/np.maximum(np.searchsorted(np.sort(a),b,'right')-np.searchsorted(np.sort(b),a),1)
    return w
rng=np.random.default_rng(1); drop={b:[] for b in BL}; gain={b:0. for b in BL}; base=[]; chk=np.load(A+f'pred/GBM_{sh}_real.npz')
for K in range(2018,2024):
    cut=np.busday_offset(f'{K}-01-01',-5,roll='forward').astype('datetime64[m]').astype(int); tr=np.flatnonzero(t+545<cut); te=np.flatnonzero(Y==K); n=trees[str(K)]['hp']
    m=lgb.train(par,lgb.Dataset(np.asarray(X[tr]),y[tr],weight=wt(tr)),300); Z=np.asarray(X[te]); p=m.predict(Z,num_iteration=n); a0=auc(y[te],p); base.append(a0)
    pt=chk['p'][Y[chk['rows']]==K]; print(K,'trees',n,'AUC %.4f'%a0,'rank corr with stored prediction %.4f'%np.corrcoef(np.argsort(np.argsort(p)),np.argsort(np.argsort(pt)))[0,1],flush=True)
    g=m.feature_importance('gain',iteration=n)
    for b in BL:
        c=np.flatnonzero(B==b); gain[b]+=g[c].sum()/g.sum()/6; d=[]
        for _ in range(3):
            S=Z.copy(); S[:,c]=Z[rng.permutation(len(te))][:,c]; d.append(a0-auc(y[te],m.predict(S,num_iteration=n)))
        drop[b].append(np.mean(d))
print(sh,'mean yearly AUC %.4f'%np.mean(base)); print('block  n_features  share_of_gain%  AUC drop x10000 mean, years with drop>0, by year')
for b in sorted(BL,key=lambda b:-np.mean(drop[b])): print(f'{b:8s} {int((B==b).sum()):3d} {100*gain[b]:6.1f} {1e4*np.mean(drop[b]):+7.1f}  {sum(x>0 for x in drop[b])}/6 ',[round(1e4*x) for x in drop[b]])
