from mine import *
import sys; sys.path.append(str(ROOT/'research_pdca/deck_wave/code'))
import data as D
m1=M.rename(columns=dict(BidOpen='o',BidHigh='h',BidLow='l',BidClose='c',AskClose='ac'))[['t','o','h','l','c','ac']]
mk=D.Market(m1=m1)
st={tf:(mk.bars(tf).end, mk.state(tf,__import__('scan').P['kd'])[0]) for tf in ('D','H4')}
rng=np.random.default_rng(7)
N=int(sys.argv[1])
for name in CFG:
    tf,sm,tf_t,ts=CFG[name]; d=entries(name)
    ends,cl=BARS[tf]; E=pd.DatetimeIndex(ends)
    ok=(E>=START)&(E<END-pd.Timedelta('1min'))
    idx=np.flatnonzero(ok)
    agree={}
    stv={t:np.where(np.searchsorted(st[t][0],ends,side='right')>0, st[t][1][np.maximum(np.searchsorted(st[t][0],ends,side='right')-1,0)],0) for t in st}
    for s in (1,-1): agree[s]=np.flatnonzero(ok&(stv['D']==s)&(stv['H4']==s))
    half=ends<np.datetime64('2022-08-06'); hour=E.hour.values
    pools={(h,hr):np.flatnonzero(ok&(half==h)&(hour==hr)) for h in (True,False) for hr in range(24)}
    rows=[]
    for r in d.itertuples():
        s=1 if r.side=='long' else -1
        ds=sm*s*(r.entry-r.stop); dt=tf_t(ds,s*(r.target-r.entry))
        rows.append((s,ds,dt,(r.time<pd.Timestamp('2022-08-06'),r.time.hour)))
    real=run(name,'bid',0.4).net; rs=run(name,'ask',0.0).net
    print("==",name,"real bid0.4 win %.1f total %.1f | strict win %.1f total %.1f"%((real>0).mean()*100,real.sum(),(rs>0).mean()*100,rs.sum()))
    for nul in ('any time','same half+hour','D&H4 agree with side'):
        for mode,cost in (('bid',0.4),('ask',0.0)):
            W=[];Tt=[];WL=[]
            for rep in range(N):
                v=[]
                for s,ds,dt,key in rows:
                    pool = idx if nul=='any time' else pools[key] if nul=='same half+hour' else agree[s]
                    e=int(pool[rng.integers(len(pool))])
                    res=trade(tf,ends[e],s,cl[e],ds,dt,ts,mode,extra=cost)
                    v.append(res[0])
                v=np.array(v); v=v[np.isfinite(v)]
                W.append((v>0).mean());Tt.append(v.sum())
            W=np.array(W);Tt=np.array(Tt); rl=real if mode=='bid' else rs
            print(f"  {nul:22s} {mode}: win mean {W.mean()*100:.1f} (p5 {np.quantile(W,.05)*100:.1f}, p95 {np.quantile(W,.95)*100:.1f}) total mean {Tt.mean():+.0f} median {np.median(Tt):+.0f} p95 {np.quantile(Tt,.95):+.0f} share>0 {np.mean(Tt>0):.2f} p(win>=real) {np.mean(W>=(rl>0).mean()-1e-9):.3f} p(total>=real) {np.mean(Tt>=rl.sum()):.3f}",flush=True)
