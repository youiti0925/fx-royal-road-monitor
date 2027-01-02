# 観測専用・実験。K22・K23・K57・K20 を「文と1分足」だけから作り直す(別の書き手の照らし用)。勝ち負けは読まない・数えない。
# 使い方: python3 -B step_kt_blind_line.py 出力フォルダ [trunc]
# 読む表: step_dw7_main(場面) / step_bn_events(線の行=代表の線) / scene_lines_*(同じ返しの線の行) / step_bl_tri(三角の表)
# 注意: 日足・週足は文の通り 2015 年からの物が要るので fxcm_m1_old の USDJPY 2015〜2021 も読む(全部 2022 年より前)。
import sys, os, glob
from functools import lru_cache
import numpy as np, pandas as pd

ROOT = '/home/user/fx-royal-road-monitor'
V7 = ROOT + '/research_pdca/v7_scenes'
T0 = pd.Timestamp('2022-02-11 00:00')
END = pd.Timestamp('2024-02-01 00:00')
M1 = pd.Timedelta(minutes=1)
EPS = 1e-9
NS = 'datetime64[ns]'


def rd(f):
    return pd.read_csv(V7 + '/tables/' + f, dtype=str, keep_default_na=False, comment='#')


def load_m1():
    fs = sorted(glob.glob(ROOT + '/data/ohlc/fxcm_m1_old/USDJPY_m1_20*.csv.gz'))
    fs += sorted(glob.glob(ROOT + '/data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz'))
    out = []
    for f in fs:
        d = pd.read_csv(f, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
        d.index = pd.to_datetime(d.pop('DateTime'), format='%m/%d/%Y %H:%M:%S.%f')
        d = d[d.index < END]
        d.columns = ['o', 'h', 'l', 'c']
        out.append(d)
    d = pd.concat(out).sort_index()
    return d[~d.index.duplicated()]


AGG = {'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last'}


def grp(d, key):
    return d.groupby(key, sort=True).agg(AGG)


class Bars:
    def __init__(self, df, close, atr_from=T0):
        self.o = df.o.values.astype(float); self.h = df.h.values.astype(float)
        self.l = df.l.values.astype(float); self.c = df.c.values.astype(float)
        self.t = np.asarray(close, dtype=NS)  # 閉じた時刻
        pc = np.concatenate([[np.nan], self.c[:-1]])
        tr = np.fmax(self.h, pc) - np.fmin(self.l, pc)
        self.tr = tr
        k = int(np.searchsorted(self.t, np.datetime64(atr_from, 'ns'), 'right')) if atr_from is not None else 0
        self.atr = np.full(len(tr), np.nan)
        if k < len(tr):
            t2 = tr[k:].copy(); t2[0] = self.h[k] - self.l[k]
            self.atr[k:] = pd.Series(t2).ewm(alpha=1 / 14, adjust=False).mean().values

    def n(self, T):
        return int(np.searchsorted(self.t, np.datetime64(T, 'ns'), 'right'))


def build(m):
    B = {}
    main = m[m.index >= T0]
    for nm, rule, mins in (('M5', '5min', 5), ('M15', '15min', 15)):
        g = grp(main, main.index.floor(rule))
        B[nm] = Bars(g, g.index + pd.Timedelta(minutes=mins), atr_from=None)
    # 1時間: 2022-02-11 以後 + その前(2021 の古いファイル+2022-01 から)
    pre = m[m.index >= pd.Timestamp('2021-01-01')]
    g_main = grp(main, main.index.floor('h'))
    g_pre = grp(pre, pre.index.floor('h'))
    if len(g_main):
        g_pre = g_pre[g_pre.index < g_main.index[0]]
    g = pd.concat([g_pre, g_main])
    B['H1'] = Bars(g, g.index + pd.Timedelta(hours=1))
    # 役割の帯の「はっきり離れた」用の ATR(前は直近14本の単純平均)
    b = B['H1']
    sma = pd.Series(b.tr).rolling(14, min_periods=1).mean().values
    b.atr_full = np.where(np.isnan(b.atr), sma, b.atr)

    def g4(d):
        ny = d.index.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None)
        start = (ny - pd.Timedelta(hours=1)).floor('4h') + pd.Timedelta(hours=1)
        g = grp(d, start)
        s = g.index
        g = g[~(((s.dayofweek == 4) & (s.hour >= 17)) | (s.dayofweek == 5))]
        s = g.index
        g.index = s.tz_localize('America/New_York', ambiguous=True, nonexistent='shift_forward').tz_convert('UTC').tz_localize(None)
        close = (s + pd.Timedelta(hours=4)).tz_localize('America/New_York', ambiguous=True, nonexistent='shift_forward').tz_convert('UTC').tz_localize(None)
        return g, close
    gm, cm = g4(main)
    gp, cp = g4(pre)
    if len(gm):
        keep = gp.index < gm.index[0]
        gp, cp = gp[keep], cp[keep]
    B['H4'] = Bars(pd.concat([gp, gm]), cp.append(cm))
    # 日・週: 2015 からの1時間足
    h = grp(m, m.index.floor('h'))
    day = (h.index + pd.Timedelta(hours=2)).normalize()
    wd = day.dayofweek
    day = day + pd.to_timedelta(np.where(wd == 5, -1, np.where(wd == 6, 1, 0)), unit='D')
    d = grp(h, day)
    last = m.index.max() + M1
    dc = d.index + pd.Timedelta(hours=22)
    B['D'] = Bars(d[dc <= last], dc[dc <= last], atr_from=None)
    wk = day - pd.to_timedelta(day.dayofweek, unit='D')
    w = grp(h, wk)
    wc = w.index + pd.Timedelta(days=4, hours=22)
    B['W'] = Bars(w[wc <= last], wc[wc <= last], atr_from=None)
    return B


def piv(b, k):
    """確定した山谷の位置(右 k 本は配列の中でそろう)。5分・15分は両側同じ可。"""
    key = ('piv', k)
    if not hasattr(b, '_c'):
        b._c = {}
    if key in b._c:
        return b._c[key]
    res = []
    for a, sg in ((b.h, 1), (b.l, -1)):
        x = a * sg
        s = pd.Series(x)
        left = s.shift(1).rolling(k).max().values
        right = s[::-1].shift(1).rolling(k).max()[::-1].values
        if k == 2:
            ok = (x >= left) & (x >= right)
        else:
            ok = (x > left) & (x >= right)
        res.append(np.nonzero(ok)[0])
    b._c[key] = res
    return res


def inrange(idx, lo, hi):
    return idx[np.searchsorted(idx, lo, 'left'):np.searchsorted(idx, hi, 'right')]


# ---------- 斜めの線 ----------
WINS = (210, 120, 60)


def slant_side(b, side, born, N):
    """side 0=上(山) 1=下(谷)。戻り (a, b, touches) か None"""
    sg = 1 if side == 0 else -1
    px = (b.h if side == 0 else b.l)
    idx = inrange(piv(b, 2)[side], born - N, born - 3)
    if len(idx) < 4 or born < 1:
        return None
    x = px[idx] * sg
    s = int(idx[int(np.argmax(x))])
    atr = b.atr[born - 1]
    if np.isnan(atr):
        return None
    best = None; bkey = None
    cl = b.c
    for e in idx:
        e = int(e)
        if abs(e - s) < 20:
            continue
        a, z = (s, e) if s < e else (e, s)
        sl = (px[z] - px[a]) / (z - a)
        seg = (cl[a:born] - (px[a] + sl * (np.arange(a, born) - a))) * sg
        if (seg > 0.001 + EPS).any():
            continue
        cnt = 0; lasti = -99; tch = []
        for i in inrange(idx, a + 4, z - 4):
            if abs(px[i] - (px[a] + sl * (i - a))) <= 0.25 * atr + EPS and i - lasti >= 4:
                cnt += 1; lasti = i; tch.append(int(i))
        if cnt < 2:
            continue
        key = (abs(sl), cnt, z)
        if bkey is None or key > bkey:
            bkey = key; best = (a, z, tch)
    return best


def tri_name(b, born, up, lo):
    au, zu, _ = up; al, zl, _ = lo
    left = max(au, al)
    span = born - left
    if span < 10:
        return None
    su = (b.h[zu] - b.h[au]) / (zu - au); sl = (b.l[zl] - b.l[al]) / (zl - al)
    U = lambda x: b.h[au] + su * (x - au)
    L = lambda x: b.l[al] + sl * (x - al)
    wl = U(left) - L(left); wr = U(born) - L(born)
    if not (wl > 0 and wr > 0):
        return None
    dr = lambda s: 0 if abs(s * span) <= 0.25 * wl + EPS else (1 if s > 0 else -1)
    du, dl = dr(su), dr(sl)
    r = wr / wl
    if r <= 0.75 + EPS:
        if du == dl and du != 0:
            return 'ウェッジ'
        if du == -1 and dl == 1:
            return '対称三角'
        if du == 0 and dl == 1:
            return '上昇三角'
        if du == -1 and dl == 0:
            return '下降三角'
        return None
    if r <= 1.25 + EPS and du == dl and du != 0 and span <= 100:
        i0 = left - span
        if i0 < 0:
            return None
        mid = (U(left) + L(left)) / 2
        hi = b.h[i0:left].max(); low = b.l[i0:left].min()
        up2 = hi - mid >= 2 * wl - EPS; dn2 = mid - low >= 2 * wl - EPS
        if (du == 1 and up2 and not dn2) or (du == -1 and dn2 and not up2):
            return 'フラッグ'
    return None


def alive(b, n, cache):
    """今ある斜めの線(上下)。{(side,a,b)}"""
    if n in cache:
        return cache[n]
    found = {}
    tri_first = None; tri_use = None
    got = [False, False]
    for born in range(n, max(n - 24, 60), -1):
        here = {0: {}, 1: {}}
        for N in WINS:
            if born < N:
                continue
            ln = [slant_side(b, s, born, N) for s in (0, 1)]
            for s in (0, 1):
                here[s][N] = ln[s]
            if tri_use is None and ln[0] and ln[1] and tri_name(b, born, ln[0], ln[1]):
                left = max(ln[0][0], ln[1][0])
                if tri_first is None:
                    tri_first = (ln[0], ln[1])
                if all(any(i >= left for i in (l[0], l[1], *l[2])) for l in ln):
                    tri_use = (ln[0], ln[1])
        for s in (0, 1):
            for N in WINS:
                l = here[s].get(N)
                if l:
                    found[(s, l[0], l[1])] = 1
                    break
    t = tri_use or tri_first
    if t:
        for s in (0, 1):
            found[(s, t[s][0], t[s][1])] = 1
    cache[n] = list(found)
    return cache[n]


# ---------- 場面と線 ----------
def load_tables():
    m = rd('step_dw7_main.csv.gz')
    ev = rd('step_bn_events.csv.gz')
    ev = ev[ev.src == '行']
    rows = {}
    for pre, f in (('R', 'scene_lines_halfyear.csv'), ('X', 'scene_lines_2y_extra.csv')):
        d = rd(f)
        d = d[d.after_outcome == '戻って返した']
        for r in d.to_dict('records'):
            rows.setdefault((pre, r['after_back_t'], r['side']), []).append(r)
    tri = rd('step_bl_tri.csv.gz')
    ex = set('X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256'.split())
    return m, ev.set_index('id'), rows, tri, ex


TS = pd.Timestamp
TFM = {'H4': 'H4', 'H1': 'H1', 'M15': 'M15', 'M5': 'M5'}
TFORD = {'W': 0, 'D': 1, 'H4': 2, 'H1': 3, 'M15': 4, 'M5': 5}


def scene_tf(tf):
    return tf if tf in ('M5', 'M15') else 'M15'


def kind(r):
    return {'1': 0, '2': 1, '3': 1, '4': 2}[r['type']]


def line_at5(B, tf, a_t, a_px, b_t, b_px, t5):
    """斜めの線の、5分足(閉じた時刻 t5)の時の値"""
    b = B[tf]
    ia = b.n(TS(a_t)) - 1; ib = b.n(TS(b_t)) - 1
    m = b.n(TS(t5) - 5 * M1)
    return a_px + (b_px - a_px) / (ib - ia) * (m - ia)


def touch_diff(B, r):
    if not r['after_touch_t']:
        return None
    t = TS(r['after_touch_t'])
    i = B['M5'].n(t) - 1
    if r['type'] == '1':
        v = line_at5(B, r['tf'], r['a_t'], float(r['a_px']), r['b_t'], float(r['b_px']), t)
    else:
        v = float(r['line_px'])
    px = B['M5'].l[i] if r['side'] == '買い' else B['M5'].h[i]
    return round(abs(px - v), 6)


def order_rows(B, rs, kinds):
    def key(r):
        d = touch_diff(B, r)
        return (kinds.index(kind(r)), 9e9 if d is None else d, TFORD[r['tf']], float(r['line_px']), r['a_t'], r['b_t'])
    return sorted(rs, key=key)


def k20_scene_tf(B, rs, T_scene, AC):
    """K22 の「場面の足」の文"""
    if any(r['type'] == '1' for r in rs):
        for r in order_rows(B, [r for r in rs if r['type'] == '1'], [0]):
            tf = scene_tf(r['tf']); b = B[tf]
            pts = {b.n(TS(r['a_t'])) - 1, b.n(TS(r['b_t'])) - 1}
            for s, a, z in alive(b, b.n(T_scene), AC[tf]):
                if {a, z} == pts:
                    return tf
    return scene_tf(order_rows(B, rs, [1, 2, 0])[0]['tf'])


def groups_tri(B, ev, tri):
    """三角と同じ組の線の行の id"""
    items = []
    m5 = B['M5']
    for i, r in ev.iterrows():
        items.append((TS(r.t), TFORD[r.line_tf], TS(r.brk_t), i, r.side, float(r.line_px), False))
    for r in tri.to_dict('records'):
        if r['c_status'] == '抜けた' and r['id'] == r['c_break_key_first']:
            items.append((TS(r['c_entry_t']), TFORD[r['tf']], TS(r['c_break_t']), r['id'], '買い' if r['c_side'] == '上' else '売り', float(r['c_line_px']), True))
    items.sort(key=lambda x: x[:4])
    groups = []; recent = {'買い': [], '売り': []}
    for t, tfo, bt, i, side, px, istri in items:
        k = m5.n(t)
        if k < 1:
            atr = np.nan
        else:
            atr = m5.atr[k - 1]
        lst = recent[side]
        lst[:] = [g for g in lst if t - g['t'] <= pd.Timedelta(minutes=30)]
        c = [g for g in lst if abs(px - g['px']) <= 0.25 * atr + EPS]
        if c:
            g = min(c, key=lambda g: abs(px - g['px']))
        else:
            g = {'t': t, 'px': px, 'm': []}
            lst.append(g); groups.append(g)
        g['m'].append((i, istri, t, bt))
    same = set()
    for g in groups:
        tr = [x for x in g['m'] if x[1]]
        for x in g['m']:
            if not x[1] and any(y[3] <= x[2] for y in tr):
                same.add(x[0])
    return same


# ---------- K57 ----------
def k57(B, side, T, E, tp, kinds):
    if kinds != '1時間足の小さい山谷':
        return '○', '前から'
    s = 1 if side == '買い' else -1
    near = lambda v: abs(round(float(v), 3) - tp) <= 0.03 + EPS
    if near(round(tp)):
        return '○', '1円'
    m5 = B['M5']; n5 = m5.n(T)

    def closes_after(t_from, upto_n=n5):
        i = m5.n(t_from)
        return m5.c[i:upto_n]

    def crossed(b, i, n, px):
        a = False
        x = b.c[i + 1:n]
        last = TS(b.t[n - 1])
        x = np.concatenate([x, closes_after(last)])
        if len(x) and (s * (x - px)).max() > 0.01 + EPS:
            a = True
        t = TS(b.t[i])
        y = closes_after(t)
        if t < T0:  # 5分足が無い間は1時間足の終値
            h = B['H1']
            y = np.concatenate([h.c[h.n(t):h.n(min(T, T0))], y])
        return a or (len(y) and (s * (y - px)).max() >= 0.01 - EPS)

    def side_px(b):
        return b.h if s > 0 else b.l

    # (1)
    b = B['H4']; n = b.n(T)
    for i in inrange(piv(b, 5)[0 if s > 0 else 1], max(0, n - 600), n - 6):
        px = side_px(b)[i]
        if near(px) and not crossed(b, i, n, px):
            return '○', '4H %.3f' % px
    # (2)
    b = B['D']; n = b.n(T)
    for i in inrange(piv(b, 5)[0 if s > 0 else 1], 0, n - 6):
        px = side_px(b)[i]
        if not near(px):
            continue
        if i >= n - 800 or (s * (px - E) > EPS and not crossed(b, i, n, px)):
            return '○', 'D %.3f' % px
    # (3)
    for tf, N, k in (('D', 800, 5), ('W', 200, 2)):
        b = B[tf]; n = b.n(T); lo = max(0, n - N)
        for arr, sg in ((b.h, 1), (b.l, -1)):
            x = arr[lo:n] * sg
            if len(x) < 2 * k + 1:
                continue
            mx = pd.Series(x).rolling(2 * k + 1, center=True).max().values
            for i in np.nonzero(x >= mx)[0]:
                if near(x[i] * sg):
                    return '○', '%s両 %.3f' % (tf, x[i] * sg)
    # (4)
    b = B['W']; n = b.n(T)
    for i in inrange(piv(b, 5)[0 if s > 0 else 1], 0, n - 201):
        px = side_px(b)[i]
        if near(px) and s * (px - E) > EPS:
            x = np.concatenate([b.c[i + 1:n], closes_after(TS(b.t[n - 1]))])
            if not (len(x) and (s * (x - px)).max() > 0.01 + EPS):
                return '○', 'W古 %.3f' % px
    return '×', ''


# ---------- K23 ----------
LOOK = {'H4': 60, 'H1': 240, 'M15': 960}
SPAN = {'M15': 24, 'H1': 6, 'H4': 2}
H2 = {'M15': 8, 'H1': 2, 'H4': 0}


def cond1(B, tf, px, T, k):
    atr = B['H4'].atr[B['H4'].n(T) - 1]
    if tf == 'H4':
        b, N, k2 = B['D'], 800, 5
    else:
        b, N, k2 = B['H4'], 600, 5
    if k is not None and tf != 'H4':
        k2 = k
    n = b.n(T); lo = max(0, n - N)
    for arr, sg in ((b.h, 1), (b.l, -1)):
        x = arr[lo:n] * sg
        if len(x) < 2 * k2 + 1:
            continue
        mx = pd.Series(x).rolling(2 * k2 + 1, center=True).max().values
        v = x[x >= mx] * sg
        if len(v) and np.abs(v - px).min() <= 0.25 * atr + EPS:
            return True
    return False


def cond2(B, tf, px, T, cur, atr_tf):
    b = B[tf]; n = b.n(T)
    w0 = n - LOOK[tf]
    first_atr = int(np.argmax(~np.isnan(b.atr)))
    start = max(w0, first_atr, 1)
    h, l, c, atr = b.h, b.l, b.c, b.atr
    up, dn = px + 0.03, px - 0.03

    def sd(x):
        return 1 if x > up + EPS else (-1 if x < dn - EPS else 0)
    touches = []
    touch = (l <= up + EPS) & (h >= dn - EPS)
    k = start
    while k < n:
        s0 = sd(c[k - 1])
        if s0 == 0 or not touch[k]:
            k += 1; continue
        end = None; stop = False
        for j in range(k, min(k + 6, n)):
            s = sd(c[j])
            if s == s0 and abs(c[j] - px) >= atr[j] - EPS:
                end = j; stop = True; break
            if s == -s0:
                end = j; break
        if stop:
            touches.append(k)
        k = end + 1 if end is not None else k + 6
    if cur is not None:
        lim = b.n(cur - 5 * M1)
        touches = [t for t in touches if t < lim]
    cl = []
    for t in touches:
        if cl and t - cl[-1][0] <= SPAN[tf]:
            cl[-1].append(t)
        else:
            cl.append([t])
    good = []
    for ci, g in enumerate(cl):
        f, last = g[0], g[-1]
        lo_lim = cl[ci - 1][-1] + 1 if ci else max(0, w0 - LOOK[tf])
        hi_lim = cl[ci + 1][0] - 1 if ci + 1 < len(cl) else n - 1

        def side_d(rng):
            side = 0; d = 0.0
            for j in rng:
                s = sd(c[j])
                if side == 0:
                    if s == 0:
                        continue
                    side = s
                elif s == -side:
                    break
                d = max(d, abs(c[j] - px))
            return side, d
        fs, fd = side_d(range(f - 1, lo_lim - 1, -1))
        bs, bd = side_d(range(last + 1, hi_lim + 1))
        need = 0.5 * atr[f] - 1e-9
        if fs and bs == -fs:
            continue
        if not fs or fd < need:
            continue
        if not (bs == fs and bd >= need):
            continue
        if len(g) == 1:
            reach = (lambda j: l[j] <= up + EPS) if fs > 0 else (lambda j: h[j] >= dn - EPS)
            if sd(c[f]) == fs and not reach(f - 1) and not (f + 1 < n and reach(f + 1)):
                over = px - l[f] if fs > 0 else h[f] - px
                if over > atr[f - 1] + EPS:
                    continue
        good.append(g)
    # まとめ
    A = B[atr_tf]
    merged = []
    for g in good:
        if merged:
            prev = merged[-1][-1]
            seg = c[prev[-1] + 1:g[0]]
            i = A.n(TS(b.t[prev[0]])) - 1
            a2 = A.atr[i]
            if not (len(seg) and (np.abs(seg - px) >= 2.0 * a2 - EPS).any()):
                merged[-1].append(g)
                continue
        merged.append([g])
    return len(merged) >= 3


def cond4(B, tf, px, T, cur):
    b = B[tf]; n = b.n(T)
    hi = b.n(cur - 5 * M1) if cur is not None else n
    lo = max(0, n - LOOK[tf])
    side = 0; last = None; cnt = 0
    for j in range(lo, hi):
        x = b.c[j]
        s = 1 if x > px + 0.03 + EPS else (-1 if x < px - 0.03 - EPS else 0)
        if s == 0:
            continue
        if side and s != side:
            if last is None or j - last > H2[tf]:
                cnt += 1; last = j
        side = s
    return cnt < 3


def four(B, tf, px, T, cur, atr_tf, c1k=None):
    v = [cond1(B, tf, px, T, c1k), cond2(B, tf, px, T, cur, atr_tf), abs(px - round(px)) <= 0.20 + EPS, cond4(B, tf, px, T, cur)]
    return sum(v), ''.join('1' if x else '0' for x in v)


def role_band(B, side, T):
    s = 1 if side == '買い' else -1
    m5 = B['M5']; n5 = m5.n(T); now = m5.c[n5 - 1]
    h4 = B['H4']; atr4 = h4.atr[h4.n(T) - 1]
    cands = []
    for tf, N in (('H4', 60), ('H1', 240)):
        b = B[tf]; n = b.n(T); lo = n - N
        atr = b.atr[n - 1]
        pts = []
        for i in inrange(piv(b, 5)[0], lo, n - 6):
            pts.append((b.h[i], max(b.o[i], b.c[i]), b.h[i], int(i)))
        for i in inrange(piv(b, 5)[1], lo, n - 6):
            pts.append((b.l[i], b.l[i], min(b.o[i], b.c[i]), int(i)))
        pts.sort()
        g = []
        for p in pts:
            if g and p[0] - g[-1][0][0] <= 0.5 * atr + EPS:
                g[-1].append(p)
            else:
                g.append([p])
        for x in g:
            zl = min(p[1] for p in x); zh = max(p[2] for p in x); idx = min(p[3] for p in x)
            if zh - zl < 0.03:
                mid = (zl + zh) / 2; zl, zh = mid - 0.015, mid + 0.015
            dist = max(zl - now, now - zh, 0)
            if dist <= atr4 + EPS:
                cands.append((dist, abs((zl + zh) / 2 - now), 0 if tf == 'H4' else 1, zl, zh, idx, tf))
    cands.sort(key=lambda x: x[:4])
    for x in cands:
        zl, zh = x[3], x[4]
        if (now >= zl - EPS) if s > 0 else (now <= zh + EPS):
            bt = brk_time(B, s, T, x[6], zl, zh, x[5])
            if bt is None:
                return None, 'no_brk'
            st = band_state(B, s, T, x[6], zl, zh, bt, now)
            if st == '割れた':
                return None, '割れた'
            return (zl, zh, x[6]), st
    return None, 'none'


def brk_time(B, s, T, tf, zl, zh, idx):
    b = B[tf]; m5 = B['M5']; h1 = B['H1']
    edge = zh if s > 0 else zl
    conf = TS(b.t[idx + 5])
    n5 = m5.n(T); n1 = h1.n(T)
    i0 = max(m5.n(conf), 1)
    cands = []
    if i0 < n5 - 1:
        o, c, a = m5.o, m5.c, m5.atr
        z = np.arange(i0, n5 - 1)
        ok = (s * c[z] >= s * edge + 0.3 * a[z] - EPS) & (s * (c[z] - o[z]) > EPS) & (s * c[z + 1] > s * c[z] + EPS) & \
             (s * c[z - 1] < s * edge + 0.3 * a[z] - EPS) & ((s * (c[z] - o[z]) >= a[z] - EPS) | (s * (c[z + 1] - o[z + 1]) >= a[z + 1] - EPS))
        cands += [TS(m5.t[i]) for i in z[ok]]
    beyond = s * (h1.c[:n1] - edge) > 0.03 + EPS
    for k in range(max(h1.n(conf), 1), n1 - 3):
        if not beyond[k - 1] and beyond[k:k + 4].all():
            cands.append(TS(h1.t[k]))
    pre = (h1.c[:n1] < zl - 0.03 - EPS) if s > 0 else (h1.c[:n1] > zh + 0.03 + EPS)
    pidx = np.nonzero(pre)[0]
    got = []
    for t in cands:
        bi = int(np.searchsorted(h1.t, np.datetime64(t, 'ns'), 'left'))
        j = np.searchsorted(pidx, bi, 'left')
        if j:
            got.append((int(pidx[j - 1]), t))
    if not got:
        return None
    mx = max(g[0] for g in got)
    return min(g[1] for g in got if g[0] == mx)


def band_state(B, s, T, tf, zl, zh, bt, now):
    b = B[tf]; h1 = B['H1']; n1 = h1.n(T)
    N = 60 if tf == 'H4' else 240
    w0t = TS(b.t[max(0, b.n(T) - N)])
    bi = int(np.searchsorted(h1.t, np.datetime64(bt, 'ns'), 'left'))
    start = int(np.searchsorted(h1.t, np.datetime64(w0t, 'ns'), 'left'))
    h, l, c = h1.h, h1.l, h1.c
    inb = lambda v: zl - 0.03 - EPS <= v <= zh + 0.03 + EPS
    stops = []; lasti = None
    for i in range(start, min(bi, n1)):
        ok = (inb(h[i]) and c[i] < zl - EPS) if s > 0 else (inb(l[i]) and c[i] > zh + EPS)
        if ok:
            if lasti is None or i - lasti >= 3:
                stops.append(i)
            lasti = i
    if len(stops) < 2:
        return '×'
    atr1 = h1.atr[n1 - 1]
    side = 0; cr = 0
    for x in c[max(0, n1 - 120):n1]:
        q = 1 if x > zh + atr1 else (-1 if x < zl - atr1 else 0)
        if q:
            if side and q != side:
                cr += 1
            side = q
    if cr >= 4:
        return 'もみ合い'
    h4 = B['H4']
    if (zh - zl) / h4.atr[h4.n(T) - 1] > 1.0 + EPS:
        return '広い'
    far = None
    for i in range(bi + 1, n1):
        a = h1.atr_full[i]
        if (l[i] > zh + 0.03 + EPS and c[i] >= zh + a - EPS) if s > 0 else (h[i] < zl - 0.03 - EPS and c[i] <= zl - a + EPS):
            far = i; break
    ret = None
    if far is not None:
        for i in range(far + 1, n1):
            if s > 0:
                ok = inb(l[i]) and c[i] > zh + EPS and c[i - 1] >= zl - 0.03 - EPS
            else:
                ok = inb(h[i]) and c[i] < zl - EPS and c[i - 1] <= zh + 0.03 + EPS
            if ok:
                ret = i
    frm = (ret if ret is not None else bi) + 1
    seg = np.append(c[frm:n1], now)
    broke = (seg < zl - 0.03 - EPS).any() if s > 0 else (seg > zh + 0.03 + EPS).any()
    return '割れた' if broke else 'まだ/○'


def dn_of(B, band, T, atr_tf):
    zl, zh, tf = band
    zl, zh = round(float(zl), 3), round(float(zh), 3)
    mid = round((zl + zh) / 2, 4)
    return four(B, tf, mid, T, None, atr_tf or tf), zl, zh


def near_band(B, zl, zh, E, T):
    h1 = B['H1']
    return max(zl - E, E - zh, 0) <= h1.atr[h1.n(T) - 1] + EPS


def k23_e2(B, side, T, E, rs, T_scene):
    an = None; atf = None; info = ''
    for kk in (2, 1):
        sel = [r for r in rs if kind(r) == kk]
        if sel:
            r = order_rows(B, sel, [kk])[0]
            px = float(r['line_px'])
            atf = r['tf'] if r['tf'] in ('H4', 'H1', 'M15') else 'M15'
            cur = min(TS(x['time_utc']) for x in sel if abs(float(x['line_px']) - px) < 0.0006)
            an, info = four(B, atf, px, T, cur, atf)
            break
    band, st = role_band(B, side, T)
    dn = None; near = False; zl = zh = None
    if band:
        (dn, bits), zl, zh = dn_of(B, band, T, atf)
        near = near_band(B, zl, zh, E, T)
    if an is None and not near:
        a = '対象外'
    elif an == 4 or (near and dn == 4):
        a = '○'
    else:
        a = '×'
    return a, dict(an='' if an is None else str(an), dn='' if dn is None else str(dn), near='○' if near else '×', an_bits=info,
                   zl='' if zl is None else '%.3f' % zl, zh='' if zh is None else '%.3f' % zh, band_state=st)


def tri_line_now(B, t, side, T):
    b = B[t['tf']]
    u = 'upper' if side == '買い' else 'lower'
    ia = b.n(TS(t[u + '_a_t'])) - 1; ib = b.n(TS(t[u + '_b_t'])) - 1
    pa, pb = float(t[u + '_a_px']), float(t[u + '_b_px'])
    return pa, pb, ia, ib


def k23_tri(B, form, side, T, E, t):
    tf = t['tf']
    pa, pb, ia, ib = tri_line_now(B, t, side, T)
    b = B[tf]
    found = TS(t['found_t'])
    flat = abs(pa - pb) <= 0.25 * b.atr[b.n(found) - 1] + EPS
    ctf = tf if tf != 'M5' else 'M15'
    f = None; an = None
    if flat:
        if form == 'c':
            px = round(float(t['c_line_px']), 3); tt = TS(t['c_break_t'])
        else:
            tt = T; px = round(pa + (pb - pa) / (ib - ia) * (b.n(T - 5 * M1) - ia), 3)
        an, bits = four(B, ctf, px, tt, found, tf, c1k=2)
        f = '○' if an == 4 else '×'
    if form == 'c':
        return (f or '対象外'), dict(an='' if an is None else str(an), dn='', near='', band_state='')
    band, st = role_band(B, side, T)
    dn = None; near = False
    if band:
        (dn, bits), zl, zh = dn_of(B, band, T, tf)
        near = near_band(B, zl, zh, E, T)
    if f == '○' or (near and dn == 4):
        a = '○'
    elif f is not None or near:
        a = '×'
    else:
        a = '対象外'
    return a, dict(an='' if an is None else str(an), dn='' if dn is None else str(dn), near='○' if near else '×', band_state=st)


# ---------- K20 ----------
def start_of_break(B, side, T, tf, kindtype, line, brk_t):
    """抜けの始まりの5分足(閉じた時刻)。line = 5分足番号 → 線の値"""
    s = 1 if side == '買い' else -1
    m5 = B['M5']
    atf = 'M5' if kindtype == '4' else tf
    A = B[atf]
    w = max(0.25 * A.atr[A.n(T) - 1], 0.01)
    i = m5.n(brk_t) - 1
    j = i; stop = -1
    while j >= 0:
        if s * (m5.c[j] - line(TS(m5.t[j]))) < -w - EPS:
            stop = j; break
        j -= 1
    for k in range(stop + 1, i + 1):
        if s * (m5.c[k] - line(TS(m5.t[k]))) > EPS:
            return TS(m5.t[k])
    return TS(m5.t[i])


def k20(B, side, T, E, tf, start):
    b = B[tf]
    s = 1 if side == '買い' else -1
    sideix = 0 if s > 0 else 1
    px = b.h if s > 0 else b.l
    born = b.n(start - 5 * M1)
    n = b.n(T)
    atr0 = b.atr[born - 1]
    tol = 0.25 * atr0
    lines = {}
    for W in WINS:
        idx = inrange(piv(b, 2)[sideix], born - W, born - 3)
        if not len(idx):
            continue
        s0 = int(idx[int(np.argmax(px[idx] * s))])
        for e in idx:
            e = int(e)
            if abs(e - s0) < 20:
                continue
            a, z = min(s0, e), max(s0, e)
            if (a, z) in lines:
                continue
            sl = (px[z] - px[a]) / (z - a)
            cnt = 0; lasti = -99
            for i in inrange(idx, a + 4, z - 4):
                if abs(px[i] - (px[a] + sl * (i - a))) <= tol + EPS and i - lasti >= 4:
                    cnt += 1; lasti = i
            mid = inrange(idx, a + 1, z - 1)
            inside = int((np.abs(px[mid] - (px[a] + sl * (mid - a))) <= tol + EPS).sum())
            lines[(a, z)] = (sl, cnt, inside)
    kept = lost = near = 0
    m5 = B['M5']; c5 = m5.c[m5.n(T) - 1]
    atr5 = m5.atr[m5.n(T) - 1]
    for (a, z), (sl, cnt, inside) in lines.items():
        if not (cnt >= 2 or inside >= 2):
            continue
        kept += 1
        val = lambda i: px[a] + sl * (i - a)
        d1 = (b.c[a:z + 1] - val(np.arange(a, z + 1))) * s
        d2 = (b.c[z + 1:n] - val(np.arange(z + 1, n))) * s
        last = (c5 - val(n)) * s
        r1 = (d1 / b.atr[a:z + 1]); r2 = (d2 / b.atr[z + 1:n])
        depth = max([np.nanmax(r1)] + ([np.nanmax(r2)] if len(r2) else []) + [last / b.atr[n - 1]])
        if not depth < 0.3:
            continue
        cross1 = (d1 > 0.001).any()
        cross2 = (len(d2) and (d2 > 0.001).any()) or last > 0.001
        if cnt < 2 or cross1 or cross2:
            lost += 1
            if abs(val(n) - E) <= 2 * atr5:
                near += 1
    a = '対象外' if kept == 0 else ('×' if near else '○')
    return a, dict(引ける=str(kept), 消えた=str(lost), そば=str(near))


# ---------- 全体 ----------
def run(B, tables, ids=None):
    m, ev, rows, tri, ex = tables
    AC = {'M5': {}, 'M15': {}}
    same = groups_tri(B, ev, tri)
    trid = {r['id']: r for r in tri.to_dict('records')}
    out = []
    for r in m.to_dict('records'):
        i = r['id']
        if i.replace('_cf', '') in ex or i in ex or (ids is not None and i not in ids):
            continue
        form, side = r['形'], r['向き']
        T = TS(r['入る時刻_utc']); E = float(r['入る値段']); s = 1 if side == '買い' else -1
        o = dict(id=i, 形=form, 組=r['組_合わせ'])
        o['K57'], o['K57_why'] = k57(B, side, T, E, float(r['利確']), r['利確の種類'])
        if form == 'e2':
            e = ev.loc[i]
            Ts = TS(e.t)
            rs = rows[(i[0], e.t, side)]
            # K22
            if e.line_type == '1':
                o['K22'], o['K22_why'] = '○', '形(斜め)'
            elif i in same:
                o['K22'], o['K22_why'] = '○', '形(三角と同じ組)'
            else:
                tf = scene_tf(e.line_tf); b = B[tf]; n = b.n(T)
                best = None
                for sd_, a, z in alive(b, n, AC[tf]):
                    px = b.h if sd_ == 0 else b.l
                    v = px[a] + (px[z] - px[a]) / (z - a) * (n - a)
                    d = abs(v - E)
                    best = d if best is None else min(best, d)
                m5 = B['M5']; atr5 = m5.atr[m5.n(T) - 1]
                o['K22'] = '○' if best is not None and best / atr5 <= 2 + EPS else '×'
                o['K22_why'] = '距離 ' + ('線なし' if best is None else '%.2f' % (best / atr5))
            # K23
            o['K23'], x = k23_e2(B, side, T, E, rs, Ts)
            # K20
            tf20 = k20_scene_tf(B, rs, Ts, AC)
            bt = TS(e.brk_t)
            if e.line_type == '1':
                rr = [q for q in rs if q['type'] == '1' and q['a_t'] == e.a_t and q['b_t'] == e.b_t and q['tf'] == e.line_tf]
                q = rr[0]
                line = lambda t5, q=q: line_at5(B, q['tf'], q['a_t'], float(q['a_px']), q['b_t'], float(q['b_px']), t5)
            else:
                v = float(e.line_px)
                line = lambda t5, v=v: v
            st = start_of_break(B, side, T, e.line_tf, e.line_type, line, bt)
        else:
            t = trid[i.replace('_cf', '')]
            o['K22'], o['K22_why'] = '○', '三角'
            o['K23'], x = k23_tri(B, form, side, T, E, t)
            tf20 = t['tf']
            pa, pb, ia, ib = tri_line_now(B, t, side, T)
            bb = B[tf20]
            line = lambda t5: pa + (pb - pa) / (ib - ia) * (bb.n(t5 - 5 * M1) - ia)
            st = start_of_break(B, side, T, tf20, '1', line, TS(t['c_break_t']))
        o.update({'K23_' + k: v for k, v in x.items()})
        o['K20'], y = k20(B, side, T, E, tf20, st)
        o.update({'K20_' + k: v for k, v in y.items()})
        o['K20_tf'] = tf20; o['K20_start'] = str(st)
        out.append(o)
    return pd.DataFrame(out).fillna('')


if __name__ == '__main__':
    od = sys.argv[1]
    m1 = load_m1()
    tables = load_tables()
    if len(sys.argv) > 2 and sys.argv[2] == 'trunc':
        # 入る時刻より後の1分足を全部消して作り直す(20 行)
        full = pd.read_csv(od + '/answers.csv', dtype=str, keep_default_na=False).set_index('id')
        m, ev, rows, tri, ex = tables
        ids = list(full.index)
        pick = ids[::max(1, len(ids) // 17)][:17] + [x for x in ids if x.startswith('BL')][3::60][:3]
        diff = []
        h = os.environ.get('HALF')
        if h:
            pick = pick[int(h)::2]
        for i in pick:
            T = TS(m[m.id == i].iloc[0]['入る時刻_utc'])
            cut = m1[m1.index < T]
            ev2 = ev[ev.t <= m[m.id == i].iloc[0]['入る時刻_utc']]
            tri2 = tri[(tri.c_entry_t <= T.strftime('%Y-%m-%dT%H:%M')) | (tri.id == i.replace('_cf', ''))]
            got = run(build(cut), (m, ev2, rows, tri2, ex), ids={i}).iloc[0]
            for k in ('K20', 'K20_引ける', 'K20_消えた', 'K20_そば', 'K22', 'K22_why', 'K23', 'K23_an', 'K23_dn', 'K57'):
                if str(got.get(k, '')) != full.loc[i].get(k, ''):
                    diff.append((i, k, full.loc[i].get(k, ''), str(got.get(k, ''))))
            print(i, 'done', flush=True)
        print('trunc rows', len(pick), 'diff', len(diff), diff)
    else:
        B = build(m1)
        lim = int(os.environ.get('LIM', '0'))
        part = os.environ.get('PART')
        ids = None
        if part:
            k, N = map(int, part.split('/'))
            ids = set(tables[0].id.iloc[k::N])
        if lim:
            ids = set(tables[0].id.iloc[::max(1, len(tables[0]) // lim)])
        d = run(B, tables, ids)
        d.to_csv(od + ('/answers_%s.csv' % part.replace('/', '_') if part else '/answers.csv'), index=False)
        for k in ('K20', 'K22', 'K23', 'K57'):
            print(k, d[k].value_counts().to_dict())
