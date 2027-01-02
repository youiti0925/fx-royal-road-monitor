"""実験。観測専用 / READY通知不可 / 売買未使用。45 項目の 1 枚の表(BM)を、対応表と元の列から全行読み直して照らす。BU の「一番高い所か」も作り直す。勝ち負けは見ない。"""
import sys,glob;sys.path.insert(0,'research_pdca/v7_scenes/code')
import numpy as np,pandas as pd
D='research_pdca/v7_scenes/tables/';R=lambda f:pd.read_csv(f,comment='#',low_memory=False,dtype=str)
i=R(D+'step_bm_items.csv.gz').set_index('id');m=R(D+'step_bm_map.csv');C={}
def col(f,c):
    if f not in C:
        P=[f.replace('{p}',p) for p in('halfyear','2y_extra')] if '{p}' in f else [f];P=[next(iter(glob.glob(D+p)+glob.glob('research_pdca/v7_scenes/**/'+p,recursive=True))) for p in P];C[f]=pd.concat([R(p) for p in P]).drop_duplicates('id').set_index('id')
    return C[f][c].reindex(i.index)
for r in m.itertuples():
    if r.file=='recompute' or '|' in str(r.column):continue
    try:x=col(r.file,r.column)
    except Exception as e:print(r.item,'読めない',type(e).__name__,e);continue
    a=i[r.item].fillna('');y=i[r.item+'_raw'].fillna('') if r.item+'_raw' in i else a;d=(x.fillna('')!=a).sum();dr=(x.fillna('')!=y).sum()
    if dr or d:print(r.item,r.column,'答えとの違い',int(d),'元の値との違い',int(dr),'変換',r.convert,pd.crosstab(x.fillna('空'),a).stack().loc[lambda s:s>0].to_dict() if d else '')
q=lambda c:i['bi2_k22_'+c+'_near_2'];e=np.where((q('slant')=='○')&(q('horizontal')=='○')&(q('neck')=='○'),'○','x');print('K22 ○',int((i.K22=='○').sum()),'作り直し',int((e=='○').sum()))
from royal_engine_by_designer import load
