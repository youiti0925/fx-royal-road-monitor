"""実験。観測専用。step_cv の損切り(入る時刻までの一番新しい 5 分足の山谷の 1 pip 外)と 2 倍・重ねを別に計算して比べる。勝ち負けは計算しない。"""
import numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'; z=np.load(D+'step_ch_m5.npz'); t=z['end'].astype('datetime64[m]'); h,l=z['h'],z['l']
r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False)
v=r('step_cv_trades.csv.gz').set_index('id'); p=r('step_co_points.csv.gz').set_index('id')
def stop(side,end,L):
    i=int(np.searchsorted(t,np.datetime64(end,'m'),'right'))-3; a=l if side=='買い' else -h; Lv=L if side=='買い' else -L
    for k in range(i,max(i-3000,2),-1):
        if a[k]<Lv and (a[k-2:k+3]>=a[k]).all(): return round(abs(a[k]-.01),3)
n=bad=0; miss=0
for i,q in v[v['形']=='e2'].iterrows():
    if i not in p.index: miss+=1; continue
    if p.kind[i] not in ('水平','首'): continue
    n+=1; bad+=stop(q['向き'],q['入る時刻_utc'],float(p.C_line_px[i]))!=float(q['損切り'])
f=lambda c:v[c].astype(float)
s=np.where(v['向き']=='買い',1,-1); R=s*(f('入る値段')-f('損切り')); T=s*(f('利確')-f('入る値段')); rr=T/R; live=v['数える組']!='落ちた(数えない)'
print('水平・首',n,'損切りが違う',bad,'点の表に無い行(増えた行)',miss,'| 向き違い',int((R<=0).sum()+(T<=0).sum()),'| 数える行で 2 倍未満',int((rr[live]<2-1e-9).sum()),'落ちた行で 2 倍以上',int((rr[~live]>=2).sum()))
old=r('step_cd_trades.csv.gz').set_index('id'); c=v.index.intersection(old.index)
print('前の行',len(old),'今も居る',len(c),'利確・入る値段・時刻の違い',[int((v.loc[c,k]!=old.loc[c,k]).sum()) for k in('利確','入る値段','入る時刻_utc')],'損切りの違い',int((f('損切り')[c]!=old['損切り'].astype(float)[c]).sum()))
print('損切り幅 pips まん中・1割・9割',np.round(np.percentile(R[live]*100,[50,10,90]),1),'前',np.round(np.percentile(np.abs(old['入る値段'].astype(float)-old['損切り'].astype(float))*100,[50,10,90]),1))
