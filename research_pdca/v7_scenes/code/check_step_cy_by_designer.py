"""実験。観測専用 / READY通知不可 / 売買未使用。手順CYの利確を、係の関数を使わずに作り直して比べる。山谷・越えたか・キリ番は、ここで書いた式。足の並びだけ共通の読み込みを使う。勝ち負けは計算しない。"""
import importlib.util, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]
def ld(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A = ld('a', H / 'code/step_ba_table.py'); m1, c, d = A.load()
t = pd.read_csv(H / 'tables/step_cy_trades.csv.gz', comment='#', low_memory=False)
old = pd.read_csv(H / 'tables/step_cv_trades.csv.gz', comment='#', low_memory=False).set_index('id')
e5 = d.end['M5']; c5 = d.arr['M5'][3]; e1 = d.end['H1']; c1 = d.arr['H1'][3]; eD = d.end['D']; cD = d.arr['D'][3]
piv = {}
for tf, k in (('D', 5), ('W', 2), ('H4', 5), ('H1', 5), ('H1', 2)):
    for s, j in ((1, 1), (-1, 2)):
        v = s * d.arr[tf][j]; n = len(v)
        piv[tf, k, s] = np.array([i for i in range(k, n - k) if v[i] >= v[i - k:i + k + 1].max()])
cc = {s: {} for s in (1, -1)}
def alive(tf, i, px, s, T):
    te = d.end[tf][i]; a = np.searchsorted(e5, te, 'right'); b = np.searchsorted(e5, T, 'right')
    if b > a and (s * (c5[a:b] - px)).max() >= .01 - 1e-6: return False
    if te < e5[0]:
        a = np.searchsorted(e1, te, 'right'); b = np.searchsorted(e1, min(T, e5[0]), 'right')
        if b > a and (s * (c1[a:b] - px)).max() >= .01 - 1e-6: return False
    if te < e1[0]:  # 1 時間足も無い昔は、日足の終値で越えたかを見る
        a = np.searchsorted(eD, te, 'right'); b = np.searchsorted(eD, min(T, e1[0]), 'right')
        if b > a and (s * (cD[a:b] - px)).max() >= .01 - 1e-6: return False
    return True
bad = []; near = 0; side = 0
for r in t.itertuples():
    s = 1 if r.向き == '買い' else -1; T = np.datetime64(pd.Timestamp(r.入る時刻_utc).tz_localize(None), 'ns'); E = float(r.入る値段); best = None
    n = np.searchsorted(d.end['D'], T, 'right'); nw = np.searchsorted(d.end['W'], T, 'right')
    for tf, k, N, last in (('D', 5, n, 800), ('W', 2, nw, 200)):
        for q in (1, -1):
            P = piv[tf, k, q]; P = P[(P + k < N) & (P >= N - last + k)]
            x = np.round(d.arr[tf][1 if q > 0 else 2][P], 3); x = x[s * (x - E) > 5e-4]
            if len(x): z = x[np.argmin(s * x)]; best = z if best is None or s * (best - z) > 0 else best
    k_ = np.floor(E + 5e-4) + 1 if s > 0 else np.ceil(E - 5e-4) - 1
    a = np.searchsorted(e5, T - np.timedelta64(24, 'h'), 'right'); b = np.searchsorted(e5, T, 'right')
    while True:
        g = np.sign(np.round(c5[a:b] - k_, 6)); g = g[g != 0]
        if (np.diff(g) != 0).sum() < 2: break
        k_ += s
    best = k_ if best is None or s * (best - k_) > 0 else best
    for tf, k, back in (('H1', 5, None), ('H1', 2, 500), ('H4', 5, None), ('D', 5, None)):
        N = np.searchsorted(d.end[tf], T, 'right'); P = piv[tf, k, s]; P = P[P + k < N]
        if back: P = P[P >= N - back]
        x = np.round(d.arr[tf][1 if s > 0 else 2][P], 3); w = (s * (x - E) > 5e-4) & (s * (best - x) > 1e-6)
        for i, px in sorted(zip(P[w], x[w]), key=lambda q: s * q[1]):
            if alive(tf, i, px, s, T): best = px; break
    if abs(best - float(r.利確)) > 1e-6: bad.append((r.id, r.向き, T, E, float(r.利確), round(float(best), 3)))
    if r.id in old.index and (abs(old.at[r.id, '入る値段'] - E) > 1e-6 or abs(old.at[r.id, '損切り'] - r.損切り) > 1e-6): side += 1
print('行', len(t), '利確の違い', len(bad), '入る所・損切りが前と違う', side)
for q in bad[:15]: print(q)
s = t.向き.map({'買い': 1, '売り': -1}); rr = s * (t.利確 - t.入る値段) / (s * (t.入る値段 - t.損切り))
L = t.CY != '落ちた'; print('残る行で2倍未満(0.1pips丸めの外)', int((rr[L] < 1.985).sum()), '残る', int(L.sum()), rr[L].min())
