"""実験。観測専用 / READY通知不可 / 売買未使用。BD の表を AI(設計)が別に計算し直す(勝ち負けは無い)。"""
import pandas as pd, numpy as np
t=pd.read_csv('research_pdca/v7_scenes/tables/step_bd_table.csv.gz',comment='#',low_memory=False)
def dist(lo,hi,p): return np.where(p<lo,lo-p,np.where(p>hi,p-hi,0))*100
bad={}
for w,ok,lo,hi in (('h4',t.K31=='○','A_lo','A_hi'),('h1',t.h1_h=='○','h1_lo','h1_hi')):
    d={'A':dist(t[lo],t[hi],t.now),'B':dist(t.B_lo,t.B_hi,t.now),'C':dist(t.C_lo,t.C_hi,t.now)}
    o={'A':ok,'B':t.B=='○','C':t.K36.astype(str).str.startswith('○')}
    for nm,atr in (('m15',t.atr15_pips),('h1',t.atr1h_pips)):
        n=sum((o[k]&(pd.Series(d[k])<=atr+0.06)).astype(int) for k in 'ABC')
        bad[f'{w}_{nm}']=(int((n!=t[f'K30_{w}_{nm}']).sum()),int(((n==3)!=(t[f'K29_{w}_{nm}']=='○')).sum()),int((n==3).sum()))
print('案: (K30 の違い, K29 の違い, K29 ○)',bad)
g=t[(t.K29_h4_h1=='○')|(t.K29_h1_h1=='○')]
print(g[['id','time_utc','side','now','K29_h4_h1','K29_h1_h1','A_pips','h1_pips','B_pips','C_pips','atr1h_pips']].to_string())
