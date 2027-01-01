"""実験。観測専用 / READY通知不可 / 売買未使用。BF の「ずれ」の数を、項目の理由の文から別に数え直す(勝ち負けは無い)。"""
import pandas as pd, glob, sys
D='research_pdca/v7_scenes/tables/'
fs=sys.argv[1:]
t=pd.concat([pd.read_csv(D+f,comment='#',low_memory=False) for f in fs],ignore_index=True);print(len(t));
if 'cols' in globals() or True:print([c for c in t.columns if c[:3] in('K08','K15','K25','K06','K34','K38') or not c.startswith('K')])
up=(t.side=='買い')
def g(k,pat):return t[k+'_why'].astype(str).str.extract(pat)[0]
k8=t.K08=='○'
for nm in('日足','4時間'):
    f=g('K08',nm+' 流れ(上|下|様子見)');s=g('K08',nm+r' 流れ\S*?・形(上|下|レンジ|崩れた)')
    bad=((f=='下')&up)|((f=='上')&~up);bs=((s=='下')&up)|((s=='上')&~up)
    print('K08○',int(k8.sum()),nm,'流れが逆',int((k8&bad).sum()),'形が逆',int((k8&bs).sum()))
f15=g('K15',r'流れ (上|下|様子見)');print('K15○',int((t.K15=='○').sum()),t.K15_why.iloc[0])
print('K25○',int((t.K25=='○').sum()),t[t.K25=='○'].K25_why.iloc[:3].tolist())
w=t.K25_why.astype(str);u=w.str.extract(r'上の線=(\S+)')[0];l=w.str.extract(r'下の線=(\S+)')[0]
same=np.where(up,u,l) if 'np' in globals() else None
import numpy as np
same=pd.Series(np.where(up,u,l));oth=pd.Series(np.where(up,l,u));o=t.K25=='○'
no=same.isin(['抜けていない','抜け失敗']);print('K25○で入る側の線が抜けていない・失敗',int((o&no).sum()),same[o].value_counts().to_dict())
s=(t.K06_why.astype(str));print('K06×の向き',t[t.K06=='×'].side.value_counts().to_dict())
