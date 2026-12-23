"""Size-only check of event times: 1-minute bid range at the stated minute vs neighbours, 2015-2020 only (no direction)."""
import os, sys, numpy as np, pandas as pd
H='/home/user/fx-royal-road-monitor'; OUT=H+'/research_pdca/events'
def load(p):
    f=f'{OUT}/range_{p}_2015_2020.npz'
    if not os.path.exists(f):
        T=[];R=[]
        for y in range(2015,2021):
            d=pd.read_csv(f'{H}/data/ohlc/fxcm_m1_old/{p}_m1_{y}.csv.gz',usecols=['DateTime','BidHigh','BidLow'])
            t=pd.to_datetime(d.DateTime,format='%m/%d/%Y %H:%M:%S.%f').values.astype('datetime64[m]')
            T.append(t.astype('int64'));R.append((d.BidHigh-d.BidLow).values.astype('float32'))
        t=np.concatenate(T);r=np.concatenate(R);o=np.argsort(t)
        np.savez(f,t=t[o],r=r[o])
    z=np.load(f); assert z['t'].max()<np.datetime64('2021-01-02','m').astype(int)
    return pd.Series(z['r'],index=z['t']).groupby(level=0).max()
PAIR={'FOMC':'EURUSD','NFP':'USDJPY','CPI':'EURUSD','ECB':'EURUSD','BOJ':'USDJPY','BOE':'GBPUSD'}
ev=pd.read_csv(OUT+'/events.csv')
ev=ev[(ev.date_local<'2021-01-01')&ev.ts_utc.notna()]
S={p:load(p) for p in sorted(set(PAIR.values()))}
res=[]
for e in ev.itertuples():
    s=S[PAIR[e.type]]; t=int(np.datetime64(e.ts_utc,'m').astype(int))
    w=s.reindex(range(t-90,t+91)); base=w.drop(range(t-2,t+16)).median()
    after=w.loc[t-2:t+30] if e.type=='BOJ' else w.loc[t:t+1]
    big=w.loc[t-90:t+90]
    res.append((e.type,e.date_local,e.ts_utc,e.confidence,e.unscheduled,after.max()/base,int(big.idxmax()-t) if big.notna().any() else np.nan,int(after.idxmax()-t) if after.notna().any() else np.nan))
r=pd.DataFrame(res,columns='type date ts conf uns ratio peak_off local_off'.split())
r.to_csv(OUT+'/time_check_2015_2020.csv',index=False)
for k,g in r.groupby('type'):
    print(k,'n',len(g),'median ratio %.1f'%g.ratio.median(),'ratio>=3: %d'%(g.ratio>=3).sum(),'peak within 0-2min: %d'%g.peak_off.between(0,2).sum(),'nodata %d'%g.ratio.isna().sum(),'local_off q25/50/75',g.local_off.quantile([.25,.5,.75]).tolist())
print(r[((r.type!='BOJ')&((r.ratio<2)|r.ratio.isna()))|(r.conf=='unverified')|(r.uns==1)].to_string(index=False))
