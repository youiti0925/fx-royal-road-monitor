"""実験。観測専用 / READY通知不可 / 売買未使用。BI 2 回目の K31C と K27 の足の幅を別に作り直して照らす。勝ち負けは見ない。"""
import sys;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
from royal_engine_by_designer import load
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(D+f,comment='#',low_memory=False)
a=R('step_bi_table.csv.gz');b=R('step_bi2_table.csv.gz');d=a.merge(b,on='id');m,_=load();m=m.set_index('t')
g=m.resample('5min',label='right',closed='left').agg({'BidHigh':'max','BidLow':'min','BidClose':'last'}).dropna();x=g.index.values;h,l,c=g.BidHigh.values,g.BidLow.values,g.BidClose.values
g15=m.resample('15min',label='right',closed='left').agg({'BidHigh':'max','BidLow':'min'}).dropna()
F={'M5':(x,h-l),'M15':(g15.index.values,(g15.BidHigh-g15.BidLow).values)};t=pd.to_datetime(d.time_utc).values;k=pd.to_datetime(d.k27_brk).values;bad=n=0
for i in range(len(d)):
    X,w=F[d.k27_line_tf[i]];e=np.searchsorted(X,k[i]);n+=1;bad+=abs(w[e-10:e].mean()/w[e-20:e-10].mean()-d.k27_squeeze_body_10_ratio[i])>.0021
print('K27 足の幅の比 違い',bad,'/',n)
# K31C:越えありの行を 5 分足だけで作り直す
z=d[d.k31B_over=='○'];r=[]
for q in z.itertuples():
    T=pd.Timestamp(q.time_utc).to_datetime64();e=np.searchsorted(x,T,'right');E,S=float(q.k31C_end_px),float(q.k31C_start_px);up=E>S;f,nr=(h,l) if up else (l,h);s=1 if up else -1
    ie=np.flatnonzero(np.abs(f[:e]-E)<6e-4)
    if not len(ie):r.append((q.id,'端なし'));continue
    ie=ie[-1];ov=np.flatnonzero(s*(f[:ie]-E)>.0011)
    if not len(ov):r.append((q.id,'越えなし'));continue
    o=ov[-1];S2=(nr[o+1:ie+1]*s).min()*s;after=nr[ie+1:e];deep=min((after*s).min(),s*c[ie]) if len(after) else s*c[ie];dp=(s*E-deep)/(s*(E-S2))
    r.append((q.id,'同じ' if abs(S2-S)<2e-3 and abs(dp-q.k31C_depth)<.005 else f'違う {S2:.3f}/{S:.3f} {dp:.3f}/{q.k31C_depth}'))
r=pd.DataFrame(r,columns=['id','w']);print(r.w.where(~r.w.str.startswith('違う'),'違う').value_counts().to_dict());print(r[r.w.str.startswith('違う')|r.w.str.contains('なし')].head(8).to_string())
q=d[d.k31B_over=='×'];print('越えなしで C と B の深さが違う',int((abs(q.k31C_depth-q.k31B_depth)>1e-6).sum()),'/',len(q))
print(z.k31B_state.value_counts().to_dict())
