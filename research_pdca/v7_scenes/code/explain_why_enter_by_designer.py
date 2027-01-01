"""実験。観測専用 / READY通知不可 / 売買未使用。所有者 M718「なんでここで入るの？」への絵。R0138 でプログラムが見た 4 つの出来事を描く。入った後は描かない。"""
import sys; sys.path.insert(0, 'scripts')
import picture_gate
import pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['font.family'] = ['IPAGothic']
D = 'research_pdca/v7_scenes/tables/'; g = lambda f: pd.read_csv(D + f, comment='#', low_memory=False).set_index('id').loc['R0138']
t, e, v = g('step_cy_trades.csv.gz'), g('step_bj_e2.csv.gz'), g('step_bn_events.csv.gz')
T = pd.Timestamp(t['入る時刻_utc']); ok, _, _, q = picture_gate.check(1, t['入る値段'], t['損切り'], t['利確']); assert ok
import glob
f = [x for x in glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_2022*.csv.gz')]
m = pd.concat([pd.read_csv(x, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose']) for x in f]); m['t'] = pd.to_datetime(m.DateTime, format='%m/%d/%Y %H:%M:%S.%f')
m = m[(m.t < T) & (m.t >= T - pd.Timedelta(minutes=95))].drop_duplicates('t').sort_values('t').set_index('t')
fig, a = plt.subplots(figsize=(11, 7), dpi=130); X = lambda s: m.index.searchsorted(pd.Timestamp(s))
for i, r in enumerate(m.itertuples()):
    c = '#d62728' if r.BidClose >= r.BidOpen else '#1f77b4'; a.plot([i, i], [r.BidLow, r.BidHigh], color=c, lw=.8); a.bar(i, abs(r.BidClose - r.BidOpen) or .002, bottom=min(r.BidOpen, r.BidClose), color=c, width=.7)
n = len(m); L = float(v.line_px); E = float(t['入る値段'])
a.axhline(L, color='#ff7f0e', lw=2.5); a.text(0, L - .022, f'見ている線 {L:.3f}', color='#c45f00', fontsize=14)
a.axhline(E, color='k', lw=1.5); a.text(0, E + .008, f'プログラムが買った所 {E:.3f}', fontsize=14)
def p(x, y, s, dx, dy): a.annotate(s, (x, y), (x + dx, y + dy), fontsize=13, ha='center', arrowprops=dict(arrowstyle='->', lw=1.6), bbox=dict(fc='white', ec='#999'))
p(X(v.brk_t), L, '① 線を上に抜けた', -12, -.10); p(X(e.e2_bottom_t), e.e2_bottom_px, '② 線まで戻って止まった\n(本当はこのあたりで買いたい)', -6, -.10)
p(X(e.e2_peak_t), e.e2_peak_px, '③ もう上がってしまった', -18, .05)
a.annotate('', (n + 3, E), (n + 3, L), arrowprops=dict(arrowstyle='<->', color='#9b1414', lw=2.2)); a.text(n + 4, (E + L) / 2, f'線から\n{float(t["線からの離れ_pips"]):.0f} pips\n離れた\n=遅い', color='#9b1414', fontsize=15, va='center')
a.plot(n, E, marker='D', color='k', ms=9); a.text(n - 1, E + .022, '④ ここで買う', ha='right', fontsize=14)
a.set_xlim(-2, n + 16); a.set_ylim(min(m.BidLow.min(), L - .14) - .01, E + .09); k = list(range(0, n, 15)); a.set_xticks(k); a.set_xticklabels([(m.index[i] + pd.Timedelta(hours=9)).strftime('%H:%M') for i in k])
a.set_title('なぜここで買ったのか → 遅れて追いかけている。悪い場面\n実験・観測専用 / READY通知不可 / 売買未使用(R0138、ドル円 1 分足、2022-09-12 日本時間)', fontsize=13)
plt.tight_layout(); plt.savefig('docs/research/v7_scenes/step_cy/SETSUMEI_NAZE.png')
