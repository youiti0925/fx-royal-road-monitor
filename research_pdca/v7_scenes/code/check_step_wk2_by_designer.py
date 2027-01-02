import pandas as pd, numpy as np
rd=lambda p: pd.read_csv(p,comment='#',dtype=str,keep_default_na=False).set_index('id')
T='research_pdca/v7_scenes/tables/'
a=rd(T+'step_wk1_cols.csv.gz'); b=rd(T+'step_wk2_cols.csv.gz')
d=a.K41!=b.K41
L=[]
for y in (2022,2023,2024):
    x=pd.read_csv(f'data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz',usecols=['DateTime','BidOpen','BidHigh','BidLow','BidClose'])
    x['t']=pd.to_datetime(x.DateTime,format='%m/%d/%Y %H:%M:%S.%f'); L.append(x[x.t<'2024-02-01'])
x=pd.concat(L).sort_values('t').set_index('t')
m=x.resample('5min',label='right',closed='left').agg(o=('BidOpen','first'),h=('BidHigh','max'),l=('BidLow','min'),c=('BidClose','last')).dropna()
pc=m.c.shift(); tr=np.maximum(m.h-m.l,np.maximum((m.h-pc).abs(),(m.l-pc).abs())); m['atr']=tr.ewm(alpha=1/14,adjust=False).mean()
for i in a.index[d]:
    t=pd.Timestamp(a.at[i,'K41_足の時刻']); r=m.loc[t]; body=abs(r.c-r.o); up=r.h-max(r.o,r.c); lo=min(r.o,r.c)-r.l
    w,o=(up,lo) if '上' in a.at[i,'K41_name'] else (lo,up)
    print(i,t,'ひげ/実体 %.2f'%(w/max(body,1e-9)),'反対/実体 %.2f'%(o/max(body,1e-9)),'ひげ/反対 %.2f'%(w/max(o,1e-9)),'反対/ATR %.2f'%(o/r.atr),'ひげ/ATR %.2f'%(w/r.atr))
