"""実験。観測専用。手順CL の答えが決めた規則と合うかを、表だけから別に作って比べる。勝ち負けは計算しない。"""
import re, numpy as np, pandas as pd
D='research_pdca/v7_scenes/tables/'; r=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
a,g=r('step_cl_items.csv.gz'),r('step_cg_items.csv.gz'); assert list(a.index)==list(g.index)
LINE=('三角','ウェッジ','フラッグ')
def chk(x,t):
    isl=x.K38_name.map(lambda s:any(k in s for k in LINE)) if t else pd.Series(True,x.index)
    w=np.where((pd.to_numeric(x.both_up_n,errors='coerce')>=2)&(pd.to_numeric(x.both_dn_n,errors='coerce')>=2),'○','×')
    print('線の型',int(isl.sum()),'規則と違う',int((x.K38[isl]!=w[isl]).sum()))
    return isl
i=chk(a,1); print('線の型でない行で K38 が CG から変わった',int((a.K38[~i]!=g.K38[~i]).sum()))
chk(r('step_cl_items_tri.csv.gz'),0)
d=pd.to_numeric(a.K23_role_dist_atr,errors='coerce')
print('K23',a.K23.value_counts().to_dict(),'CG',g.K23.value_counts().to_dict(),'役割の線',int(d.notna().sum()),'1本より近い',int((d<1).sum()))
m=a.K23!=g.K23; print('K23 が変わった行',int(m.sum()),'そのうち近い役割の線がある',int((m&(d<1)).sum()),pd.crosstab(g.K23[m],a.K23[m]).to_dict())
print(a.K23_why[m].head(4).tolist())
T=r('step_cd_trades.csv.gz'); print('数える行の K38 ○', {k:int((a.K38.reindex(v.index)=='○').sum()) for k,v in T.groupby('held_main')})
c=[c for c in a if re.fullmatch(r'K\d\d',c)]; print('片方しか出ない',[ (k,sorted(set(a[k]))) for k in c if not {'○','×'}<=set(a[k])])
