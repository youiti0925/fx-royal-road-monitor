"""実験。観測専用 / READY通知不可 / 売買未使用。所有者 M716 への説明の絵。本当の場面 1 つで「利確が損切りの 2 倍」の意味を描く。入った後の値動きは描かない。"""
import sys, glob
sys.path.insert(0, 'scripts')
import picture_gate
import pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['font.family'] = ['IPAGothic', 'Noto Sans CJK JP', 'IPAPGothic', 'TakaoGothic']
t = pd.read_csv('research_pdca/v7_scenes/tables/step_cy_trades.csv.gz', comment='#', low_memory=False).set_index('id').loc['R0138']
T = pd.Timestamp(t['入る時刻_utc']).tz_localize(None); E, S, P, old = (float(t[k]) for k in ('入る値段', '損切り', '利確', '利確_old'))
ok, _, _, q = picture_gate.check(1, E, S, P); assert ok and t['向き'] == '買い'
L = []
for f in glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz'):
    m = pd.read_csv(f, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose']); m['t'] = pd.to_datetime(m.DateTime, format='%m/%d/%Y %H:%M:%S.%f'); L.append(m[(m.t < T) & (m.t >= T - pd.Timedelta(hours=8)) & (m.t < '2024-02-01')])
m = pd.concat(L).drop_duplicates('t').sort_values('t').set_index('t')
b = m.groupby(m.index.floor('5min')).agg(o=('BidOpen', 'first'), h=('BidHigh', 'max'), l=('BidLow', 'min'), c=('BidClose', 'last')); n = len(b)
fig, a = plt.subplots(figsize=(11, 7.4), dpi=130)
for i, r in enumerate(b.itertuples()):
    col = '#d62728' if r.c >= r.o else '#1f77b4'; a.plot([i, i], [r.l, r.h], color=col, lw=.8); a.bar(i, abs(r.c - r.o) or .002, bottom=min(r.o, r.c), color=col, width=.7)
x = n + 2; w = n * .42; up, dn = round((P - E) * 100, 1), round((E - S) * 100, 1)
a.bar(x + w / 2, P - E, bottom=E, width=w, color='#2ca02c', alpha=.22); a.bar(x + w / 2, S - E, bottom=E, width=w, color='#d62728', alpha=.22)
a.text(x + w / 2, (P + E) / 2, f'当たったら\n+{up} pips\n(1 万通貨で +{up*100:,.0f} 円)', ha='center', va='center', fontsize=15, color='#176117')
a.text(x + w / 2, (S + E) / 2, f'外れたら\n−{dn} pips\n(1 万通貨で −{dn*100:,.0f} 円)', ha='center', va='center', fontsize=15, color='#9b1414')
for p, c, s in ((P, '#2ca02c', f'利確 {P:.3f}(ここまで上がったら、もうけて終わる)'), (E, 'k', f'買う所 {E:.3f}'), (S, '#d62728', f'損切り {S:.3f}(ここまで下がったら、あきらめて終わる)')):
    a.axhline(p, color=c, lw=1.8); a.text(1, p + .012, s, color=c, fontsize=13)
a.axhline(old, color='#888', lw=1.5, ls='--'); a.text(1, old + .012, f'前のプログラムの利確 {old:.3f}(買う所より下=もう過ぎた値段)', color='#555', fontsize=12)
a.set_xlim(-1, x + w + 1); a.set_ylim(min(S, b.l.min()) - .08, P + .1); k = list(range(0, n, 24)); a.set_xticks(k); a.set_xticklabels([(b.index[i] + pd.Timedelta(hours=9)).strftime('%m/%d %H:%M') for i in k])
a.set_title(f'{up} ÷ {dn} = {picture_gate.ratio_text(q) if hasattr(picture_gate,"ratio_text") else str(int(q*100)/100)+" 倍"}  ← 「利確が損切りの 2 倍に届く」\n実験・観測専用 / READY通知不可 / 売買未使用(R0138、ドル円 5 分足、日本時間。買う時刻まで)', fontsize=13)
plt.tight_layout(); plt.savefig('docs/research/v7_scenes/step_cy/SETSUMEI_2BAI.png'); print(T, up, dn, q, n)
