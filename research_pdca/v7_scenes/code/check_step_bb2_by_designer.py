"""実験。観測専用 / READY通知不可 / 売買未使用。BB2 の「線の元の側へ入った深さ」「5分足の ATR」「押し返し」を、1分足から別に計算し直す(勝ち負けは無い)。線の値段が動かない行だけ(水平・首)。"""
import glob
import numpy as np
import pandas as pd
D = 'research_pdca/v7_scenes/tables/'
b = pd.read_csv(D + 'step_bb2_rows.csv.gz', comment='#', low_memory=False).set_index('id')
a = pd.concat([pd.read_csv(f'{D}step_ba_{s}.csv.gz', comment='#', low_memory=False) for s in ('halfyear', '2y_extra')]).set_index('id').loc[b.index]
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz') + glob.glob('data/ohlc/fxcm_m1_gapfill/USDJPY_m1_202[234]*.csv.gz'))]); c = m.columns[0]
m = m[m[c].astype(str) < '2024-02-01']; m[c] = pd.to_datetime(m[c], utc=True, format='mixed'); m = m.drop_duplicates(c).sort_values(c).set_index(c)
g = m.groupby(m.index.floor('5min')); q = pd.DataFrame(dict(o=g.BidOpen.first(), h=g.BidHigh.max(), l=g.BidLow.min(), c=g.BidClose.last()))
E = q.index + pd.Timedelta(minutes=5); o, h, l, cl = (q[k].values for k in 'ohlc')
pc = np.r_[cl[0], cl[:-1]]; atr = pd.Series(np.maximum(h, pc) - np.minimum(l, pc)).ewm(alpha=1 / 14, adjust=False).mean().values * 100
j1 = E.searchsorted(pd.to_datetime(b.time_utc, utc=True)); flat = ~b.line_key.str.startswith('斜め').values
ok = flat & b.k24_touch_t.notna().values; j0 = E.searchsorted(pd.to_datetime(b.k24_touch_t.fillna(b.time_utc), utc=True))
sg = np.where(b.side == '買い', 1, -1); L = a.line_now.values
print('行', len(b), '線が動かない行', int(ok.sum()), 'ATR(5分足)の差 0.1pips 超', int((abs(atr[j1] - b.atr_m5_pips.values) > .1).sum()), '最大の差', round(float(abs(atr[j1] - b.atr_m5_pips.values).max()), 2))
P = np.full(len(b), np.nan); rows = []
for n in np.flatnonzero(ok):
    s = slice(j0[n], j1[n] + 1); near = l[s] if sg[n] > 0 else h[s]; P[n] = max(0, (sg[n] * (L[n] - near)).max() * 100)
    w = {}
    for r in (0., .5, 1.):                     # 触れた足から返した足までのどれかが、線側にひげ(実体の r 倍以上)・終値が入る側・入る色
        k = np.arange(s.start, s.stop); body = sg[n] * (cl[k] - o[k]); wick = sg[n] * (np.where(sg[n] > 0, np.minimum(o[k], cl[k]), np.maximum(o[k], cl[k])) - (l[k] if sg[n] > 0 else h[k]))
        near_ok = sg[n] * ((l[k] if sg[n] > 0 else h[k]) - L[n]) <= .25 * atr[j1[n]] / 100
        w[r] = bool((near_ok & (body > 1e-9) & (wick >= max(r, 1e-9) * np.maximum(body, 1e-9)) & (wick > 1e-9) & (sg[n] * (cl[k] - L[n]) > 0)).any())
    rows.append((b.index[n], b.k24_reject.iloc[n], *w.values()))
d = abs(P - b.k43_pierce_pips.values)[ok]; print('入った深さの差 0.15pips 超', int((d > .15).sum()), '/', int(ok.sum()))
r = pd.DataFrame(rows, columns=['id', 'k24_reject', 'w0', 'w05', 'w1'])
for k in ('w0', 'w05', 'w1'): print('返した足まで見る・ひげの最低', k, pd.crosstab(r.k24_reject, r[k]).to_dict())
x = b.k24_reject_wick_body.dropna(); print('今の押し返し ○', len(x), 'ひげが実体の 0.3 倍未満', int((x < .3).sum()), '0.5 倍未満', int((x < .5).sum()), '1 倍以上', int((x >= 1).sum()))
p = b.k43_peak_is_back_bar == '○'; print('一番離れた所が返した足', int(p.sum()), 'その中で深さ○(場面の足) move', int((b.k43_depth_ok_move_scene[p] == '○').sum()), 'movepre', int((b.k43_depth_ok_movepre_scene[p] == '○').sum()))
for k in ('movepre', 'pierce'): print('深さと回数の両方○', k, int(((b[f'k43_depth_ok_{k}_scene'] == '○') & (b.k43_returns_ok == '○')).sum()))
