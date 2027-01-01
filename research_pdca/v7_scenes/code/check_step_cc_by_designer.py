"""実験。観測専用。K24(帯に戻って、線の側にひげを残して返したか)を5分足から別に確かめる。勝ち負けは計算しない。"""
import numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'; z=np.load(D+'step_ch_m5.npz'); t=z['end'].astype('datetime64[m]'); o,h,l,c=(z[k] for k in 'ohlc')
r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
k,p,b=r('step_cc_k24_rebuild.csv.gz'),r('step_co_points.csv.gz'),r('step_bb6_rows.csv.gz')
e=r('step_ca_entry.csv.gz'); f=lambda s:int(np.searchsorted(t,np.datetime64(s,'m')))
pc=np.r_[c[0],c[:-1]]; atr=pd.Series(np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc)))).ewm(alpha=1/14,adjust=False).mean().to_numpy()
m=k.join(p[['kind','side','C_line_px']],how='inner').join(b['k24_reject3_wick05']); m=m[m.kind.isin(['水平','首'])&(m.touch_t!='')]
n=ng=bn=0; ex=[]
for q in m.itertuples():
    sg=1 if q.side=='買い' else -1; i,j=f(q.touch_t),f(q.back_t); L,w=float(q.C_line_px),float(q.band_pips)/100
    if q.kind=='水平' and abs(atr[j]*25-float(q.band_pips))>.02: bn+=1
    s=slice(i,j+1); tip=(l if sg>0 else h)[s]; cl=c[s]; lo=np.minimum(o[s],cl) if sg>0 else np.maximum(o[s],cl); wk=sg*(lo-tip)
    ok=(sg*(tip-L)<=w+1e-9)&(sg*(cl-L)>w-1e-9)&(wk>1e-9)&(wk>=.5*abs(cl-o[s])-1e-9); a='○' if ok.any() else '×'; n+=1
    if a!=q.k24_reject3_wick05: ng+=1; ex.append((q.Index,a,q.k24_reject3_wick05))
print('水平・首で触れた行',n,'違い',ng,ex[:8],'水平の帯の幅が5分ATRの1/4でない',bn)
M=k.index.isin(e.index[e['主']=='○']); print('数える線の K24',k.K24[M].value_counts().to_dict())
