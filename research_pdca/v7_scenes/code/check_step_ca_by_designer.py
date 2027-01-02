"""実験。観測専用。手順CA の入る表を、5分足と他の表から別に確かめる。勝ち負けは計算しない。"""
import numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'; z=np.load(D+'step_ch_m5.npz'); t=z['end'].astype('datetime64[m]')
r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
a=r('step_ca_entry.csv.gz'); T=r('step_cd_trades.csv.gz'); m=a[a['主']=='○']; print('主',len(m),'数える表',len(T),'番号が同じ',set(m.index)==set(T.index))
T=T.loc[m.index]
for c in ('入る時刻_utc','入る値段','損切り','利確'):
    x,y=m[c],T[c]; d=(x!=y) if '時刻' in c else (x.astype(float)-y.astype(float)).abs()>1e-9; print(c,'違い',int(d.sum()))
p=r('step_bk5_points.csv.gz'); m=m.join(p[['kind','T','A_line_px','C_line_px','B_px','C_t','side']],how='left',rsuffix='_p')
h=m[m.kind.notna()&(m.kind!='三角')&(m.A_line_px==m.C_line_px)]; ng=ng2=pv=0; f=lambda s:int(np.searchsorted(t,np.datetime64(s,'m')))
for q in h.itertuples():
    sg=1 if q.side=='買い' else -1; i=f(q.brk); L=float(q.C_line_px); g=lambda j:sg*(z['c'][j]-L)*100
    ng+=t[i]!=np.datetime64(q.brk,'m'); ng2+=not g(i)>0; pv+=q.late_cause=='遅れなし' and g(i-1)>1e-6
print('水平の線',len(h),'抜けの足が無い',ng,'抜けの足の終値が線の先でない',ng2,'「遅れなし」なのに1本前も線の先',pv)
bad=n=0
for q in m[m.kind.notna()&(m.kind!='三角')].itertuples():
    sg=1 if q.side=='買い' else -1; c,e=f(q.C_t),f(q.T); x=(z['h'] if sg>0 else z['l'])[c+1:e+1]
    v=max(0,(sg*(x-float(q.B_px))).max()*100) if len(x) else 0; n+=1; bad+=abs(v-float(q.ext_after_c_pips))>.06
print('C の後に B より先: 比べた',n,'違い',bad)
d=pd.to_numeric(m.line_dist_atr,errors='coerce'); pp=pd.to_numeric(m.line_dist_pips,errors='coerce'); print('入る値段が線から 5分ATR 何本',d.describe().round(2).to_dict()); print('2本より遠い',int((d>2).sum()),'3本より遠い',int((d>3).sum()),'20pips より遠い',int((pp>20).sum()))
H=T.held_main=='×'; print('主に数える 1,564 のうち 2本より遠い',int((d[H]>2).sum()),'3本',int((d[H]>3).sum()),'20pips',int((pp[H]>20).sum())); print('X2214',a.loc['X2214',['主','入る時刻_utc','入る値段','損切り','利確','倍率','line_dist_pips','line_dist_atr','min_from_brk']].to_dict())
print('○の数',a[a['主']=='○'].ok_count.value_counts().to_dict())
k=0
for q in m[m.kind.notna()&(m.kind!='三角')].itertuples():
    sg=1 if q.side=='買い' else -1; c,e=f(q.C_t),f(q.T); x=(z['h'] if sg>0 else z['l'])[c+1:e+1]
    v=max(0,(sg*(x-float(q.B_px))).max()*100) if len(x) else 0
    if abs(v-float(q.ext_after_c_pips))>.06 and k<8: k+=1; print('違い',q.Index,q.kind,'C',q.C_t,'T',q.T,'D',p.D_t[q.Index],'私',round(v,1),'表',q.ext_after_c_pips,'足の最後',t[e])
# 似た波形の骨組み(CJ の点)の B は、表の抜けより前か
c=r('step_cj_points.csv.gz'); j=m[['brk','late_cause','bk4_late_cause']].join(c[['kind','B_t','C_t','B_pos','break_ago_bars','note','T']],how='inner'); j=j[j.kind!='三角']
B=j.B_t.astype('datetime64[ns]'); K=j.brk.astype('datetime64[ns]'); Cc=j.C_t.astype('datetime64[ns]'); w=(K-B).dt.total_seconds()/300
print('線',len(j),'B が表の抜けの足より前',int((w>0).sum()),'12本より前',int((w>12).sum()),'C も抜けより前',int((Cc<K).sum())); e=w[w>0]; print(e.describe().round(0).to_dict()); print(j[w>0].sort_values('brk').iloc[::max(1,len(e)//6)][['brk','B_t','C_t','break_ago_bars','T','note']].to_string())
