"""実験。観測専用 / READY通知不可 / 売買未使用。BD 3 回目の点検:首の内側の行だけが × に変わったか(勝ち負けは無い)。"""
import pandas as pd, numpy as np
D='research_pdca/v7_scenes/tables/'
a=pd.read_csv(D+'step_bd_table2.csv.gz',comment='#',low_memory=False);b=pd.read_csv(D+'step_bd3_table.csv.gz',comment='#',low_memory=False)
assert (a.id==b.id).all()
sg=np.where(a.side=='買い',1,-1);ins=(sg*(a.now-a.K33_neck_px)*100)<-.05
exp=np.where((a.K33=='○')&ins,'×',a.K33)
print('k33_now の違い',int((exp!=b.k33_now).sum()));print(pd.crosstab(a.K33,b.k33_now))
for c in b.columns[3:]:
    if c!='k33_now_why':print(c,b[c].value_counts().to_dict())
