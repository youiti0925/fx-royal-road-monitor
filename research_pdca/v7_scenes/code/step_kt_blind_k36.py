# -*- coding: utf-8 -*-
"""K36(役割が変わった帯)と K09 の日足の役割の帯を、文(step_k36_rule.md, step_k09_k40_rule.md)と
1分足だけから書き直した物。観測専用・実験。勝ち負けは読まない。
使い方: python3 -B step_kt_blind_k36.py 出力.csv 開始行 終了行 [--cut]
--cut は入る時刻以後の1分足を消してから数える(先の足を使っていない事の確かめ)。"""
import sys, re, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
EPS = 1e-6
Z = 0.03
LIMIT = pd.Timestamp('2024-02-01')


def read1(path):
    d = pd.read_csv(path, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
    t = pd.to_datetime(d['DateTime'], format='%m/%d/%Y %H:%M:%S.%f')
    d = d.drop(columns='DateTime')
    d.columns = ['o', 'h', 'l', 'c']
    d.index = t
    return d[d.index < LIMIT]


def load():
    old = [read1(f'{ROOT}/data/ohlc/fxcm_m1_old/USDJPY_m1_{y}.csv.gz') for y in range(2015, 2022)]
    new = [read1(f'{ROOT}/data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz') for y in range(2022, 2025)]
    d = pd.concat(old + new).sort_index()
    return d[~d.index.duplicated()]


AGG = {'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last'}
NY = 'America/New_York'


def resample(d, key, end):
    g = d.groupby(key, sort=True).agg(AGG)
    g['end'] = end(g.index)
    return g


def bars_rule(d, rule, mins):
    return resample(d, d.index.floor(rule), lambda i: i + pd.Timedelta(minutes=mins))


def bars_4h(d):
    ny = d.index.tz_localize('UTC').tz_convert(NY).tz_localize(None)
    start = (ny - pd.Timedelta(hours=1)).floor('4h') + pd.Timedelta(hours=1)
    keep = ~((start.dayofweek == 4) & (start.hour >= 17))
    d2, start = d[keep], start[keep]
    def end(i):
        return (i + pd.Timedelta(hours=4)).tz_localize(NY, ambiguous=True, nonexistent='shift_forward').tz_convert('UTC').tz_localize(None)
    return resample(d2, start, end)


def bars_day(d):
    ny = d.index.tz_localize('UTC').tz_convert(NY).tz_localize(None)
    day = (ny + pd.Timedelta(hours=7)).floor('D')
    keep = day.dayofweek < 5
    def end(i):
        return (i + pd.Timedelta(hours=-7, days=0) + pd.Timedelta(hours=24)).tz_localize(NY).tz_convert('UTC').tz_localize(None)
    return resample(d[keep], day[keep], end)


def atr(g, first=0):
    h, l, c = g.h.values[first:], g.l.values[first:], g.c.values[first:]
    pc = np.r_[np.nan, c[:-1]]
    tr = np.fmax(h, pc) - np.fmin(l, pc)
    a = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
    return np.r_[np.full(first, np.nan), a]


class S:
    """1本の足の並び。sign=-1 は上下を返した物。"""
    def __init__(s, o, h, l, c, a, end):
        s.o, s.h, s.l, s.c, s.a, s.end = o, h, l, c, a, end

    def flip(s):
        return S(-s.o, -s.l, -s.h, -s.c, s.a, s.end)


def mk(g, a):
    return S(g.o.values, g.h.values, g.l.values, g.c.values, a, g.end.values.astype('datetime64[ns]'))


def pivots(x, ties_both=False):
    n = len(x.h)
    H, L = pd.Series(x.h), pd.Series(x.l)
    lmax = H.rolling(5).max().shift(1).values
    rmax = H[::-1].rolling(5).max().shift(1).values[::-1]
    lmin = L.rolling(5).min().shift(1).values
    rmin = L[::-1].rolling(5).min().shift(1).values[::-1]
    if ties_both:
        top = (x.h >= lmax) & (x.h >= rmax)
        bot = (x.l <= lmin) & (x.l <= rmin)
    else:
        top = (x.h > lmax) & (x.h >= rmax)
        bot = (x.l < lmin) & (x.l <= rmin)
    return np.where(top)[0], np.where(bot)[0]


def make_bands(x, idx_top, idx_bot, a_now):
    p = []
    for i in idx_top:
        p.append((x.h[i], max(x.o[i], x.c[i]), x.h[i], i))
    for i in idx_bot:
        p.append((x.l[i], x.l[i], min(x.o[i], x.c[i]), i))
    p.sort()
    out, g = [], None
    for tip, lo, hi, i in p:
        if g is not None and tip - g[0] <= 0.5 * a_now + EPS:
            g[1] = min(g[1], lo); g[2] = max(g[2], hi); g[3] = min(g[3], i)
        else:
            g = [tip, lo, hi, i]
            out.append(g)
    res = []
    for _, lo, hi, i in out:
        if hi - lo < Z - EPS:
            m = (hi + lo) / 2
            lo, hi = m - 0.015, m + 0.015
        res.append((lo, hi, i))
    return res


def strong_all(x, hi):
    """足1本の形の強い抜け(上向き)。戻り値 = 抜けた足の番号の配列(次の足がある物)。"""
    with np.errstate(invalid='ignore'):
        th = hi + 0.3 * x.a
        cand = np.where((x.c >= th - EPS) & (x.c > x.o))[0]
        cand = cand[(cand >= 1) & (cand + 1 < len(x.c))]
        if not len(cand):
            return cand
        i = cand
        ok = (x.c[i - 1] < th[i] - EPS) & (x.c[i + 1] > x.c[i] + EPS)
        ok &= (np.abs(x.c[i] - x.o[i]) >= x.a[i] - EPS) | (np.abs(x.c[i + 1] - x.o[i + 1]) >= x.a[i + 1] - EPS)
    return i[ok]


def four_all(x, hi):
    up = x.c > hi + Z + EPS
    n = len(up)
    if n < 5:
        return np.array([], int)
    four = up[:-3] & up[1:-2] & up[2:-1] & up[3:]
    j = np.where(four)[0]
    j = j[j >= 1]
    return j[~up[j - 1]]


class Row:
    """1場面分(買いの形に直した足)。"""
    def __init__(s, m5, h1, n5, n1, cache):
        s.m5, s.h1, s.n5, s.n1, s.cache = m5, h1, n5, n1, cache

    def breaks(s, hi, confirm):
        """(1時間足の番号, 抜けの時刻) の一覧"""
        k = round(hi, 6)
        if ('5', k) not in s.cache:
            s.cache[('5', k)] = strong_all(s.m5, hi)
            s.cache[('1', k)] = four_all(s.h1, hi)
        i = s.cache[('5', k)]
        i = i[i + 1 < s.n5]
        t = s.m5.end[i]
        t = t[t > confirm]
        j = s.cache[('1', k)]
        j = j[j + 3 < s.n1]
        t2 = s.h1.end[j]
        t = np.r_[t, t2[t2 > confirm]]
        e = s.h1.end[:s.n1]
        return [(int(q), tt) for q, tt in zip(np.searchsorted(e, t, 'left'), t)]


def used_break(x, n, lo, brks):
    near = np.where(x.c[:n] < lo - Z - EPS)[0]
    best = None
    for bi, t in brks:
        k = np.searchsorted(near, bi, 'left')
        if k == 0:
            continue
        key = (-near[k - 1], bi, t)
        if best is None or key < best[0]:
            best = (key, bi, t)
    return None if best is None else (best[1], best[2])


def count_stops(x, n, lo, hi, start, bidx):
    t = np.where((x.h[start:n] >= lo - Z - EPS) & (x.l[start:n] <= hi + Z + EPS))[0] + start
    if not len(t):
        return 0
    cut = np.where(np.diff(t) >= 3)[0]
    firsts = np.r_[t[0], t[cut + 1]]
    lasts = np.r_[t[cut], t[-1]]
    c = x.c[:n]
    out = np.where((c > hi + EPS) | (c < lo - EPS))[0]
    cnt = 0
    for a, b in zip(firsts, lasts):
        p = np.searchsorted(out, a, 'left')
        q = np.searchsorted(out, b, 'right')
        if p == 0 or q >= len(out):
            continue
        if not c[out[p - 1]] < lo:
            continue
        if (c[a:b + 1] > hi + EPS).any():
            continue
        k = out[q]
        if not c[k] < lo:
            continue
        if a < bidx and k < bidx:
            cnt += 1
    return cnt


def restart(x, lo, brks, bidx, start):
    r = None
    for ei, _ in brks:
        if ei < bidx:
            back = np.where(x.c[ei + 1:bidx] < lo - Z - EPS)[0]
            if len(back):
                q = ei + 1 + back[0]
                r = q if r is None else max(r, q)
    return start if r is None else max(start, r + 1)


def support(x, n, lo, hi, bidx, now):
    """(支えの足の番号 or None, 割れたか)"""
    sup = None
    with np.errstate(invalid='ignore'):
        away = np.where((x.l[bidx + 1:n] > hi + Z + EPS) & (x.c[bidx + 1:n] >= hi + x.a[bidx + 1:n] - EPS))[0]
    if len(away):
        s = bidx + 1 + away[0] + 1
        if s < n:
            m = (x.l[s:n] >= lo - Z - EPS) & (x.l[s:n] <= hi + Z + EPS) & (x.c[s:n] > hi + EPS) & (x.c[s - 1:n - 1] >= lo - Z - EPS)
            w = np.where(m)[0]
            if len(w):
                sup = s + w[-1]
    frm = (sup if sup is not None else bidx) + 1
    broken = bool((x.c[frm:n] < lo - Z - EPS).any()) or now < lo - Z - EPS
    return sup, broken


def dist(v, lo, hi):
    return max(lo - v, v - hi, 0.0)


def judge(row, rev, lo, hi, start, confirm, now, a1, a4):
    """row は買いの形、rev はその上下を返した物。戻り (答え, 段, 抜けの時刻, 決め47の前の情報)"""
    x, n = row.h1, row.n1
    brks = row.breaks(hi, confirm)
    ub = used_break(x, n, lo, brks)
    if ub is None:
        st = count_stops(x, n, lo, hi, start, n)
        return '×', (2 if st >= 2 else 0), None
    bidx, bt = ub
    st = count_stops(x, n, lo, hi, restart(x, lo, brks, bidx, start), bidx)
    if st < 2:
        return '×', 1, bt
    sup, broken = support(x, n, lo, hi, bidx, now)
    if broken:
        return '×', 3, bt
    ans = '○' if sup is not None else 'まだ'
    # もみ合い
    c = x.c[max(0, n - 120):n]
    sg = np.where(c > hi + a1 + EPS, 1, np.where(c < lo - a1 - EPS, -1, 0))
    sg = sg[sg != 0]
    if int((np.diff(sg) != 0).sum()) >= 4:
        return '×', 3, bt
    if hi - lo > a4 + EPS:
        return '×', 3, bt
    if ans == '○' and dist(now, lo, hi) > a1 + EPS:
        return '×', 3, bt
    # 抜け返し
    rb = rev.breaks(-lo, confirm)
    near = np.where(x.c[:n] > hi + Z + EPS)[0]
    back = [(ri, t) for ri, t in rb if t > bt and len(near) and near[0] < ri]
    if back:
        ri, rt = max(back, key=lambda q: q[1])
        again = [(bi, t) for bi, t in brks if t > rt and used_break(x, n, lo, [(bi, t)]) is not None]
        if again:
            ni, nt = min(again)
            s0 = restart(x, lo, [q for q in brks if q[0] >= ri], ni, max(start, ri))
            if count_stops(x, n, lo, hi, s0, ni) >= 2:
                sup2, br2 = support(x, n, lo, hi, ni, now)
                if sup2 is not None and not br2:
                    return ans, (4 if ans == 'まだ' else 5), bt
        return '×', 3, bt
    return ans, (4 if ans == 'まだ' else 5), bt


# ---------- 日足 ----------
def day_roles(D, DR, nd, now):
    """日足の役割が変わった帯(買いの形 D、返し DR)。戻り [(lo,hi,抜けの時刻)]"""
    w0 = max(0, nd - 800)
    sub = S(D.o[w0:nd], D.h[w0:nd], D.l[w0:nd], D.c[w0:nd], D.a[w0:nd], D.end[w0:nd])
    top, bot = pivots(sub, ties_both=True)
    a_now = D.a[nd - 1]
    out = []
    for lo, hi, i in make_bands(sub, top, bot, a_now):
        conf = i + w0 + 5
        def brk(x, h):
            b = strong_all(x, h)
            return [(int(q), x.end[q]) for q in b if q + 1 < nd and q > conf]
        brks = brk(D, hi)
        ub = used_break(D, nd, lo, brks)
        if ub is None:
            continue
        bidx, bt = ub
        if count_stops(D, nd, lo, hi, restart(D, lo, brks, bidx, w0), bidx) < 2:
            continue
        near = np.where(D.c[:nd] > hi + Z + EPS)[0]
        if any(t > bt and len(near) and near[0] < ri for ri, t in brk(DR, -lo)):
            continue
        sup, broken = support(D, nd, lo, hi, bidx, now)
        if sup is None or broken:
            continue
        out.append((lo, hi, bt))
    return out


def turn_point(x1, n1, m5, n5):
    """戻りの先(文に無い。自分の仮: 一番新しい確定した1時間足の谷。終値で割れたらその後の一番安い5分足)"""
    b = max(0, n1 - 300)
    sub = S(x1.o[b:n1], x1.h[b:n1], x1.l[b:n1], x1.c[b:n1], None, None)
    _, bot = pivots(sub)
    if not len(bot):
        return None
    p = b + bot[-1]
    s = np.searchsorted(m5.end[:n5], x1.end[p] - np.timedelta64(60, 'm'), 'right')
    e = np.searchsorted(m5.end[:n5], x1.end[p], 'right')
    if s >= e:
        return None
    q = s + int(np.argmin(m5.l[s:e]))
    v = m5.l[q]
    if (m5.c[q + 1:n5] < v - EPS).any():
        q = q + int(np.argmin(m5.l[q:n5]))
    return q


def reach(m5, n5, s, lo, hi, now, a4):
    if s is None or s >= n5 or now < lo - EPS:
        return False
    L, H = m5.l[s:n5], m5.h[s:n5]
    if ((L <= hi + EPS) & (H >= lo - EPS)).any():
        return True
    ext = L.min()
    return lo - 0.25 * a4 - EPS <= ext <= hi + 0.25 * a4 + EPS


def build(d):
    t0 = pd.Timestamp('2022-02-11')
    d5 = d[d.index >= t0]
    m5 = bars_rule(d5, '5min', 5)
    h = d[d.index >= pd.Timestamp('2021-01-04')]
    h_old, h_new = h[h.index < t0], h[h.index >= t0]
    h1 = pd.concat([bars_rule(h_old, '1h', 60), bars_rule(h_new, '1h', 60)])
    h4_old = bars_4h(h_old)
    h4 = pd.concat([h4_old[h4_old.end <= t0], bars_4h(h_new)])   # 文の C
    day = bars_day(d)
    f1 = int((h1.index < t0).sum())
    f4 = int((h4.end <= t0).sum())
    G = {1: {'m5': mk(m5, atr(m5)), 'h1': mk(h1, atr(h1, f1)), 'h4': mk(h4, atr(h4, f4)), 'day': mk(day, atr(day))}}
    G[-1] = {k: v.flip() for k, v in G[1].items()}
    P = {'h1': pivots(G[1]['h1']), 'h4': pivots(G[1]['h4'])}
    return G, P


def nclosed(x, T):
    return int(np.searchsorted(x.end, T, 'right'))


def one(r, G, P, cache):
    T = np.datetime64(pd.Timestamp(r['入る時刻_utc'])).astype('datetime64[ns]')
    sg = 1 if r['向き'] == '買い' else -1
    R = G[1]
    n5, n1, n4, nd = (nclosed(R[k], T) for k in ('m5', 'h1', 'h4', 'day'))
    now_r = R['m5'].c[n5 - 1]
    a1, a4 = R['h1'].a[n1 - 1], R['h4'].a[n4 - 1]
    now = sg * now_r
    entry = sg * float(r['入る値段'])
    row = Row(G[sg]['m5'], G[sg]['h1'], n5, n1, cache[sg])
    rev = Row(G[-sg]['m5'], G[-sg]['h1'], n5, n1, cache[-sg])
    res = []
    for tf, n, view, anow in (('h4', n4, 600, a4), ('h1', n1, 240, a1)):
        x = R[tf]
        top, bot = P[tf]
        v0 = max(0, n - view)
        top = top[(top >= v0) & (top + 5 < n)]
        bot = bot[(bot >= v0) & (bot + 5 < n)]
        start = int(np.searchsorted(R['h1'].end[:n1], x.end[v0], 'left'))
        for lo, hi, i in make_bands(x, top, bot, anow):
            if sg == -1:
                lo, hi = -hi, -lo
            if dist(now, lo, hi) > a4 + EPS or now < lo - EPS:
                continue
            ans, stage, bt = judge(row, rev, lo, hi, start, x.end[i + 5], now, a1, a4)
            res.append((ans, stage, dist(entry, lo, hi), hi - lo, lo, hi, bt, tf))
    out = {'id': r['id']}
    ok = [q for q in res if q[0] == '○']
    md = [q for q in res if q[0] == 'まだ']
    if ok:
        k36, pool = '○', ok
    elif md:
        k36, pool = 'まだ', md
    else:
        k36 = '×'
        top_stage = max((q[1] for q in res), default=0)
        pool = [q for q in res if q[1] == top_stage]
    out['K36_新'] = k36
    if pool:
        b = min(pool, key=lambda q: (round(q[2], 6), round(q[3], 6)))
        lo, hi = (b[4], b[5]) if sg == 1 else (-b[5], -b[4])
        out['K36_帯の下端'] = f'{lo:.3f}'
        out['K36_帯の上端'] = f'{hi:.3f}'
        out['K36_抜けた時刻'] = '' if b[6] is None else str(pd.Timestamp(b[6]))[:16].replace(' ', 'T')
        out['代表の足'] = b[7]
    else:
        out['K36_帯の下端'] = out['K36_帯の上端'] = out['K36_抜けた時刻'] = out['代表の足'] = ''
    out['K36_○の帯の本数'] = str(len(ok))
    # 日足
    bands = day_roles(G[sg]['day'], G[-sg]['day'], nd, now)
    m5 = G[sg]['m5']
    s = turn_point(G[sg]['h1'], n1, m5, n5)
    s24 = int(np.searchsorted(m5.end[:n5], T - np.timedelta64(24, 'h'), 'right'))
    for name, st in (('K09_日足の帯', s), ('別読み_24時間', s24)):
        out[name] = '○' if any(reach(m5, n5, st, lo, hi, now, a4) for lo, hi, _ in bands) else '×'
    out['別読み_帯があるだけ'] = '○' if bands else '×'
    out['日足の帯の本数'] = str(len(bands))
    return out


def rows():
    base = f'{ROOT}/research_pdca/v7_scenes'
    t = pd.read_csv(f'{base}/tables/step_dw7_main.csv.gz', dtype=str, keep_default_na=False, comment='#')
    txt = open(f'{base}/FINAL32.md', encoding='utf-8').read()
    line = [l for l in txt.splitlines() if l.startswith('- 最後の 20')][0]
    last = set(re.findall(r'\b(?:BL|X|R)\d{4}\b', line))
    return t[~t.id.str.replace('_cf', '', regex=False).isin(last)].reset_index(drop=True)


if __name__ == '__main__':
    out, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    t = rows()
    d = load()
    res = []
    if '--cut' in sys.argv:
        step = max(1, len(t) // 20)
        for i in list(range(0, len(t), step))[:20][a:b]:
            r = t.iloc[i]
            G, P = build(d[d.index < pd.Timestamp(r['入る時刻_utc'])])
            res.append(one(r, G, P, {1: {}, -1: {}}))
    else:
        G, P = build(d)
        cache = {1: {}, -1: {}}
        for i in range(a, min(b, len(t))):
            res.append(one(t.iloc[i], G, P, cache))
    pd.DataFrame(res).to_csv(out, index=False)
    print(len(res), len(t))
