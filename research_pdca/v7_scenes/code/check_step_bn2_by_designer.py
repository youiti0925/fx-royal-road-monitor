"""実験。観測専用 / READY通知不可 / 売買未使用。BN 2 回目(三角の 45 項目)の K56 K42 K28 と名前を別に作り直して照らす。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(D+f,comment='#',low_memory=False)
i=R('step_bn_items2.csv.gz');K=[f for f in i.columns if len(f)==3 and f[0]=='K'];print('項目',len(K));t=R('step_bl_tri.csv.gz');q=i[['id']+K+[k+'_why' for k in K if k+'_why' in i.columns]].merge(t,on='id')
s=q.c_side.map({'上':1,'下':-1});rr=(s*(q.c_t10_px-q.c_entry_px)*100).round(1)/(s*(q.c_entry_px-q.c_stop_px)*100).round(1)
print('K56 違い',int(((rr>=2-1e-9)!=(q.K56=='○')).sum()),'/',len(q))
m,_=load();m=m.set_index('t')
def tf(f):
    g=m.resample(f,label='right',closed='left').agg({'BidOpen':'first','BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna();g.columns=list('ohlc');p=g.c.shift().fillna(g.c)
    g['atr']=np.maximum(g.h-g.l,np.maximum((g.h-p).abs(),(g.l-p).abs())).ewm(alpha=1/14,adjust=False).mean();return g
F={'M5':tf('5min'),'M15':tf('15min')}
b=[];
for r,z in zip(q.itertuples(),s):
    k=F['M5'].loc[pd.Timestamp(r.c_break_t)];b.append(z*(k.c-k.o)/k.atr)
q['body']=b;x=(q.body>=1)!=(q.K42=='○');print('K42 実体/5分足ATR>=1 と違い',int(x.sum()));print(q[x][['id','tf','body','K42','K42_why']].head(6).to_string())
print('K28 と線からの距離',q.groupby('K28').c_break_from_line_pips.describe().round(1).to_string())
for k in('K28','K25','K57','K33'):print(k,q.groupby(k)[k+'_why'].first().str[:230].to_dict())
print(pd.crosstab(q.K25,q.K33));n=[c for c in i.columns if 'name' in c];print(n);print(i[i.id.isin(['BL0129','BL0329','BL0212'])][['id']+n].to_string())
