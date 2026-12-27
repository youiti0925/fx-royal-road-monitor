import numpy as np, pandas as pd
from pathlib import Path
ROOT=Path('/home/user/fx-royal-road-monitor'); END=pd.Timestamp('2023-02-01'); START=pd.Timestamp('2022-02-11'); P=0.01
ORIG="元の一覧(反転の型+抜けた線)"
def load():
    parts=[]
    for y in (2022,2023):
        d=pd.read_csv(ROOT/f'data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz')
        d['t']=pd.to_datetime(d.DateTime,format='%m/%d/%Y %H:%M:%S.%f'); parts.append(d[d.t<END])
    m=pd.concat(parts).sort_values('t').reset_index(drop=True)
    return m
M=load()
T=M.t.values.astype('datetime64[ns]')
B={k:M['Bid'+k].values for k in ('Open','High','Low','Close')}
A={k:M['Ask'+k].values for k in ('Open','High','Low','Close')}
def bars(f):
    g=M.groupby(M.t.dt.floor(f)).BidClose.last()
    return (g.index+pd.Timedelta(f)).values.astype('datetime64[ns]'), g.values
BARS={'M5':bars('5min'),'M15':bars('15min')}
def entries(which):
    big=pd.read_csv('../tables/entries_big_window.csv',encoding='utf-8-sig',parse_dates=['time'])
    sm=pd.read_csv('../tables/entries_small_window.csv',encoding='utf-8-sig',parse_dates=['time'])
    d=pd.concat([big,sm]); d=d[d.source==ORIG]
    d=d[d.ladder.isin(['H4>M15','H1>M15'] if which=='big' else [which])]
    d=d.sort_values('time',kind='stable').drop_duplicates(['side','opp'])
    assert d.time.min()>=START and d.time.max()<END
    return d.reset_index(drop=True)
CFG={'H1>M5':('M5',2.0,lambda ds,dt:0.1*dt,None),'M15>M5':('M5',1.5,lambda ds,dt:0.1*dt,48),
     'big':('M15',1.5,lambda ds,dt:0.3*ds,None)}
NEV=10**9
def first(mask_fn,i,cut):
    # first index >= i where mask true, before cut (exclusive); chunked
    L=2048; j=i; n=min(cut,len(T))
    while j<n:
        k=min(n,j+L); m=mask_fn(j,k)
        if m.any(): return j+int(np.argmax(m))
        j=k; L*=4
    return NEV
def trade(tf,e_end,s,ref,ds,dt,tstop,mode,extra=0.0,through=0.0,rebase=False,noentry_shift=False):
    """ref=signal bid close; ds,dt price distances. returns (net pips, exit_idx, kind, entry_idx) or None"""
    ends,cl=BARS[tf]
    i=int(np.searchsorted(T,e_end))
    if i>=len(T): return None
    e=int(np.searchsorted(ends,e_end))
    cut=NEV; tpx=None
    if tstop and e+tstop<len(ends): cut=int(np.searchsorted(T,ends[e+tstop]))
    stop=round(ref-s*ds,6); tgt=round(ref+s*dt,6)
    if mode=='bid':                       # study's convention
        entry=ref
        H,Lo=B['High'],B['Low']
    else:                                 # strict: real sides
        side_in = A if s>0 else B; side_out = B if s>0 else A
        entry = side_in['Open'][i] if not noentry_shift else (A['Close'][i-1] if s>0 else B['Close'][i-1])
        H,Lo=side_out['High'],side_out['Low']
        if rebase:
            stop=round(entry-s*ds,6); tgt=round(entry+s*dt,6)
    th=through*P
    if s>0:
        si=first(lambda a,b:Lo[a:b]<=stop,i,cut); ti=first(lambda a,b:H[a:b]>=tgt+th-1e-9,i,cut)
    else:
        si=first(lambda a,b:H[a:b]>=stop,i,cut); ti=first(lambda a,b:Lo[a:b]<=tgt-th+1e-9,i,cut)
    out_side = B if (mode=='bid' or s>0) else A
    if si==NEV and ti==NEV:
        if cut>=NEV or cut>len(T): return (np.nan,NEV,'open',i)
        if mode=='bid': px=cl[e+tstop]; x=cut-1
        else: x=min(cut,len(T)-1); px=out_side['Open'][x]
        kind='time'
    elif si<=ti:
        x=si; kind='stop'; px=stop
        if mode!='bid':
            o=out_side['Open'][x]
            px=min(stop,o) if s>0 else max(stop,o)
    else:
        x=ti; kind='target'; px=tgt
    return (s*(px-entry)/P-extra, x, kind, i)
def run(name,mode='bid',cost=0.4,**kw):
    tf,sm,tf_t,ts=CFG[name]; d=entries(name); rows=[]
    for r in d.itertuples():
        s=1 if r.side=='long' else -1
        ds0=s*(r.entry-r.stop); dt0=s*(r.target-r.entry)
        ds=sm*ds0; dt=tf_t(ds,dt0)
        res=trade(tf,np.datetime64(r.time,'ns'),s,r.entry,ds,dt,ts,mode,extra=cost,**kw)
        rows.append(dict(time=r.time,side=r.side,s=s,ds=ds/P,dt=dt/P,net=res[0],x=res[1],kind=res[2],i=res[3]))
    return pd.DataFrame(rows)
def summ(x):
    v=x.net.dropna(); h=x.loc[v.index].time<pd.Timestamp('2022-08-06')
    return f"n={len(v)} open={x.net.isna().sum()} win={(v>0).mean()*100:.1f}% total={v.sum():+.1f} h1={v[h].sum():+.1f} h2={v[~h].sum():+.1f} worst={v.min():.1f}"
