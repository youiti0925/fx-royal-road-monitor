"""後ろを乱数にして、同じ一覧になるか(自分で選んだ8件)。"""
from my import *
sys.path.insert(0,'../code'); import scan as S, data as D
from concurrent.futures import ProcessPoolExecutor
full=load()
def job(a):
    n,r=a; T=pd.Timestamp(r['T']); rng=np.random.default_rng(909+n); m=full.copy(); k=(m.t>=T).values; q=int(k.sum())
    c=m.c.values[~k][-1]+np.cumsum(rng.normal(0,.05,q))*(1 if n%2 else 3); w=rng.random((2,q))*.1
    m.loc[k,'o']=c+rng.normal(0,.02,q); m.loc[k,'c']=c; m.loc[k,'h']=np.maximum(m.o[k],c)+w[0]; m.loc[k,'l']=np.minimum(m.o[k],c)-w[1]; m.loc[k,'ac']=c+w[0]
    ht,lt=r.ladder.split('>'); ref=pd.read_pickle(f"tmp_raw_{dict(H4='H4',M15='M15').get(ht,'H1' if lt=='M5' else 'H1b')}.pkl")
    ref=ref[ref.method==r.method]; got=S.find(D.Market(m1=m),ht,lt,methods=(r.method,))
    f=lambda d:d[pd.to_datetime(d.time)<=T].drop(columns=['news','news30']).sort_values(['time','side','etype']).reset_index(drop=True)
    a,b=f(ref),f(got); a=a.dropna(axis=1,how="all"); b=b.reindex(columns=a.columns); bad=[c for c in a.columns if len(a)!=len(b) or not(a[c].equals(b[c]) or (a[c].isna()&b[c].isna()|(a[c]==b[c])|(pd.to_numeric(a[c],errors='coerce')-pd.to_numeric(b[c],errors='coerce')).abs().lt(1e-6)).all())]
    me=''
    if r.method=='reversal' and lt=='M15' and ht=='H4':
        d,_=reversal(m); d0=pd.read_pickle('tmp_base.pkl'); me=d[d.time<=T].reset_index(drop=True).equals(d0[d0.time<=T].reset_index(drop=True))
        if not me: x=d[d.time<=T]; y=d0[d0.time<=T]; me=f'{len(x)} {len(y)} '+str(set(zip(x.time,x.side,x.etype,x.stop.round(5),x.rr.round(3)))==set(zip(y.time,y.side,y.etype,y.stop.round(5),y.rr.round(3))))
    has=((pd.to_datetime(got.time)==T)&(got.side==r.side)&(got.etype==r.etype)).any()
    return f'{r.ladder} {r.method} {r.etype} {r.side} {T} r_not_swing={r.r_not_swing} rows {len(a)}/{len(b)} diffcols {bad} present {has} mine {me}'
if __name__=='__main__':
    E=pd.read_pickle('tmp_E.pkl'); p=lambda q,k:q.sample(k,random_state=909); R=E[(E.ladder=='H4>M15')&(E.method=='reversal')]; r1=E[(E.ladder=='H1>M5')&(E.method=='reversal')]
    pk=pd.concat([p(R[(R.r_not_swing==1)&(R.etype=='break')],3),p(R[(R.r_not_swing==1)&(R.etype=='return')],1),p(R[(R.r_not_swing==0)],1),p(r1[r1.r_not_swing==1],1),p(E[(E.ladder=='H4>M15')&(E.method=='cont')],1),p(E[(E.ladder=='H4>M15')&(E.method=='line_htf')],1)])
    with ProcessPoolExecutor(3) as ex:
        for x in ex.map(job,[(i,r) for i,(_,r) in enumerate(pk.iterrows())]): print(x,flush=True)
