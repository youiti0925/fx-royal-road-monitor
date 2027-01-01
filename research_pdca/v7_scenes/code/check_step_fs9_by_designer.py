"""AI(設計者)の別計算。fs9 = fs6 の答え+新しい型の名前だけ、を照らす。勝ち負けは読まない。"""
import re, pandas as pd
T = __file__.rsplit('/code/', 1)[0] + '/tables/'
rd = lambda f: pd.read_csv(T + f, dtype=str, keep_default_na=False, comment='#').set_index('id')
a, b = rd('step_fs6_cols.csv.gz'), rd('step_fs9_cols.csv.gz').reindex(rd('step_fs6_cols.csv.gz').index)
N = ['対称三角', '上昇三角', '下降三角', '上昇ウェッジ', '下降ウェッジ', '上昇チャネル', '下降チャネル', '平行']
pat = re.compile('|'.join(N)); bad = 0
for c in a.columns:
    d = a[c] != b[c]; only = [(pat.sub('#', x) == pat.sub('#', y)) for x, y in zip(a[c][d], b[c][d])]
    if d.sum(): print(c, '変わった', int(d.sum()), '名前以外の違い', len(only) - sum(only), [(x[:60], y[:60]) for x, y, o in zip(a[c][d], b[c][d], only) if not o][:2]); bad += len(only) - sum(only)
ty = b.K38_理由.str.extract(r'見る型=([^(（]+)')[0].fillna('')
nm = b.K38_name.str.replace(r'[(（].*', '', regex=True)
x = ty != nm; print('名前の欄と理由の型', '違い', int(x.sum()), pd.Series(list(zip(ty[x], b.K38_name[x]))).value_counts().head(12).to_dict())
UP, DN = ('二つの底', '三つの底', '逆三尊', '下降ウェッジ', '上昇三角'), ('二つの山', '三つの山', '三尊', '上昇ウェッジ', '下降三角')
m = rd('step_dw7_main.csv.gz').reindex(b.index)
print(pd.crosstab(nm, b['K38_型の向き'])); print(pd.crosstab([b['K38_型の向き'], m['向き']], b['K38_入る向きと型の向きが同じ']))
print('前の欄が理由と違った', int((b['K38_name_前'].str.replace(r'[(（].*', '', regex=True) != ty).sum()), 'まとめ: 名前以外の違い', bad)
