"""実験。観測専用。まとめの表(手順CM)が、元の表の答えをそのまま写しているかを別に確かめる。勝ち負けは計算しない。"""
import pandas as pd
D='research_pdca/v7_scenes/tables/'; r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
m=r('step_cm_trades.csv.gz'); L=m[m['形']=='e2'].index; B=m.index.difference(L); old=r('step_cd_trades.csv.gz')
print('行',len(m),'線',len(L),'三角',len(B),'重複',int(m.index.duplicated().sum()),m.held_main.value_counts().to_dict())
for c in ['入る時刻_utc','入る値段','損切り','利確']: print(c,'前の表と違う',int((m[c]!=old[c].reindex(m.index)).sum()) if c in old else '前の表に無い')
en,st,tp=(m[c].astype(float) for c in ['入る値段','損切り','利確']); s=m['向き'].map({'買い':1,'売り':-1})
print('損切りが逆側',int((s*(en-st)<=0).sum()),'利確が逆側',int((s*(tp-en)<=0).sum())); R=(tp-en).abs()/(en-st).abs(); k=(R>=2-1e-9).map({True:'○',False:'×'})
print('2倍に足りない行',int((k=='×').sum()),'K56 の違い',int((k!=m.K56).sum()))
cc=r('step_cc_k24_rebuild.csv.gz').K24; print('K24(線) 違い',int((m.K24[L]!=cc.reindex(L)).sum()))
for f,i in [('step_cl_items.csv.gz',L),('step_cl_items_tri.csv.gz',B)]:
    t=r(f); print(f,[c for c in t.columns if c.startswith('K')])
    for c in ['K23','K33','K38']:
        for cand in [c,c+'_cl',c+'_fix']:
            if cand in t: j=i.intersection(t.index); print('  ',cand,'行',len(j),'違い',int((m.loc[j,c]!=t.loc[j,cand]).sum()))
