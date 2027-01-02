"""K09・K40 を文(notes の決まり)と 1 分足だけから書き直す(観測専用・実験)。勝ち負けは読まない。
使い方: python3 -B step_kt_blind_k09k40.py run PART NPART  /  cut PART NPART(足を消した 20 行の確かめ)
売りは値段の符号を返した足(高値=-安値)で、買いと同じ式を使う。
文に無くて自分で決めた所は「仮」と書いた。"""
import sys, os, glob, pickle
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[3]
V7 = ROOT / 'research_pdca/v7_scenes'
OUT = Path('/tmp/claude-0/s/297670254253/scratchpad/ktk0940')
EPS = 1e-6
END = pd.Timestamp('2024-02-01')


def mins(ts):
    return (pd.DatetimeIndex(ts).as_unit('s').asi8 // 60).astype(np.int64)


def load_m1():
    c = OUT / 'm1.npz'
    if not c.exists():
        fs = [ROOT / f'data/ohlc/fxcm_m1_old/USDJPY_m1_{y}.csv.gz' for y in range(2015, 2022)]
        fs += [ROOT / f'data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz' for y in range(2022, 2025)]
        ds = []
        for f in fs:
            d = pd.read_csv(f, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
            t = pd.to_datetime(d.DateTime, format='%m/%d/%Y %H:%M:%S.%f')
            d = d[t < END].copy()
            d['t'] = mins(t[t < END])
            ds.append(d[['t', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose']])
        d = pd.concat(ds).drop_duplicates('t').sort_values('t')
        np.savez(c, t=d.t.values, o=d.BidOpen.values, h=d.BidHigh.values, l=d.BidLow.values, c=d.BidClose.values)
    z = np.load(c)
    return pd.DataFrame({k: z[k] for k in 'tohlc'})


def agg(m, key, end):
    """key ごとにまとめる。end = 足の閉じる時刻(分)"""
    g = pd.DataFrame({'k': key, 'e': end, 's': m.t.values, 'o': m.o.values, 'h': m.h.values, 'l': m.l.values, 'c': m.c.values}).groupby('k', sort=True)
    return g.agg(s=('s', 'first'), e=('e', 'first'), o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last')).reset_index(drop=True)


def fixed(m, n):
    k = m.t.values // n
    b = agg(m, k, (k + 1) * n)
    b['s'] = b.e - n
    return b


def four_h(m):
    u = pd.to_datetime(m.t.values * 60, unit='s', utc=True)
    ny = u.tz_convert('America/New_York').tz_localize(None)
    shift = ny - pd.Timedelta(hours=1)          # 17,21,1,5,9,13 時区切り
    start_ny = shift.floor('4h') + pd.Timedelta(hours=1)
    keep = ~(((start_ny.dayofweek == 4) & (start_ny.hour >= 17)) | (start_ny.dayofweek == 5))
    m2 = m[keep]
    sn = start_ny[keep]
    s_utc = sn.tz_localize('America/New_York', ambiguous=True, nonexistent='shift_forward').tz_convert('UTC').tz_localize(None)
    sm = mins(s_utc)
    return agg(m2, sm, sm + 240).assign(s=lambda b: b.e - 240)


def join(old, new):
    first = new.s.iloc[0] if len(new) else 1 << 60
    return pd.concat([old[old.s < first], new], ignore_index=True)


def atr(b, start_idx=0):
    h, l, c = b.h.values, b.l.values, b.c.values
    tr = h - l
    pc = np.r_[np.nan, c[:-1]]
    tr2 = np.maximum(h, pc) - np.minimum(l, pc)
    tr = np.where(np.arange(len(h)) == start_idx, h - l, tr2)
    out = np.full(len(h), np.nan)
    if start_idx < len(h):
        out[start_idx:] = pd.Series(tr[start_idx:]).ewm(alpha=1 / 14, adjust=False).mean().values
    return out


def build(cut=None):
    m = load_m1()
    if cut is not None:
        m = m[m.t + 1 <= cut]
    t22 = int(mins([pd.Timestamp('2022-02-11')])[0])
    t21 = int(mins([pd.Timestamp('2021-01-01')])[0])
    new = m[m.t >= t22]
    old = m[(m.t >= t21) & (m.t < int(mins([pd.Timestamp('2022-02-14')])[0]))]
    T = {}
    T['m5'] = fixed(new, 5)
    T['m15'] = fixed(new, 15)
    h1old = fixed(old, 60)
    T['h1'] = join(h1old, fixed(new, 60))
    h4old = four_h(old)
    T['h4'] = join(h4old[h4old.s >= t21], four_h(new))
    T['h4'] = T['h4'][T['h4'].s >= int(mins([pd.Timestamp('2021-01-04')])[0]) - 600].reset_index(drop=True)
    # 日足: 1 時間足(始まり+2 時間の日付)。土は金、日は月
    hh = fixed(m, 60)
    day = pd.to_datetime((hh.s.values + 120) * 60, unit='s').normalize()
    wd = day.dayofweek
    day = day + pd.to_timedelta(np.where(wd == 5, -1, np.where(wd == 6, 1, 0)), unit='D')
    g = hh.assign(k=mins(day)).groupby('k', sort=True).agg(o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))
    d1 = g.reset_index()
    d1['e'] = d1.k + 22 * 60
    d1['s'] = d1.e - 1440
    last = int(m.t.iloc[-1]) + 1
    T['d1'] = d1[d1.e <= (last if cut is None else cut)].reset_index(drop=True)
    for k, b in T.items():
        si = int(np.searchsorted(b.e.values, t22, side='right')) if k != 'd1' else 0
        b['a'] = atr(b, si)
    T['m1'] = m
    return T


def mirror(b, s):
    if s == 1:
        return {k: b[k].values for k in ('e', 'o', 'h', 'l', 'c', 'a')}
    return {'e': b.e.values, 'o': -b.o.values, 'h': -b.l.values, 'l': -b.h.values, 'c': -b.c.values, 'a': b.a.values}


def pivots(B, nl, nr, ties):
    """(山の番号, 谷の番号)。ties=True は両側とも同じ値を含む"""
    res = []
    for x in (B['h'], -B['l']):
        s = pd.Series(x)
        n = len(x)
        left = s.shift(1).rolling(nl, min_periods=nl).max().values
        right = s[::-1].shift(1).rolling(nr, min_periods=nr).max().values[::-1]
        with np.errstate(invalid='ignore'):
            ok = ((x >= left) if ties else (x > left)) & (x >= right)
        res.append(np.nonzero(ok)[0])
    return res


class Side:
    def __init__(self, T, s):
        self.s = s
        self.B = {k: mirror(T[k], s) for k in ('m5', 'm15', 'h1', 'h4', 'd1')}
        self.P = {k: pivots(self.B[k], 5, 5, False) for k in ('h4', 'h1', 'd1')}
        self.Pd = pivots(self.B['d1'], 5, 5, True)
        self.P5 = pivots(self.B['m5'], 2, 2, True)
        self.droles = {}
        self.flows = {}


# ---------- 帯 ----------
def cluster(S, key, idxs_hi, idxs_lo, atr_now, n0):
    """元の座標でまとめ、見ている座標の (下, 上, 最初の足) を返す"""
    s = S.s
    B = S.B[key]
    items = []
    for i, kind in [(i, 1) for i in idxs_hi] + [(i, -1) for i in idxs_lo]:
        o, h, l, c = B['o'][i], B['h'][i], B['l'][i], B['c'][i]
        if s == -1:   # 元の座標へ。見ている山は元の谷
            o, h, l, c, kind = -o, -l, -h, -c, -kind
        if kind == 1:
            items.append((h, max(o, c), h, i))
        else:
            items.append((l, l, min(o, c), i))
    items.sort(key=lambda x: (round(x[0], 3), round(x[1], 3), round(x[2], 3), x[3]))
    out, cur = [], []
    for it in items:
        if cur and it[0] - cur[0][0] > 0.5 * atr_now + EPS:
            out.append(cur)
            cur = []
        cur.append(it)
    if cur:
        out.append(cur)
    res = []
    for g in out:
        lo, hi, first = min(x[1] for x in g), max(x[2] for x in g), min(x[3] for x in g)
        if hi - lo < 0.03 - EPS:
            mid = (hi + lo) / 2
            lo, hi = mid - 0.015, mid + 0.015
        if s == -1:
            lo, hi = -hi, -lo
        res.append((lo, hi, first))
    return res


def last4(mask):
    """mask が 4 本続き、その前はそうでない最初の足の番号"""
    m = mask.astype(np.int8)
    if len(m) < 4:
        return np.array([], int)
    run = m[:-3] & m[1:-2] & m[2:-1] & m[3:]
    prev = np.r_[0, m[:len(run) - 1]]
    return np.nonzero(run & (1 - prev))[0]


def breaks_intraday(S, n, lo, hi, after, up):
    """(抜けの時刻, 抜けの足の1時間足番号)。up=False は下向き"""
    b5, b1 = S.B['m5'], S.B['h1']
    n5, n1 = n['m5'], n['h1']
    sg = 1 if up else -1
    c5 = sg * b5['c'][:n5]
    o5 = sg * b5['o'][:n5]
    a5 = b5['a'][:n5]
    e5 = b5['e'][:n5]
    edge = sg * (hi if up else lo)
    out = []
    st = max(int(np.searchsorted(e5, after, side='right')), 1)
    if n5 - 1 > st:
        i = np.arange(st, n5 - 1)
        th = edge + 0.3 * a5[i]
        body = np.abs(c5 - o5)
        ok = (c5[i] >= th - EPS) & (c5[i - 1] < th - EPS) & (c5[i] > o5[i] + EPS) & (c5[i + 1] > c5[i] + EPS) & \
             ((body[i] >= a5[i] - EPS) | (body[i + 1] >= a5[i + 1] - EPS))
        out += [int(e5[j]) for j in i[ok]]
    c1 = sg * b1['c'][:n1]
    e1 = b1['e'][:n1]
    for j in last4(c1 > edge + 0.03 + EPS):
        if e1[j] > after:
            out.append(int(e1[j]))
    res = []
    for t in out:
        k = int(np.searchsorted(e1, t, side='left'))
        if k < n1:
            res.append((t, k))
    return res


def breaks_daily(S, n, lo, hi, after, up):
    """仮: 日足の力強い抜けは 5 分足の式を日足に当てた物"""
    b = S.B['d1']
    nd = n['d1']
    sg = 1 if up else -1
    c = sg * b['c'][:nd]
    o = sg * b['o'][:nd]
    a = b['a'][:nd]
    e = b['e'][:nd]
    edge = sg * (hi if up else lo)
    st = max(int(np.searchsorted(e, after, side='right')), 1)
    if nd - 1 <= st:
        return []
    i = np.arange(st, nd - 1)
    th = edge + 0.3 * a[i]
    body = np.abs(c - o)
    ok = (c[i] >= th - EPS) & (c[i - 1] < th - EPS) & (c[i] > o[i] + EPS) & (c[i + 1] > c[i] + EPS) & \
         ((body[i] >= a[i] - EPS) | (body[i + 1] >= a[i + 1] - EPS))
    return [(int(e[j]), int(j)) for j in i[ok]]


def with_near(brks, near_idx):
    """手前側の終値が前にある抜け → (近い終値の番号, 抜けの足番号, 時刻)"""
    res = []
    for t, k in brks:
        p = int(np.searchsorted(near_idx, k, side='left')) - 1
        if p >= 0:
            res.append((int(near_idx[p]), k, t))
    return res


def count_stops(H, L, C, lo, hi, start, stop_before):
    """start 番以後の触れた足から、数える止まりの数。stop_before = 抜けの足番号"""
    C2 = C
    n = len(C2)
    touch = np.nonzero((H[start:] >= lo - 0.03 - EPS) & (L[start:] <= hi + 0.03 + EPS))[0] + start
    if not len(touch):
        return 0, []
    cut = np.nonzero(np.diff(touch) >= 3)[0] + 1
    groups = np.split(touch, cut)
    below = C2 < lo - EPS
    above = C2 > hi + EPS
    outside = np.nonzero(below | above)[0]
    cnt, ends = 0, []
    for g in groups:
        f, l = int(g[0]), int(g[-1])
        p = int(np.searchsorted(outside, f, side='left')) - 1
        q = int(np.searchsorted(outside, l, side='right'))
        if p < 0 or q >= len(outside):
            continue
        a, c = int(outside[p]), int(outside[q])
        if below[a] and not above[f:l + 1].any() and below[c] and f < stop_before and c < stop_before:
            cnt += 1
            ends.append(l)
    return cnt, ends


def support(B, n, atr_arr, lo, hi, bk, price):
    """10・11。返り値 'ok' / 'wait' / 'broken'"""
    H, L, C = B['h'][:n], B['l'][:n], B['c'][:n]
    sup = None
    i = bk + 1
    away = np.nonzero((L[i:] > hi + 0.03 + EPS) & (C[i:] >= hi + atr_arr[i:n] - EPS))[0]
    if len(away):
        a = i + int(away[0]) + 1
        if a < n:
            ok = (L[a:] >= lo - 0.03 - EPS) & (L[a:] <= hi + 0.03 + EPS) & (C[a:] > hi + EPS) & (C[a - 1:n - 1] >= lo - 0.03 - EPS)
            w = np.nonzero(ok)[0]
            if len(w):
                sup = a + int(w[-1])
    frm = (sup if sup is not None else bk) + 1
    if (C[frm:] < lo - 0.03 - EPS).any() or (price is not None and price < lo - 0.03 - EPS):
        return 'broken'
    return 'ok' if sup is not None else 'wait'


def judge(S, n, lo, hi, first, price, daily):
    """役割が変わった帯 1 本。○ / まだ / ×"""
    key = 'd1' if daily else 'h1'
    brkf = breaks_daily if daily else breaks_intraday
    B = S.B[key]
    nb = n[key]
    H, L, C = B['h'][:nb], B['l'][:nb], B['c'][:nb]
    pk = 'd1' if daily else 'h4'
    pe = S.B[pk]['e']
    if first + 5 >= n[pk]:
        return '×'
    after = int(pe[first + 5])
    ups = brkf(S, n, lo, hi, after, True)
    if not ups:
        return '×'
    near = np.nonzero(C < lo - 0.03 - EPS)[0]
    cand = with_near(ups, near)
    if not cand:
        return '×'
    cand.sort(key=lambda x: (-x[0], x[1], x[2]))
    _, bk, bt = cand[0]
    wstart = max(n[pk] - (800 if daily else 600), 0)
    start = int(np.searchsorted(B['e'][:nb], pe[wstart], side='left'))

    def restart(bk_):
        # 前の抜けごとに、その後で最初に手前側へ閉じた足 = 戻り。一番後の戻りから数え直す
        ret = [int(near[p]) for p in (int(np.searchsorted(near, k, side='right')) for _, k in ups if k < bk_) if p < len(near)]
        ret = [x for x in ret if x < bk_]
        return max(start, max(ret) + 1) if ret else start

    st = restart(bk)
    if count_stops(H, L, C, lo, hi, st, bk)[0] < 2:
        return '×'
    atr_arr = B['a'][:nb]
    r = support(B, nb, atr_arr, lo, hi, bk, price)
    if r == 'broken':
        return '×'
    res = '○' if r == 'ok' else 'まだ'
    if not daily:
        a1 = B['a'][nb - 1]
        x = C[-120:]
        sg = np.where(x > hi + a1, 1, np.where(x < lo - a1, -1, 0))
        sg = sg[sg != 0]
        if int((np.diff(sg) != 0).sum()) >= 4:
            return '×'
        if hi - lo > S.B['h4']['a'][n['h4'] - 1] + EPS:
            return '×'
        if res == '○' and max(lo - price, price - hi, 0) > a1 + EPS:
            return '×'
    # 15 抜け返し
    downs = brkf(S, n, lo, hi, after, False)
    nearup = np.nonzero(C > hi + 0.03 + EPS)[0]
    back = [x for x in with_near(downs, nearup) if x[2] > bt]
    if not back:
        return res
    if daily:      # 日足は文が「抜け返されていない」だけ
        return '×'
    # 16
    _, pk_k, pt = max(back, key=lambda x: x[2])
    later = [x for x in cand if x[2] > pt]
    if not later or res != '○':
        return '×'
    nk = min(x[1] for x in later)
    seg_start = pk_k
    if count_stops(H, L, C, lo, hi, seg_start, nk)[0] < 2:
        return '×'
    if support(B, nb, atr_arr, lo, hi, nk, price) != 'ok':
        return '×'
    return '○'


def h4_roles(S, n, price):
    n4 = n['h4']
    a = S.B['h4']['a'][n4 - 1]
    hi_i, lo_i = S.P['h4']
    sel = lambda x: x[(x >= n4 - 600) & (x + 5 <= n4 - 1)]
    out = []
    for lo, hi, first in cluster(S, 'h4', sel(hi_i), sel(lo_i), a, n4):
        if max(lo - price, price - hi, 0) > a + EPS or price < lo - EPS:
            continue
        if judge(S, n, lo, hi, first, price, False) == '○':
            out.append((lo, hi))
    return out


def d1_roles(S, n):
    nd = n['d1']
    if nd in S.droles:
        return S.droles[nd]
    a = S.B['d1']['a'][nd - 1]
    hi_i, lo_i = S.Pd
    sel = lambda x: x[(x >= nd - 800 + 5) & (x + 5 <= nd - 1)]
    out = [(lo, hi) for lo, hi, first in cluster(S, 'd1', sel(hi_i), sel(lo_i), a, nd)
           if judge(S, n, lo, hi, first, None, True) == '○']
    S.droles[nd] = out
    return out


def unbroken(vals_idx, C, above):
    """(値, 足) の一覧から、後の終値が 1pip 以上向こうへ出た値を外す"""
    dead, all_ = set(), set()
    n = len(C)
    sm = np.r_[np.maximum.accumulate((C if above else -C)[::-1])[::-1], -np.inf]
    for v, i in vals_idx:
        key = round(float(v), 3)
        all_.add(key)
        vv = v if above else -v
        if sm[i + 1] >= vv + 0.01 - EPS:
            dead.add(key)
    return all_ - dead


def lines_h4(S, n):
    n4 = n['h4']
    B = S.B['h4']
    C = B['c'][:n4]
    out = []
    for arr, idx, up in ((B['h'], S.P['h4'][0], True), (B['l'], S.P['h4'][1], False)):
        ii = idx[(idx >= n4 - 600) & (idx + 5 <= n4 - 1)]
        out.append(unbroken([(arr[i], i) for i in ii], C, up))
    return sorted(out[0] | out[1])


def lines_d1(S, n):
    nd = n['d1']
    B = S.B['d1']
    C = B['c'][:nd]
    st = max(nd - 800, 0)
    win, dead = set(), set()
    for arr, idx, up in ((B['h'], S.Pd[0], True), (B['l'], S.Pd[1], False)):
        ok = idx[idx + 5 <= nd - 1]
        alive = unbroken([(arr[i], i) for i in ok], C, up)
        allv = {round(float(arr[i]), 3) for i in ok}
        dead |= allv - alive
        win |= {round(float(arr[i]), 3) for i in ok if i >= st + 5}
    return sorted(win - dead)


# ---------- 流れと戻りの帯 ----------
def flow(S, key, n):
    """流れ。各足の時点の (向き, 始点の番号, 端の番号)。S の座標で +1=上"""
    ck = (key,)
    if ck not in S.flows:
        B = S.B[key]
        H, L, C, O = B['h'], B['l'], B['c'], B['o']
        hi_i, lo_i = set(S.P[key][0].tolist()), set(S.P[key][1].tolist())
        seq = []          # (種類, 番号, 値)
        d, start, end = 0, None, None
        res = []
        minl, maxh = 0, 0

        def push(kind, j):
            v = H[j] if kind == 1 else L[j]
            if seq and seq[-1][0] == kind:
                if (v > seq[-1][2]) if kind == 1 else (v < seq[-1][2]):
                    seq[-1] = (kind, j, v)
            else:
                seq.append((kind, j, v))

        for i in range(len(C)):
            j = i - 5
            if j >= 0:
                a, b = j in hi_i, j in lo_i
                if a and b:
                    if C[j] > O[j]:
                        push(-1, j); push(1, j)
                    elif C[j] < O[j]:
                        push(1, j); push(-1, j)
                elif a:
                    push(1, j)
                elif b:
                    push(-1, j)
            if L[i] < L[minl]:
                minl = i
            if H[i] > H[maxh]:
                maxh = i
            lasth = next((x for x in reversed(seq) if x[0] == 1), None)
            lastl = next((x for x in reversed(seq) if x[0] == -1), None)
            if d == 0:
                if lasth and C[i] > lasth[2]:
                    d, end, start = 1, i, minl
                elif lastl and C[i] < lastl[2]:
                    d, end, start = -1, i, maxh
            elif d == 1:
                if H[i] > H[end]:
                    end = i
                low = next((x for x in reversed(seq) if x[0] == -1 and x[1] < end), None)
                if low and C[i] < low[2]:
                    d, start = -1, end
                    end = start + int(np.argmin(L[start:i + 1]))
            else:
                if L[i] < L[end]:
                    end = i
                top = next((x for x in reversed(seq) if x[0] == 1 and x[1] < end), None)
                if top and C[i] > top[2]:
                    d, start = 1, end
                    end = start + int(np.argmax(H[start:i + 1]))
            res.append((d, start, end))
        S.flows[ck] = res
    return S.flows[ck][n[key] - 1]


def retrace(S, n, key, n5_now):
    """入る向きの波の 50〜61.8% の帯 (下, 上, 端の番号) または None"""
    d, a, b = flow(S, key, n)
    if d != 1:     # 仮: 流れが入る向きでなければ波なし
        return None
    B = S.B[key]
    nb = n[key]
    start, end = float(B['l'][a]), float(B['h'][b])
    b5 = S.B['m5']
    j0 = int(np.searchsorted(b5['e'], B['e'][b], side='right'))
    if j0 < n5_now:
        mx = float(b5['h'][j0:n5_now].max())
        if mx > end + 0.03 + EPS:    # 仮: 端を取り直し、古い端からの一番安い所を始点
            k = j0 + int(np.argmax(b5['h'][j0:n5_now]))
            start, end = float(b5['l'][j0:k + 1].min()), mx
    size = end - start
    if size < B['a'][nb - 1] - EPS:   # 仮: 値幅 1 本より小さい波は使わない
        return None
    after_c = B['c'][b + 1:nb]
    if len(after_c) and (after_c < end - 0.786 * size - EPS).any():
        return None
    return (end - 0.618 * size, end - 0.5 * size, b)


def k31(S, n, key, band, price, n5):
    if band is None:
        return False
    lo, hi, b = band
    if lo - EPS <= price <= hi + EPS:
        return True
    b5 = S.B['m5']
    j0 = int(np.searchsorted(b5['e'], S.B[key]['e'][b], side='right'))
    if price > hi and j0 < n5 and (b5['l'][j0:n5] <= hi + EPS).any() and price - hi <= 0.25 * S.B[key]['a'][n[key] - 1] + EPS:
        return True   # 仮: 「近い」= その足の値幅 0.25 本分
    return False


# ---------- 戻りの先 ----------
def pullback_tip(S, T, n5):
    """仮: 5 分足に K14 の押し安値の作り方を当てる"""
    B = S.B['m5']
    H, L, C = B['h'], B['l'], B['c']
    i_now = n5 - 1
    hi = S.P5[0]
    hi = hi[(hi + 2 <= i_now) & (hi >= i_now - 499)]
    pair = None
    if len(hi) and hi[-1] <= i_now - 2 and C[i_now] > H[hi[-1]] + EPS:
        pair = (int(hi[-1]), i_now)
    else:
        for k in range(len(hi) - 1, 0, -1):
            p, t = int(hi[k - 1]), int(hi[k])
            if H[t] > H[p] + EPS and t >= p + 2:
                pair = (p, t)
                break
    if pair is None:
        return None
    p, t = pair
    cand = [(float(L[i]), i) for i in range(p + 1, t)]
    m1 = T['m1']
    mt, mh, ml = m1.t.values, m1.h.values, m1.l.values
    for idx, is_p in ((p, True), (t, False)):
        e = int(B['e'][idx])
        a, b = np.searchsorted(mt, e - 5), np.searchsorted(mt, e)
        if b - a < 2:
            continue
        h, l = (mh[a:b], ml[a:b]) if S.s == 1 else (-ml[a:b], -mh[a:b])
        jl, jh = int(np.argmin(l)), int(np.argmax(h))
        if jl != jh and ((jl > jh) if is_p else (jl < jh)):
            cand.append((float(L[idx]), idx))
    if not cand:
        return None
    v, i = min(cand, key=lambda x: (round(x[0], 3), x[1]))
    if (C[i + 1:n5] < v - EPS).any():
        i = i + int(np.argmin(L[i:n5]))
    return i


def reach_line(price, L, v, tol):
    if price < v - EPS or not len(L):
        return False
    return bool(((L[0] <= v + EPS) & (L[1] >= v - EPS)).any()) or abs(L[0].min() - v) <= tol + EPS


def reach_band(price, rng, lo, hi, tol):
    low, high = rng
    if price < lo - EPS or not len(low):
        return False
    m = float(low.min())
    return bool(((low <= hi + EPS) & (high >= lo - EPS)).any()) or (lo - tol - EPS <= m <= hi + tol + EPS)


# ---------- 反転の足 ----------
def pattern(B, i):
    o, h, l, c, A = B['o'][i], B['h'][i], B['l'][i], B['c'][i], B['a'][i]
    if not np.isfinite(A):
        return None
    po, ph, pl, pc = B['o'][i - 1], B['h'][i - 1], B['l'][i - 1], B['c'][i - 1]
    r = lambda x: round(float(x), 6)
    body = r(abs(c - o))
    low = r(min(o, c) - l)
    up = r(h - max(o, c))
    half = 0.5 * A
    if r(h - l) >= half - EPS and low >= half - EPS and low >= 2 * body - EPS and low >= 2 * up - EPS:
        return 'ピンバー'
    bull = c > o + EPS
    if bull and pc < po - EPS and o <= min(po, pc) + EPS and c >= max(po, pc) - EPS and body > abs(pc - po) + EPS and body >= half - EPS:
        return '包み足'
    if bull and h <= max(po, pc) + EPS and l >= min(po, pc) - EPS:
        return 'はらみ足'
    if bull and body >= 2 * A - EPS:
        return '大陽線'
    one = low > body + EPS and low >= half - EPS
    other = up > body + EPS and up >= half - EPS
    if one and not other:
        return '片側のひげ'
    return None


def answers(T, sides, row, mod_start):
    s = 1 if row['向き'] == '買い' else -1
    S = sides[s]
    t = int(mins([pd.Timestamp(row['入る時刻_utc'])])[0])
    n = {k: int(np.searchsorted(S.B[k]['e'], t, side='right')) for k in S.B}
    b5, b15 = S.B['m5'], S.B['m15']
    n5 = n['m5']
    price = float(b5['c'][n5 - 1])
    a4 = float(S.B['h4']['a'][n['h4'] - 1])

    h4l = lines_h4(S, n)
    d1l = lines_d1(S, n)
    r4 = h4_roles(S, n, price)
    rd = d1_roles(S, n)
    band4 = retrace(S, n, 'h4', n5)
    bandd = retrace(S, n, 'd1', n5)

    # ---- K09 ----
    tip = pullback_tip(S, T, n5)
    hits = []
    if tip is not None:
        rng = (b5['l'][tip:n5], b5['h'][tip:n5])
        tol = 0.25 * a4
        if any(reach_line(price, rng, v, tol) for v in h4l):
            hits.append('4時間線')
        if any(reach_line(price, rng, v, tol) for v in d1l):
            hits.append('日足線')
        if any(reach_band(price, rng, lo, hi, tol) for lo, hi in r4):
            hits.append('4時間役割帯')
        if any(reach_band(price, rng, lo, hi, tol) for lo, hi in rd):
            hits.append('日足役割帯')
    if k31(S, n, 'h4', band4, price, n5):
        hits.append('4時間戻り帯')
    if k31(S, n, 'd1', bandd, price, n5):
        hits.append('日足戻り帯')
    res = {'id': row['id'], 'K09': '○' if hits else '×', 'K09_hits': ';'.join(hits)}

    # ---- K40 ----
    bands = []    # (下, 上, 支える端, 名前)
    for nm, bd in (('4時間戻り帯', band4), ('日足戻り帯', bandd)):
        if bd is not None:
            bands.append((bd[0], bd[1], bd[0], nm))
    for v in h4l:
        bands.append((v - 0.03, v + 0.03, v, '4時間線'))
    for lo, hi in r4:
        bands.append((lo - 0.03, hi + 0.03, lo, '4時間役割帯'))
    for v in d1l:
        bands.append((v - 0.03, v + 0.03, v, '日足線'))
    for lo, hi in rd:
        bands.append((lo, hi, lo, '日足役割帯'))
    k40, ft, fk, ftf, fband = '×', '', '', '', ''
    st = mod_start.get(row['id'], '')
    if not st:
        k40 = 'まだ' if row['形'] in ('c', 'c_cf') else '×'
    elif not bands:
        k40 = '分からない'
    else:
        t0 = int(mins([pd.Timestamp(st)])[0])
        i0 = int(np.searchsorted(b5['e'], t0, side='left'))
        best = None
        if i0 < n5:
            feet = [('5分', b5, i, 0) for i in range(i0, n5)]
            j0 = int(np.searchsorted(b15['e'], b5['e'][i0], side='left'))
            feet += [('15分', b15, i, 1) for i in range(j0, n['m15'])]
            for tf, B, i, order in feet:
                pat = pattern(B, i)
                if pat is None:
                    continue
                for lo, hi, side_edge, nm in bands:
                    if B['l'][i] <= hi + EPS and B['h'][i] >= lo - EPS and price >= side_edge - EPS and B['c'][i] >= side_edge - EPS:
                        mid = (lo + hi) / 2
                        key = (-int(B['e'][i]), round(abs(float(B['l'][i]) - mid), 6), order)
                        if best is None or key < best[0]:
                            best = (key, int(B['e'][i]), pat, tf, nm)
        if best:
            k40 = '○'
            ft = pd.Timestamp(best[1] * 60, unit='s').strftime('%Y-%m-%dT%H:%M')
            fk, ftf, fband = best[2], best[3], best[4]
    res.update({'K40': k40, 'K40_時刻': ft, 'K40_種類': fk, 'K40_分足': ftf, 'K40_帯': fband,
                'r4': ';'.join(f'{min(s*a, s*b):.3f}-{max(s*a, s*b):.3f}' for a, b in r4),
                'n_bands': len(bands)})
    return res


def rows_and_starts():
    rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False, comment='#')
    main = rd(V7 / 'tables/step_dw7_main.csv.gz')
    ex = 'X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256'.split()
    main = main[~main.id.str.replace('_cf', '', regex=False).isin(ex)].reset_index(drop=True)
    fr = rd(V7 / 'tables/step_fr6_cols.csv.gz')
    return main, dict(zip(fr.id, fr['戻りの始まり']))


def main():
    mode, part, npart = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    mainr, starts = rows_and_starts()
    if mode == 'run':
        T = build()
        sides = {1: Side(T, 1), -1: Side(T, -1)}
        rows = mainr.iloc[part::npart]
        out = [answers(T, sides, r, starts) for r in rows.to_dict('records')]
        pd.DataFrame(out).to_csv(OUT / f'ans_{part}.csv', index=False)
        print('done', len(out))
    else:
        pick = mainr.iloc[np.linspace(0, len(mainr) - 1, 20).astype(int)].to_dict('records')[part::npart]
        out = []
        for r in pick:
            t = int(mins([pd.Timestamp(r['入る時刻_utc'])])[0])
            T = build(cut=t)
            sides = {1: Side(T, 1), -1: Side(T, -1)}
            out.append(answers(T, sides, r, starts))
        pd.DataFrame(out).to_csv(OUT / f'cut_{part}.csv', index=False)
        print('done', len(out))


if __name__ == '__main__':
    main()
