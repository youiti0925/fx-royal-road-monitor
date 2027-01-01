"""実験。観測専用。骨組みの始まりを入る時と同じ抜けにそろえた点(手順CO)を、5分足から別に確かめる。勝ち負けは計算しない。"""
import numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'; z=np.load(D+'step_ch_m5.npz'); t=z['end'].astype('datetime64[m]')
r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
p,c,a=r('step_co_points.csv.gz'),r('step_cj_points.csv.gz'),r('step_ca_entry.csv.gz'); f=lambda s:int(np.searchsorted(t,np.datetime64(s,'m')))
m=p[(p.kind!='三角')&p.index.isin(a.index[a['主']=='○'])].join(a.brk_fix); n=bad=early=same=0; ex=[]
for q in m.itertuples():
    sg=1 if q.side=='買い' else -1; b0,b,cc,aa=f(q.brk_fix),f(q.B_t),f(q.C_t),f(q.A_t); early+=b<b0; same+=aa==b
    if cc<=b0: continue
    L0,L1=float(q.A_line_px),float(q.C_line_px); j=np.arange(b0,cc); ln=L0+(L1-L0)*(j-aa)/max(cc-aa,1) if aa!=cc else np.full(len(j),L1)
    d=sg*((z['h'] if sg>0 else z['l'])[j]-ln); n+=1
    if d.max()-d[b-b0 if b0<=b<cc else 0]>.0005: bad+=1; ex.append((q.Index,q.B_t,str(t[j[d.argmax()]])))
print('主の線',len(m),'B が抜けより前',early,'比べた',n,'B が一番遠い足でない',bad,ex[:5],'A と B が同じ足',same)
x=p.index.intersection(c.index); print('C・D が動いた',int((p.loc[x,['C_t','D_t']]!=c.loc[x,['C_t','D_t']]).any(axis=1).sum()),'A・B が動いた主',int((p.loc[m.index,['A_t','B_t']]!=c.loc[m.index,['A_t','B_t']]).any(axis=1).sum()))
