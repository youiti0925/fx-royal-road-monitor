"""実験。観測専用 / READY通知不可 / 売買未使用。BD 2 回目の点検:首の内側へ戻った行の数と、それを B から外した時の K29/K30(勝ち負けは無い)。"""
import pandas as pd, numpy as np
t=pd.read_csv('research_pdca/v7_scenes/tables/step_bd_table2.csv.gz',comment='#',low_memory=False)
o=pd.read_csv('research_pdca/v7_scenes/tables/step_bd_table.csv.gz',comment='#',low_memory=False)
same=[c for c in o.columns if not (o[c].astype(str)==t[c].astype(str)).all()];print('1 回目と違う列',same)
sg=np.where(t.side=='買い',1,-1);nk=t.K33=='○'
b=(sg*(t.now-t.K33_neck_px)*100);ins=nk&(b<-0.05)
print('K33○',int(nk.sum()),'首の内側',int(ins.sum()),'状態',t[nk].pat_state.value_counts(dropna=False).to_dict())
print('高さ<15 の K33○',int((nk&(t.pat_height_pips<15)).sum()))
print('B○ の中身',t[t.B=='○'].pat_by.value_counts().to_dict(),'B○ で今が内側',int(((t.B=='○')&(t.now_beyond_pips<-0.05)).sum()))
for w in('h4_h1','h1_h1'):
    who=t[f'who_{w}'].fillna('').astype(str);n=who.str.len();drop=who.str.contains('B')&(t.now_beyond_pips<-0.05)
    print(w,'K29',int((n==3).sum()),'→',int(((n-drop)==3).sum()),' K30>=2',int((n>=2).sum()),'→',int(((n-drop)>=2).sum()))
d=(t[ins].now-t[ins].K33_neck_px).abs()*100;print('内側の深さ',d.describe().round(1).to_dict(),'15分足ATRの倍',(d/t[ins].atr15_pips).describe().round(2).to_dict())
