# -*- coding: utf-8 -*-
"""手順TW3 の別の目の計算し直し(文だけから)。観測専用。勝ち負けは読まない・計算しない。
読む物: MOMENTUM_EXIT_PLAN.md の TW、draft_count/PREREG_clean.md。照らす表: tables/step_tw3_plans.csv.gz。
線の点は tables/step_fz5_tri_dump.csv.gz。出力は引数のフォルダだけ。
1分足は fxcm_m1(2022-2024。2024-02-01 以降は捨てる)と、PREREG の「日足・週足は2015年から、
1時間足・4時間足の山谷は2021年も」のために fxcm_m1_old(2015-2021)。"""
import sys, random
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[3]
V7 = ROOT / 'research_pdca/v7_scenes'
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
EXCL = set('X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256'.split())
END = pd.Timestamp('2024-02-01')
EPS = 1e-9
NS = lambda s: np.asarray(s, dtype='datetime64[ns]').astype('int64')
MIN = 60 * 10**9

def load():
    fs = [ROOT / f'data/ohlc/fxcm_m1_old/USDJPY_m1_{y}.csv.gz' for y in range(2015, 2022)]
    fs += [ROOT / f'data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz' for y in (2022, 2023, 2024)]
    out = []
    for f in fs:
        d = pd.read_csv(f, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
        d['t'] = pd.to_datetime(d.pop('DateTime'), format='%m/%d/%Y %H:%M:%S.%f')
        out.append(d[d.t < END])
    d = pd.concat(out).drop_duplicates('t').sort_values('t')
    d.columns = ['o', 'h', 'l', 'c', 't']
    return d.reset_index(drop=True)

class Bars:
    def __init__(s, m, key, end_of):
        g = m.groupby(key, sort=True).agg(o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))
        s.e = NS(end_of(g.index))
        s.h, s.l, s.c = g.h.values, g.l.values, g.c.values
    def n(s, T):  # 終わりが T 以下の本数
        return int(np.searchsorted(s.e, T, 'right'))

def swings(h, L, R, strict_left):
    n = len(h); ok = np.zeros(n, bool); ok[L:n - R] = True
    for k in range(1, L + 1):
        prev = np.r_[np.full(k, np.inf), h[:-k]]
        ok &= (h > prev + EPS) if strict_left else (h >= prev - EPS)
    for k in range(1, R + 1):
        nxt = np.r_[h[k:], np.full(k, np.inf)]
        ok &= h >= nxt - EPS
    return np.flatnonzero(ok)

m = load()
t = m.t
def intr(freq, off='0h'):
    o = pd.Timedelta(off)
    key = (t - o).dt.floor(freq) + o
    return Bars(m, key, lambda ix: ix + pd.Timedelta(freq))
m5all = intr('5min')
m5 = intr('5min'); k0 = np.searchsorted(m5.e, NS([np.datetime64('2022-02-11T00:00')])[0], 'right')
for a in 'ehlc': setattr(m5, a, getattr(m5, a)[k0:])
m15 = intr('15min'); k1 = np.searchsorted(m15.e, NS([np.datetime64('2022-02-11T00:00')])[0], 'right')
for a in 'ehlc': setattr(m15, a, getattr(m15, a)[k1:])
m21 = t >= pd.Timestamp('2021-01-01')
def intr21(freq, off):
    o = pd.Timedelta(off); mm = m[m21]
    return Bars(mm, (mm.t - o).dt.floor(freq) + o, lambda ix: ix + pd.Timedelta(freq))
h1 = intr21('1h', '0h'); h4 = intr21('4h', '2h')
# 日足 22:00 区切り。土日に入る分は月曜へ(文に無い)
day = (t + pd.Timedelta('2h')).dt.floor('D')
wd = day.dt.weekday
day = day + pd.to_timedelta(np.where(wd == 5, 2, np.where(wd == 6, 1, 0)), unit='D')
d1 = Bars(m, day, lambda ix: ix - pd.Timedelta('2h') + pd.Timedelta('1D'))
week = day - pd.to_timedelta(day.dt.weekday, unit='D')
w1 = Bars(m, week, lambda ix: ix + pd.Timedelta('4D') + pd.Timedelta('22h'))
m1s, m1l, m1h = NS(t), m.l.values, m.h.values
START5 = m5.e[0]

def exceeded(B, i, px, sgn, nB, T, kind_close_tf=True):
    """山(sgn=+1)/谷(-1) がもう越えられたか。同じ足の終値 1pip 超、か 5分足(昔は1時間足)終値 1pip 以上。"""
    seg = B.c[i + 1:nB]
    if len(seg) and np.max(sgn * (seg - px)) > 0.01 + EPS: return True
    after = B.e[i]
    a = np.searchsorted(m5all.e, after, 'right'); b = np.searchsorted(m5all.e, T, 'right')
    # 5分足がある所
    a5 = max(a, np.searchsorted(m5all.e, START5, 'left'))
    if b > a5 and np.max(sgn * (m5all.c[a5:b] - px)) >= 0.01 - EPS: return True
    if after < START5:
        a1 = np.searchsorted(h1.e, after, 'right'); b1 = np.searchsorted(h1.e, min(T, START5), 'right')
        if b1 > a1 and np.max(sgn * (h1.c[a1:b1] - px)) >= 0.01 - EPS: return True
    return False

SW = {}
def sw(name, B, sgn, L, R, strict):
    k = (name, sgn, L, R, strict)
    if k not in SW: SW[k] = swings(B.h if sgn > 0 else -B.l, L, R, strict)
    return SW[k]

def walls(E, sgn, T):
    """(値段, 種類) のうち E の先(0.05pips 超)で一番近い物"""
    best = [np.inf, None]
    def dist(px): return sgn * (px - E)
    def scan(name, B, sgns, L, R, strict, lo, hi, need_unbroken):
        nB = B.n(T)
        for s2 in sgns:
            idx = sw(name, B, s2, L, R, strict)
            idx = idx[(idx + R <= nB - 1) & (idx >= lo(nB)) & (idx < hi(nB))]
            px = (B.h if s2 > 0 else B.l)[idx]
            dd = dist(px)
            sel = np.flatnonzero((dd > 0.0005 + EPS) & (dd < best[0]))
            for j in sel[np.argsort(dd[sel], kind='stable')]:
                if dd[j] >= best[0]: break
                if need_unbroken and exceeded(B, idx[j], px[j], sgn, nB, T): continue
                best[0], best[1] = dd[j], name; break
    allr = lambda n: 0; top = lambda n: n
    scan('1時間足の山谷', h1, [sgn], 5, 5, True, allr, top, True)
    scan('4時間足の山谷', h4, [sgn], 5, 5, True, lambda n: n - 600, top, True)
    scan('日足の山谷', d1, [sgn], 5, 5, True, allr, top, True)
    scan('1時間足の小さい山谷', h1, [sgn], 2, 2, False, lambda n: n - 500, top, True)
    scan('日足800本', d1, [1, -1], 5, 5, False, lambda n: n - 800, top, False)
    scan('週足200本', w1, [1, -1], 2, 2, False, lambda n: n - 200, top, False)
    # 200本より昔の週足
    nW = w1.n(T)
    idx = sw('w', w1, sgn, 5, 5, False)
    idx = idx[(idx + 5 <= nW - 1) & (idx < nW - 200)]
    thisw0 = w1.e[nW - 1] if nW else 0
    a = np.searchsorted(m5all.e, thisw0, 'right'); b = np.searchsorted(m5all.e, T, 'right')
    for i in idx:
        px = (w1.h if sgn > 0 else w1.l)[i]; dd = dist(px)
        if not (0.0005 + EPS < dd < best[0]): continue
        seg = np.r_[w1.c[i + 1:nW], m5all.c[a:b]]
        if len(seg) and np.max(sgn * (seg - px)) > 0.01 + EPS: continue
        best[0], best[1] = dd, '昔の週足'
    # 1円ちょうど
    a = np.searchsorted(m5all.e, T - 24 * 60 * MIN, 'right'); b = np.searchsorted(m5all.e, T, 'right')
    cl = m5all.c[a:b]
    r = np.floor(E + 0.0005) + 1 if sgn > 0 else np.ceil(E - 0.0005) - 1
    while True:
        s = np.sign(np.round(cl - r, 6)); s = s[s != 0]
        cross = int((s[1:] != s[:-1]).sum()) if len(s) > 1 else 0
        if cross < 3: break
        r += sgn
    if 0.0005 < dist(r) < best[0]: best[0], best[1] = dist(r), '1円ちょうど'
    return (E + sgn * best[0], best[1])

def analyse(r, xoff):
    """xoff=0: 線の値段は最後に閉じた足の番号。xoff=1: その次(作りかけ)の番号"""
    B = m5 if r['三角の足'] == 'M5' else m15
    T = NS([np.datetime64(r['見つけた時刻_utc'])])[0]
    n = B.n(T); x = n - 1 + xoff
    ln = {}
    for k, nm in (('up', '上'), ('down', '下')):
        i1, i2 = int(r[nm + '1_番号']), int(r[nm + '2_番号'])
        p1, p2 = float(r[nm + '1_値段']), float(r[nm + '2_値段'])
        ln[k] = (i1, p1, (p2 - p1) / (i2 - i1))
    val = lambda k, xx: ln[k][1] + ln[k][2] * (xx - ln[k][0])
    left = max(ln['up'][0], ln['down'][0])
    ds = ln['down'][2] - ln['up'][2]
    cross = left + (val('up', left) - val('down', left)) / ds if ds > 0 else np.nan
    u, d = val('up', x), val('down', x)
    close = B.c[n - 1]
    o = {'up_線': u, 'down_線': d, 'up_傾き': ln['up'][2], 'down_傾き': ln['down'][2], '本数': cross - (n - 1),
         '間': '○' if d < close < u else '×', '上下': '○' if u > d else '×', 'close': close}
    n5 = m5.n(T)
    for k, sgn in (('up', 1), ('down', -1)):
        E = u if k == 'up' else d
        arr = m5.l if sgn > 0 else m5.h          # 買いは谷、売りは山
        idx = sw('m5s', m5, -sgn, 2, 2, False)
        idx = idx[idx + 2 <= n5 - 1]
        stop = np.nan; j0 = None
        for j in idx[::-1]:
            # 山谷の足の所の線の値段: 5分足が閉じる時刻より前に閉じた三角の足の本数
            xj = int(np.searchsorted(B.e, m5.e[j], 'left'))
            if sgn * (arr[j] - val(k, xj)) < -EPS: j0 = j; break
        if j0 is not None:
            px = arr[j0]
            a = np.searchsorted(m1s, m5.e[j0], 'left'); b = np.searchsorted(m1s, T - MIN, 'right')
            seg = (m1l if sgn > 0 else m1h)[a:b]
            if len(seg):
                ext = seg.min() if sgn > 0 else seg.max()
                if sgn * (ext - px) < -EPS: px = ext
            stop = px - sgn * 0.01
        tg, kind = walls(E, sgn, T)
        risk = sgn * (E - stop)
        rr = sgn * (tg - E) / risk if risk > EPS else np.nan
        o.update({k + '_損切り': stop, k + '_利確': tg, k + '_種類': kind, k + '_倍率': rr,
                  k + '_2倍': '○' if rr >= 2 - 1e-9 else '×'})
    return o

def main():
    src = pd.read_csv(V7 / 'tables/step_fz5_tri_dump.csv.gz', comment='#')
    tab = pd.read_csv(V7 / 'tables/step_tw3_plans.csv.gz', comment='#')
    print('元', len(src), '表', len(tab), '表の重複id', tab.id.duplicated().sum())
    want = set(src.id) - EXCL
    print('足りない', sorted(want - set(tab.id)), '余分', sorted(set(tab.id) - want), '除いた', sorted(set(src.id) & EXCL))
    # (2) 点
    bad_pt, bad_conf, bad_swing, same_t = [], [], [], 0
    for _, r in src[src.id.isin(want)].iterrows():
        B = m5 if r['三角の足'] == 'M5' else m15
        T = NS([np.datetime64(r['見つけた時刻_utc'])])[0]; n = B.n(T)
        same_t += int(B.e[n - 1] == T)
        for nm in ('上', '下'):
            for q in ('1', '2'):
                i = int(r[nm + q + '_番号']); arr = B.h if nm == '上' else B.l
                ce = NS([np.datetime64(r[nm + q + '_閉じた時刻_utc'])])[0]
                if B.e[i] != ce or abs(arr[i] - r[nm + q + '_値段']) > 0.0006: bad_pt.append((r.id, nm + q, i, arr[i], r[nm + q + '_値段']))
                if i + 2 > n - 1: bad_conf.append((r.id, nm + q, i, n - 1))
                a = arr[i - 2:i + 3]
                if (nm == '上' and arr[i] < a.max() - EPS) or (nm == '下' and arr[i] > a.min() + EPS): bad_swing.append((r.id, nm + q))
    print('点の足/値段の不一致', len(bad_pt), bad_pt[:5], '未確定の点', len(bad_conf), bad_conf[:5], '山谷でない点', len(bad_swing), '見つけた時刻=足の終わり', same_t)
    J = tab.merge(src, on='id', suffixes=('', '_s'))
    pt = J['計画の時刻'] != J['見つけた時刻_utc']
    print('計画の時刻≠見つけた時刻', int(pt.sum()), '足の違い', int((J['線の足'] != J['三角の足']).sum()))
    res = {}
    for xoff in (0, 1):
        rows = []
        for _, r in J.iterrows():
            o = analyse(r, xoff); o['id'] = r.id; rows.append(o)
        res[xoff] = pd.DataFrame(rows).set_index('id')
        res[xoff].to_csv(OUT / f'mine_x{xoff}.csv')
        print('---- xoff', xoff)
        compare(tab.set_index('id'), res[xoff], OUT / f'diff_x{xoff}.csv')

def compare(T, M, path):
    M = M.loc[T.index]
    D = []
    def num(col, mine, tol):
        bad = ~((np.abs(T[col] - M[mine]) <= tol) | (T[col].isna() & M[mine].isna()))
        for i in T.index[bad]: D.append((i, col, T.at[i, col], M.at[i, mine]))
        print(col, '違い', int(bad.sum()))
    def flag(col, mine):
        bad = T[col].astype(str) != mine.astype(str)
        for i in T.index[bad]: D.append((i, col, T.at[i, col], mine[i]))
        print(col, '違い', int(bad.sum()))
    for k in ('up', 'down'):
        num(k + '_計画_線', k + '_線', 0.00051)
        num(k + '_線の傾き', k + '_傾き', 2e-6)
        num(k + '_計画_損切り', k + '_損切り', 0.00051)
        num(k + '_計画_利確', k + '_利確', 0.00051)
        num(k + '_計画_倍率', k + '_倍率', 0.0051)
        flag(k + '_計画_2倍以上', M[k + '_2倍'])
    num('交わるまでの本数', '本数', 2e-6)
    flag('計画の時の値段が2本の間', M['間']); flag('上の線が下の線より上', M['上下'])
    usable = pd.Series(np.where((M['間'] == '○') & (M['上下'] == '○'), '○', '×'), index=M.index)
    flag('抜ける前の計画として使える', usable)
    both = pd.Series(np.where((M['up_2倍'] == '○') & (M['down_2倍'] == '○'), '○', '×'), index=M.index)
    flag('両側の計画が2倍以上', both)
    pd.DataFrame(D, columns=['id', 'col', 'theirs', 'mine']).to_csv(path, index=False)
    print('違いのある場面', len({d[0] for d in D}))
    ids = sorted(T.index)
    s60 = random.Random(20270113).sample(ids, 60)
    bothT = sorted(T.index[T['両側の計画が2倍以上'] == '○'])
    bothM = sorted(M.index[both == '○'])
    pick = set(s60) | set(bothT) | set(bothM)
    print('乱数60', len(s60), '表の両側2倍', len(bothT), '自分の両側2倍', len(bothM), '合わせて', len(pick),
          'そのうち損切り・利確・倍率・2倍に違いのある場面', len({d[0] for d in D if d[0] in pick and any(s in d[1] for s in ('損切り', '利確', '倍率', '2倍'))}))
    for c in ('up_計画_2倍以上', 'down_計画_2倍以上', '両側の計画が2倍以上', '抜ける前の計画として使える'):
        print(' 表の○', c, int((T[c] == '○').sum()))
    print(' 自分の○ up', int((M['up_2倍'] == '○').sum()), 'down', int((M['down_2倍'] == '○').sum()), 'both', len(bothM), 'usable', int((usable == '○').sum()))

main()
