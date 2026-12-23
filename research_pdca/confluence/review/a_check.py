"""Independent recomputation of Track A trades and a sample of features from raw data."""
import json, numpy as np, pandas as pd, rawload as R
A='../trackA/out/cache/'
M=dict(np.load(A+'meta.npz')); names=json.load(open(A+'cols.json'))['names']; X=np.load(A+'X.npy',mmap_mode='r')
RAW={p:R.load(p) for p in R.P}
tt=pd.to_datetime(M['t']*60,unit='s')
print('duplicate (time,pair,side) rows in meta:',int(pd.DataFrame(dict(t=M['t'],p=M['pair'],s=M['side'])).duplicated().sum()),'of',len(M['t']))
# loader equality
for p in R.P:
    c=pd.read_parquet(A+f'm1_{p}.parquet'); r=RAW[p]
    eq=len(c)==len(r) and np.array_equal(c.t.values*60,r.index.values.astype('datetime64[s]').astype(np.int64)) and np.allclose(c[['bo','bh','bl','bc','ao','ah','al','ac']],r[['bo','bh','bl','bc','ao','ah','al','ac']],atol=1e-9)
    print('loader',p,len(c),len(r),'equal' if eq else 'DIFFERENT')
D={}
for p,r in RAW.items():
    day=r.k.dt.floor('D'); g=r.groupby(day.values)
    d=pd.DataFrame(dict(h=g.bh.max(),l=g.bl.min(),c=g.bc.last(),n=g.size())); d=d[d.n>=720]
    pc=d.c.shift().fillna(d.c.iloc[0]); tr=np.maximum(d.h,pc)-np.minimum(d.l,pc)
    v=tr.values; a=np.full(len(v),np.nan); e=v[0]
    for i in range(1,len(v)):
        e+= (v[i]-e)/14
        if i>=13: a[i]=e
    d['atr']=a; D[p]=d
def nyk(ts): return (ts.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None)+pd.Timedelta(hours=7))
def unit(p,ts):
    d=D[p]; i=d.index.searchsorted(nyk(ts).normalize(),'left')-1   # last completed trading day
    return .25*d.atr.iloc[i]
def trade(p,ts,side,tg,late=0):
    r=RAW[p]; idx=r.index; pip=.01 if 'JPY' in p else .0001
    i=idx.searchsorted(ts+pd.Timedelta(minutes=1+late)); e=idx[i]; U=unit(p,ts)
    ent=r.ao.iloc[i] if side>0 else r.bo.iloc[i]
    end=min(e+pd.Timedelta(hours=8),pd.Timestamp(f'{ts.date()} 16:30',tz='America/New_York').tz_convert('UTC').tz_localize(None))
    j=idx.searchsorted(end); s='b' if side>0 else 'a'
    o,h,l,c=(r[s+k].values[i:j] for k in 'ohlc'); S=ent-side*U; T=ent+side*tg*U
    hs=np.flatnonzero(l<=S if side>0 else h>=S); ht=np.flatnonzero(h>=T if side>0 else l<=T)
    a=hs[0] if len(hs) else 10**9; b=ht[0] if len(ht) else 10**9
    if a<=b and a<10**9: px=(min if side>0 else max)(S,o[a]); x=idx[i+a]
    elif b<10**9: px=T; x=idx[i+b]
    elif j<len(idx) and idx[j]-end<=pd.Timedelta(hours=1): px=r[s+'o'].values[j]; x=idx[j]
    else: px=c[-1]; x=idx[j-1]
    return side*(px-ent)/pip,U/pip,x
def cl(v,g):
    s=pd.Series(v-v.mean()).groupby(np.asarray(g)).sum(); G=len(s); return v.mean()/(np.sqrt((s**2).sum()*G/(G-1))/len(v))
CC={'USD','EUR','GBP','AUD','JPY'}
for tag,q,tg in (('GBM_S10_real',0,1.),('GBM_S15_real',1,1.5),('LOG_S10_real',0,1.),('GBM_S15_time',1,1.5),('LOG_S15_time',1,1.5)):
    z=np.load(A+f'pred/{tag}.npz'); ids=z['traded']; rec=[]
    for r in ids:
        p=R.P[M['pair'][r]]; s=int(M['side'][r]); g,U,x=trade(p,tt[r],s,tg); g1=trade(p,tt[r],s,tg,1)[0]
        rec.append((tt[r],p,s,g,U,x,g1))
    T=pd.DataFrame(rec,columns='t p s g U x g1'.split())
    bad=int((abs(T.g-M['pips'][ids,q])>1e-6).sum()); badU=int((abs(T.U-M['U'][ids])>1e-6).sum()); badx=int((T.x.values.astype('datetime64[m]').astype(np.int64)!=M['exit'][ids,q]).sum())
    dup=int(T.duplicated(['t','p']).sum()); viol=0
    for i,a in T.iterrows():
        o=T[(T.t<=a.t)&(T.x>=a.t)]; viol+=len(o)>3 or o.p.duplicated().any()
        ex={}
        for _,b in o.iterrows():
            ex.setdefault((b.p[:3],b.s),[]).append(1); ex.setdefault((b.p[3:],-b.s),[]).append(1)
        viol+=any(len(v)>2 for v in ex.values())
    print(f'\n{tag}: n {len(T)} mismatches pips {bad} U {badU} exit {badx}; same pair-slot twice {dup}; position-limit violations {viol}')
    n=T.g-.3; W=n>0; day=T.t.dt.normalize(); wk=T.t.dt.to_period('W')
    print(f' win {100*W.mean():.1f} BE {100*(-n[~W].mean())/(n[W].mean()-n[~W].mean()):.1f} net {n.mean():+.2f}/{n.mean()-.5:+.2f}/{n.mean()-1.2:+.2f} R {(n/T.U).mean():+.3f} t day {cl(n.values,day.values):+.2f} week {cl(n.values,wk.astype(str).values):+.2f} | R t {cl((n/T.U).values,day.values):+.2f}/{cl((n/T.U).values,wk.astype(str).values):+.2f} late {(T.g1-.3).mean():+.2f}')
    print(' years',{int(y):(len(v),round(v.mean(),2)) for y,v in n.groupby(T.t.dt.year)})
    # overlap across pairs: same currency exposure open together
    ov=sum(((T.t<a.t)&(T.x>=a.t)).any() or ((T.t==a.t).sum()>1) for _,a in T.iterrows())
    print(f' trades overlapping another open trade: {100*ov/len(T):.0f}%; trading days {day.nunique()}, weeks {wk.nunique()}')
# feature sample from data strictly before the decision time
rng=np.random.default_rng(7); sel=rng.choice(np.flatnonzero(M['t']>np.datetime64('2016-06-01','m').astype(np.int64)),700,replace=False)
err={}
def cmp(k,r,v):
    f=float(X[r,names.index(k)]); v=np.clip(v,-10,10) if not k.endswith('_rsi') else v
    ok=(np.isnan(f) and np.isnan(v)) or abs(f-v)<2e-3*max(1,abs(v)); e=err.setdefault(k,[0,0]); e[0]+=1; e[1]+=not ok
def rs(x,n):
    d=np.diff(x,prepend=x[0]); u=pd.Series(d.clip(0)).ewm(alpha=1/14,adjust=False).mean().iloc[-1]; w=pd.Series((-d).clip(0)).ewm(alpha=1/14,adjust=False).mean().iloc[-1]; return 100*u/(u+w)
for r in sel:
    p=R.P[M['pair'][r]]; s=int(M['side'][r]); ts=tt[r]; raw=RAW[p]; h=raw.iloc[max(0,raw.index.searchsorted(ts)-60*24*40):raw.index.searchsorted(ts)]
    U=unit(p,ts); px=h.bc.iloc[-1]; mid=(h.bc+h.ac)/2; pip=.01 if 'JPY' in p else .0001
    for nm,m in (('1h',60),('4h',240),('8h',480),('15m',15)):
        cmp('ret_'+nm,r,s*(mid.iloc[-1]-mid[:ts-pd.Timedelta(minutes=m+1)].iloc[-1])/U/np.sqrt(m/1440))
    cmp('spread_u',r,(h.ac-h.bc)[ts-pd.Timedelta(minutes=15):].median()/U)
    d=D[p]; i=d.index.searchsorted(nyk(ts).normalize())-1
    a,b=(d.h.iloc[i]-px)/U,(px-d.l.iloc[i])/U
    cmp('pd_ext_ahead',r,a if s>0 else b); cmp('pd_close',r,s*(px-d.c.iloc[i])/U)
    cmp('D1_sma100',r,s*(px-d.c.iloc[i-99:i+1].mean())/d.atr.iloc[i]); cmp('D1_rsi',r,s*(rs(d.c.values[:i+1],14)-50))
    g=h.groupby(h.index.floor('h')); hb=pd.DataFrame(dict(o=g.bo.first(),h=g.bh.max(),l=g.bl.min(),c=g.bc.last())); hb=hb[hb.index+pd.Timedelta(hours=1)<=ts]
    q=hb.iloc[-1]; rg=q.h-q.l
    if rg>0: cmp('H1_body',r,s*(q.c-q.o)/rg); cmp('H1_cloc',r,s*((q.c-q.l)/rg-.5))
    cmp('H1_rsi',r,s*(rs(hb.c.values,14)-50)); w=hb.c.iloc[-20:]; cmp('H1_bbz',r,s*(w.iloc[-1]-w.mean())/w.std(ddof=0))
    t0=h[h.k>=h.k.iloc[-1].normalize()]
    if nyk(ts-pd.Timedelta(minutes=1)).normalize()==h.k.iloc[-1].normalize(): cmp('today_open',r,s*(px-t0.bo.iloc[0])/U)
    asi=h[ts.normalize():min(ts,ts.normalize()+pd.Timedelta(hours=7))-pd.Timedelta(minutes=1)]
    if len(asi): cmp('asia_width',r,(asi.bh.max()-asi.bl.min())/(4*U)); cmp('asia_ext_ahead',r,(asi.bh.max()-px)/U if s>0 else (px-asi.bl.min())/U)
print('\nfeature sample (checked, different):',err)
