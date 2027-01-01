"""実験。観測専用。骨組み以外の表し方(手順CQ)の勢い・向き・言葉を5分足から別に確かめる。勝ち負けは計算しない。"""
import numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'; z=np.load(D+'step_ch_m5.npz'); t=z['end'].astype('datetime64[m]'); h,l,c=(z[k] for k in 'hlc')
r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
q,p=r('step_cq_ways.csv.gz'),r('step_co_points.csv.gz')
pc=np.r_[c[0],c[:-1]]; atr=pd.Series(np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc)))).ewm(alpha=1/14,adjust=False).mean().to_numpy()
mv=np.r_[np.full(6,np.nan),c[6:]-c[:-6]]/atr; ma=pd.Series(c).rolling(20).mean().to_numpy()
sg=np.where(q['向き']=='買い',1,-1); j=np.searchsorted(t,q['入る時刻_utc'].to_numpy().astype('datetime64[m]'),'right')-1
M=q[[f'm5_{k:02d}' for k in range(24)]].apply(pd.to_numeric,errors='coerce').to_numpy(); W=mv[j[:,None]+np.arange(-23,1)]*sg[:,None]
d=np.nanmax(abs(M-W),axis=1); print('勢い(5分)',len(q),'違い>0.001',int((d>.001).sum()),list(q.index[d>.001])[:8])
a=np.where(sg*(c[j]-ma[j])>0,'○','×'); print('5分の位置 違い',int((a!=q.pos_str.str[-1]).sum()))
s=np.where(sg*(c[j]-c[j-20])>0,'○','×'); s1=np.where(sg*(c[j]-c[j-19])>0,'○','×'); print('5分の傾き 違い',int((s!=q.slope_str.str[-1]).sum()),'(19本前なら',int((s1!=q.slope_str.str[-1]).sum()),')')
