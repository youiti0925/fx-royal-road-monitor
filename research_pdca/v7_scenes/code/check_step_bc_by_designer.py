"""実験。観測専用 / READY通知不可 / 売買未使用。BC の表の答えを、数の列から別に作り直して比べる(勝ち負けは無い)。"""
import pandas as pd, numpy as np
t=pd.concat([pd.read_csv(f'research_pdca/v7_scenes/tables/step_bc_{s}.csv.gz',comment='#',low_memory=False) for s in('halfyear','2y_extra')],ignore_index=True)
L=['a','b','c1h','c4h','cyen','d'];ok={};bad={}
for k in L:
    has=t[f'bc_{k}_px'].notna();px=t[f'bc_{k}_px']
    c2=t[f'bc_{k}_stops']>=3;c4=t[f'bc_{k}_breaks']<3;c3=((px-px.round()).abs()*100)<=20+1e-6
    for n,c in((2,c2),(3,c3),(4,c4)):bad[f'{k}{n}']=int(((t[f'bc_{k}_c{n}']=='○')!=c)[has].sum())
    ok[k]=has&(t[f'bc_{k}_c1']=='○')&c2&c3&c4
any4=pd.concat(ok,axis=1).any(axis=1);yen=ok['cyen'];byen=ok['b']&(t.bc_b_name=='1円のキリ番')
no=pd.concat([ok['a'],ok['c1h'],ok['c4h'],ok['d'],ok['b']&~byen],axis=1).any(axis=1)
print('条件の違い',bad);print('線ごと 4 つ ○',{k:int(v.sum()) for k,v in ok.items()})
print('any4',int(any4.sum()),'表との違い',int((any4!=(t.bc_K23_any4=='○')).sum()),'キリ番を除く',int(no.sum()),int((no!=(t.bc_K23_any4_noyen=='○')).sum()))
