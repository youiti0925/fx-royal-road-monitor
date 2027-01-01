"""実験。観測専用 / READY通知不可 / 売買未使用。BR の K06 と K42 を別に作り直して照らす。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/';R=lambda f,**k:pd.read_csv(D+f,comment='#',low_memory=False,**k)
b=R('step_br_check.csv.gz');m,_=load();m=m.set_index('t');t=pd.to_datetime(b.time_utc).values
g=m.resample('5min',label='right',closed='left').agg({'BidOpen':'first','BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna();g.columns=list('ohlc');x=g.index.values;p=g.c.shift().fillna(g.c)
atr=np.maximum(g.h-g.l,np.maximum((g.h-p).abs(),(g.l-p).abs())).ewm(alpha=1/14,adjust=False).mean().values;H,L=g.h.values,g.l.values
print('急騰の後の急落で 買い=○ の行',int((b.br_K06_fall_after_rise.isin(['○',1,True])).sum()),b.br_K06_fall_after_rise.value_counts().to_dict())
h=m.resample('1h',label='right',closed='left').agg({'BidHigh':'max','BidLow':'min'}).dropna();hx,hH,hL=h.index.values,h.BidHigh.values,h.BidLow.values;f=[]
for i in range(len(b)):                                     # 24 時間の高い所からの下げ・安い所からの上げ(1 時間足)。比だけ照らす
    e=np.searchsorted(hx,t[i],'right');a=np.searchsorted(hx,hx[e-1]-np.timedelta64(24,'h'),'right');H1,L1=hH[a:e],hL[a:e];fa=max((H1[:j+1].max()-L1[j]) for j in range(len(H1)));ri=max((H1[j]-L1[:j+1].min()) for j in range(len(H1)));f.append((fa,ri,b.br_fall_atr[i],b.br_rise_atr[i]))
f=np.array(f);r1,r2=f[:,0]/f[:,1],f[:,2]/f[:,3];print('24時間の下げ/上げの比が 3% より違う行',int((abs(r1/r2-1)>.03).sum()),'/',len(f))
sma=pd.Series(np.maximum(g.h-g.l,np.maximum((g.h-p).abs(),(g.l-p).abs()))).rolling(14).mean().values;s=np.where(b.side=='買い',1,-1);n={}
for nm,A,k in(('Wilder 同じ足',atr,0),('Wilder 前の足',atr,1),('単純平均 同じ足',sma,0),('単純平均 前の足',sma,1)):
    n[nm]=sum(abs(s[i]*(g.c.values[e]-g.o.values[e])/A[e-k]-b.br_K42_body_atr[i])>.011 for i,e in enumerate(np.searchsorted(x,t,'right')-1))
print('最後の足の実体 違い',n)
a=R('step_bp_main.csv');a=a[a['形']=='e2'];q=a.merge(b[['id','line_px','br_K06_fall_after_rise','br_K44_dist_pips']],on='id');ss=q.side.map({'買い':1,'売り':-1});dd=100*ss*(q['入る値段']-q.line_px)
print('主の e2 行',len(q),'入る値段が線の反対側',int((dd<0).sum()),'うち0.5pips以上',int((dd<-.5).sum()),'場面の時刻に反対側だった',int((q.br_K44_dist_pips<0).sum()),'急落の11行に入る',int(q.br_K06_fall_after_rise.isin(['○',1,True]).sum()))
