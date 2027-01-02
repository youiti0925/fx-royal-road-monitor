"""実験。観測専用。AI(設計)が step_cd_trades を元の表と突き合わせ、重ねない決まり(前の回が終わってから次)を 1 分足から作り直す。勝ち負けは数えない・出さない。"""
import pandas as pd,sys
sys.path.insert(0,'research_pdca/v7_scenes/code')
D='research_pdca/v7_scenes/tables/'
R=lambda f:pd.read_csv(D+f,comment='#',dtype=str,keep_default_na=False).set_index('id')
t=R('step_cd_trades.csv.gz');p=R('step_bp_main.csv');e=R('step_bn_events.csv.gz');a=R('step_bm3_items.csv.gz');z=R('step_bm3_items_tri.csv.gz')
print('行',len(t),len(p),'id同じ',set(t.index)==set(p.index),list(t.columns))
tri=[i for i in t.index if i.startswith('BL')];li=[i for i in t.index if not i.startswith('BL')]
for k in [c for c in t.columns if len(c)==3 and c[0]=='K' and c[1:].isdigit()]:
    d=(t.loc[li,k]!=a.loc[li,k]).sum()+(t.loc[tri,k]!=z.loc[tri,k]).sum()
    if d:print('違い',k,d,t.loc[li,k].value_counts().to_dict())
for c in p.columns:
    if c in t and (t[c]!=p.reindex(t.index)[c]).any():print('元の表と違う',c,int((t[c]!=p.reindex(t.index)[c]).sum()))
c='held_same_side_with_tri';print(c,t[c].value_counts().to_dict() if c in t else '')
# 重ねない決まりの作り直し:同じ向きの分を持っている間の行は「重ね」。前の回が終わった時刻だけを使い、損切りか利確かは出さない。
import royal_engine_by_designer as E
import numpy as np
g=E.Engine();x=t.copy();x['T']=pd.to_datetime(x['入る時刻_utc']);x=x.sort_values('T',kind='stable')
for how in('主の回だけが分を持つ','全部の行が分を持つ'):
    free={};out={}
    for i,r in x.iterrows():
        s=1 if r['向き']=='買い' else -1;k=int(np.searchsorted(g.t,np.datetime64(r['T']),'left'));held=s in free and r['T']<free[s]
        out[i]='○' if held else '×'
        if held and how[0]=='主':continue
        end=pd.Timestamp(g.t[g.sim(s,k,float(r['損切り']),float(r['利確']))[1]]);free[s]=max(end,free.get(s,end))
    o=pd.Series(out);d=o.index[o!=x[c]];print(how,o.value_counts().to_dict(),'違い',len(d),list(d[:6]))
