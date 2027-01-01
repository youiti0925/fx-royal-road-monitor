"""実験。観測専用 / READY通知不可 / 売買未使用。K48・K49・K50 の組み立てを、今の表の部品の答えから設計者が別に作り直して照らす。勝ち負けは見ない。"""
import pandas as pd
i=pd.read_csv('research_pdca/v7_scenes/tables/step_bm_items.csv.gz',comment='#',low_memory=False,dtype=str)
P=['上の足の向き','ダウの形','支え・抵抗','型','ローソク足','指標','ファンダ','損切りの位置']
x=i[['K47_'+p for p in P]];bad=(x=='×').any(axis=1)
print('K48 合わないが有るのに×でない',int((bad&(i.K48!='×')).sum()),'合わないが無いのに×',int((~bad&(i.K48=='×')).sum()))
n=(i[['K49_'+p for p in('ダウ','線','平均線','オシレーター','値動き')]]=='○').sum(axis=1);print('K49 3軸以上と○の違い',int(((n>=3)!=(i.K49=='○')).sum()))
Q=[c for c in i if c.startswith('K50_') and not c.endswith('_reason') and c[4:6] in('1 ','2 ','3 ','5 ','6 ')]
print('K50 問',len(Q),'全部○と○の違い',int(((i[Q]=='○').all(axis=1)!=(i.K50=='○')).sum()))
