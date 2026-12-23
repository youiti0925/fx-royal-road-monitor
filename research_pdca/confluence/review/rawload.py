"""Reviewer's own loader (shares no code with trackA/trackB). Development only: rows >= 2024 dropped on the raw string."""
import csv, gzip, sys, numpy as np, pandas as pd
R='/home/user/fx-royal-road-monitor/data/ohlc/'; P=['USDJPY','EURUSD','GBPUSD','AUDUSD','EURJPY','GBPJPY','AUDJPY']
CUT=pd.Timestamp('2024-01-01')
def load(p):
    try:
        d=pd.read_pickle(f'out/{p}.pkl'); assert d.index.max()<CUT; return d
    except FileNotFoundError: pass
    fr=[]
    for y in range(2015,2024):
        f=R+('fxcm_m1_old' if y<2022 else 'fxcm_m1_holdout' if p in('GBPJPY','AUDJPY') else 'fxcm_m1')+f'/{p}_m1_{y}.csv.gz'
        with gzip.open(f,'rt') as fh:
            h=fh.readline().strip().split(',')
            rows=[l.rstrip('\n').split(',') for l in fh if int(l[6:10])<2024]
        d=pd.DataFrame(rows,columns=h); fr.append(d)
    d=pd.concat(fr,ignore_index=True)
    s=d.DateTime.str
    t=pd.to_datetime(s[6:10]+'-'+s[0:2]+'-'+s[3:5]+' '+s[11:16])
    x=d[['BidOpen','BidHigh','BidLow','BidClose','AskOpen','AskHigh','AskLow','AskClose']].astype(float)
    x.columns=['bo','bh','bl','bc','ao','ah','al','ac']; x.index=t.values
    x=x[~x.index.duplicated()].sort_index().dropna()
    for a,b in zip(['ao','ah','al','ac'],['bo','bh','bl','bc']): x[a]=np.where(x[a]<x[b],x[b],x[a])
    good=True
    for s_ in 'ba':
        o,h,l,c=(x[s_+k] for k in 'ohlc'); good&=(h+1e-9>=o)&(h+1e-9>=c)&(l-1e-9<=o)&(l-1e-9<=c)&(l>0)
    x=x[good]
    ny=x.index.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None)
    k=(ny+pd.Timedelta(hours=7))           # trading clock: 17:00 NY = midnight
    x['k']=k; x=x[k.dayofweek<5]
    assert x.index.max()<CUT
    x.to_pickle(f'out/{p}.pkl'); return x
if __name__=='__main__':
    for p in sys.argv[1:] or P:
        d=load(p); print(p,len(d),d.index.min(),d.index.max(),flush=True)
