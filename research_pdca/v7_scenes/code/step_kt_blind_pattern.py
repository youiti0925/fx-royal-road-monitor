"""K25・K33・K34・K38・K39・逆の型を、1分足と文(draft_count の文、決めの表)だけから作り直す。観測専用・実験。
勝ち負けは読まない。使い方:
  python3 -B step_kt_blind_pattern.py OUT.csv 開始番号 終了番号      (番号は対象の行の並び)
  python3 -B step_kt_blind_pattern.py OUT.csv 0 20 --cut            (入る時刻より後の足を消して、行ごとに作り直す)
文に無くて自分で決めた所には「仮:」と書いた。"""
import sys, glob, re, random
import numpy as np, pandas as pd

ROOT = '/home/user/fx-royal-road-monitor'
V7 = ROOT + '/research_pdca/v7_scenes'
TB = V7 + '/tables/'
EPS = 1e-9
END = pd.Timestamp('2024-02-01')
START = pd.Timestamp('2022-02-11')
DUR = {'M5': 5, 'M15': 15, 'H1': 60}
LR = {'M5': 2, 'M15': 2, 'H1': 5}
LR_LINE = {'M5': 2, 'M15': 2, 'H1': 5}      # 2本の線に使う山谷(文: 1時間は左右5本)


def rd(f, **k):
    return pd.read_csv(f, dtype=str, keep_default_na=False, comment='#', **k)


def load_m1():
    out = []
    for f in sorted(glob.glob(ROOT + '/data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')):
        d = pd.read_csv(f, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
        d['t'] = pd.to_datetime(d.DateTime, format='%m/%d/%Y %H:%M:%S.%f')
        d = d[d.t < END]
        out.append(d[['t', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose']])
    d = pd.concat(out).sort_values('t').drop_duplicates('t').set_index('t')
    d.columns = ['o', 'h', 'l', 'c']
    return d


class Bars:
    def __init__(self, m1, tf):
        rule = {'M5': '5min', 'M15': '15min', 'H1': '1h'}[tf]
        g = m1.resample(rule, label='left', closed='left').agg({'o': 'first', 'h': 'max', 'l': 'min', 'c': 'last'}).dropna()
        if tf != 'H1':
            g = g[g.index >= START]
        self.tf = tf
        self.open = g.index.values.astype('datetime64[m]').astype(np.int64)
        self.ct = self.open + DUR[tf]
        self.o, self.h, self.l, self.c = (g[k].values.astype(float) for k in 'ohlc')
        # ATR は 2022-02-11 以後の足だけ
        i0 = int(np.searchsorted(self.open, tmin(START)))
        self.atr = np.full(len(g), np.nan)
        pc = np.r_[self.c[i0], self.c[i0:-1]]
        tr = np.maximum(self.h[i0:], pc) - np.minimum(self.l[i0:], pc)
        self.atr[i0:] = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
        if i0:
            self.atr[:i0] = self.atr[i0]
        k = LR[tf]
        n = len(g)
        self.peak = np.zeros(n, bool)
        self.trough = np.zeros(n, bool)
        for i in range(k, n - k):
            if tf == 'H1':
                self.peak[i] = self.h[i] > self.h[i - k:i].max() and self.h[i] >= self.h[i + 1:i + k + 1].max()
                self.trough[i] = self.l[i] < self.l[i - k:i].min() and self.l[i] <= self.l[i + 1:i + k + 1].min()
            else:
                self.peak[i] = self.h[i] >= self.h[i - k:i + k + 1].max()
                self.trough[i] = self.l[i] <= self.l[i - k:i + k + 1].min()
        self.pk = np.flatnonzero(self.peak)
        self.tr_ = np.flatnonzero(self.trough)

    def n_at(self, t):
        return int(np.searchsorted(self.ct, t, side='right'))

    def idx_of(self, t):
        """閉じた時刻 t の足の番号"""
        i = int(np.searchsorted(self.ct, t))
        return i


def tmin(ts):
    return int(np.datetime64(pd.Timestamp(ts), 'm').astype(np.int64))


class Market:
    def __init__(self, m1):
        self.B = {tf: Bars(m1, tf) for tf in DUR}
        self.cache = {}

    # ---- 斜めの線1本 ----
    def fit(self, tf, born, N, up):
        key = (tf, born, N, up)
        if key in self.cache:
            return self.cache[key]
        b = self.B[tf]
        res = None
        if born >= N and born <= len(b.c):
            sw = b.pk if up else b.tr_
            px = b.h if up else b.l
            sg = 1.0 if up else -1.0
            last = born - max(3, LR_LINE[tf] + 1)      # 右の本数が born までに閉じた山谷だけ(先の足を使わない)
            q = sw[np.searchsorted(sw, born - N):np.searchsorted(sw, last, side='right')]
            if len(q) >= 4:
                s = int(q[np.argmax(sg * px[q])])
                atr = b.atr[born - 1]
                best = None
                for e in q:
                    e = int(e)
                    if abs(e - s) < 20:
                        continue
                    a, z = min(s, e), max(s, e)
                    sl = (px[z] - px[a]) / (z - a)
                    xs = np.arange(a, born)
                    if np.any(sg * (b.c[a:born] - (px[a] + sl * (xs - a))) > 0.001):
                        continue
                    mid = sw[np.searchsorted(sw, a + 4):np.searchsorted(sw, z - 4, side='right')]
                    touch = []
                    for m in mid:
                        if abs(px[m] - (px[a] + sl * (m - a))) <= 0.25 * atr + EPS and (not touch or m - touch[-1] >= 4):
                            touch.append(int(m))
                    if len(touch) < 2:
                        continue
                    k = (abs(sl), len(touch), z)
                    if best is None or k > best[0]:
                        best = (k, dict(a=a, b=z, pa=px[a], pb=px[z], sl=sl, touch=touch, up=up))
                if best:
                    res = best[1]
        self.cache[key] = res
        return res

    def name25(self, tf, born, u, lw):
        b = self.B[tf]
        L = max(u['a'], lw['a'])
        span = born - L
        if span < 10:
            return None
        uL, lL = val(u, L), val(lw, L)
        w0 = uL - lL
        wn = val(u, born) - val(lw, born)
        if w0 <= 0 or wn <= 0:
            return None
        sgn = lambda sl: 0 if abs(sl * span) <= 0.25 * w0 + EPS else (1 if sl > 0 else -1)
        us, ds = sgn(u['sl']), sgn(lw['sl'])
        if wn <= 0.75 * w0 + EPS:
            if us == ds and us != 0:
                return '上昇ウェッジ' if us > 0 else '下降ウェッジ'
            return {(-1, 1): '対称三角', (0, 1): '上昇三角', (-1, 0): '下降三角'}.get((us, ds))
        if wn <= 1.25 * w0 + EPS and us == ds and us != 0 and span <= 100 and L - span >= 0:
            mid = (uL + lL) / 2
            up_pole = mid - b.l[L - span:L].min() >= 2 * w0 - EPS
            dn_pole = b.h[L - span:L].max() - mid >= 2 * w0 - EPS
            pole = 1 if (up_pole and not dn_pole) else (-1 if (dn_pole and not up_pole) else 0)
            if pole == -us:
                return '上昇フラッグ' if pole > 0 else '下降フラッグ'
        return None

    def two(self, tf, n):
        """型の2本。戻り (上, 下, 名前) か None"""
        key = ('two', tf, n)
        if key in self.cache:
            return self.cache[key]
        first = res = None
        for born in range(n, max(n - 24, 60), -1):
            for N in (210, 120, 60):
                u = self.fit(tf, born, N, True)
                if u is None:
                    continue
                lw = self.fit(tf, born, N, False)
                if lw is None:
                    continue
                nm = self.name25(tf, born, u, lw)
                if not nm:
                    continue
                if first is None:
                    first = (u, lw, '線の抜けだけ(型なし)')
                L = max(u['a'], lw['a'])
                if all(max([x['a'], x['b']] + x['touch']) >= L for x in (u, lw)):
                    res = (u, lw, nm)
                    break
            if res:
                break
        res = res or first
        self.cache[key] = res
        return res

    def newest_slants(self, tf, n):
        out = []
        for up in (True, False):
            best = None
            for born in range(n, max(n - 24, 60), -1):
                for N in (210, 120, 60):
                    x = self.fit(tf, born, N, up)
                    if x is not None and (best is None or x['b'] > best['b']):
                        best = x      # 仮: 一番新しい = 2点目が新しい物
            out.append(best)
        return out


def val(line, x):
    return line['pa'] + line['sl'] * (x - line['a'])


TRI = ('対称三角', '上昇三角', '下降三角')
WEDGE = ('上昇ウェッジ', '下降ウェッジ')
FLAG = ('上昇フラッグ', '下降フラッグ')


class Row:
    def __init__(self, mk, info):
        self.mk = mk
        self.__dict__.update(info)          # id, form, s, T, E, tf, ...
        self.B5 = mk.B['M5']
        self.last5 = self.B5.n_at(self.T) - 1

    # ---- 抜けの状態 ----
    def dist(self, line_at, sg, i):
        return sg * (self.B5.c[i] - line_at(i))

    def read_start(self, line_at, sg, lower, atf):
        b5, ba = self.B5, self.mk.B[atf]
        for k in range(self.last5, lower - 1, -1):
            j = ba.n_at(b5.ct[k]) - 1
            band = max(0.25 * ba.atr[j], 0.01)
            if self.dist(line_at, sg, k) < -band:
                return k + 1
        return lower

    def state(self, line_at, sg, start):
        b5 = self.B5
        brk = None
        phase = 0       # 0 中 1 外(確かめ前) 2 確かめ済み
        last = ('抜けていない', None)
        armed = None    # (番号, 外向き)
        back = ret = False
        for i in range(max(start, 1), self.last5 + 1):
            line = line_at(i)
            d = sg * (b5.c[i] - line)
            if phase == 0:
                if d > 0:
                    phase, brk = 1, i
                    armed = (i, d) if d >= 0.3 * b5.atr[i] - EPS else None
                continue
            if phase == 1:
                if d <= 0:
                    phase, armed, last = 0, None, ('抜け失敗', brk)
                    continue
                if armed and armed[0] == i - 1 and d - armed[1] > EPS:
                    phase, back, ret = 2, False, False
                    continue
                armed = (i, d) if d >= 0.3 * b5.atr[i] - EPS else None
                continue
            if d <= -0.3 * b5.atr[i] + 0.0:
                phase, armed, last = 0, None, ('抜け失敗', brk)
                continue
            if not back:
                ext = b5.l[i] if sg > 0 else b5.h[i]
                if sg * (ext - line) <= 0.01 + EPS:
                    back = True
            elif (sg > 0 and b5.c[i] > b5.h[i - 1]) or (sg < 0 and b5.c[i] < b5.l[i - 1]):
                ret = True
        if phase == 1:
            wait = armed is not None and armed[0] == self.last5
            return ('次の足待ち' if wait else '終値で抜けた'), brk
        if phase == 2:
            return ('戻って返した' if ret else '抜けた後に線へ戻った' if back else 'はっきり抜けた'), brk
        return last

    def line_state(self, tf, ln):
        b = self.mk.B[tf]
        sg = 1 if ln['up'] else -1
        opens = self.B5.open

        def at(i):
            return val(ln, int(np.searchsorted(b.ct, opens[i], side='right')))
        lower = int(np.searchsorted(self.B5.ct, b.open[ln['b']], side='right'))
        st = self.read_start(at, sg, lower, tf)
        return self.state(at, sg, st)

    def neck_state(self, tf, neck, sg, last_peak):
        b = self.mk.B[tf]
        at = lambda i: neck
        lower = int(np.searchsorted(self.B5.ct, b.ct[last_peak], side='right')) - 1
        lower = max(lower, 0)
        st = self.read_start(at, sg, lower, tf)
        return self.state(at, sg, st)

    def nform(self, tf, brk):
        return self.mk.B[tf].n_at(self.B5.open[brk])


DONE = ('はっきり抜けた', '抜けた後に線へ戻った', '戻って返した')
PRE = ('次の足待ち', '終値で抜けた')


def to_ans(state):
    return '○' if state in DONE else ('まだ' if state in PRE or state == '抜けていない' else '×')


# ---------------- 型 ----------------
def mirror(b, d):
    """d=-1(山の型・売り)はそのまま、d=+1(底の型・買い)は上下を返す"""
    if d < 0:
        return b.h, b.l, b.c, b.o, b.peak
    return -b.l, -b.h, -b.c, -b.o, b.trough


def low_bar(Lm, a, z):
    return a + 1 + int(np.argmin(Lm[a + 1:z]))


def make_pts(H, Lm, d, peaks):
    pts = [(p, -d, abs(H[p])) for p in peaks]
    for a, z in zip(peaks, peaks[1:]):
        m = low_bar(Lm, a, z)
        pts.append((m, d, abs(Lm[m])))
    return pts


def neck_type(mk, tf, n, d, three=False):
    b = mk.B[tf]
    H, Lm, C, O, sw = mirror(b, d)
    k = LR[tf]
    q = np.flatnonzero(sw[:max(n - k, 0)])
    q = q[q >= n - 210]
    if len(q) < (3 if three else 2):
        return None
    atr = b.atr[n - 1]
    peaks = None
    if three:
        a, m, e = (int(x) for x in q[-3:])
        hs = [H[a], H[m], H[e]]
        if m - a >= 2 and e - m >= 2 and max(hs) - min(hs) <= 0.5 * atr + EPS and not (H[m] - max(H[a], H[e]) >= 0.5 * atr - EPS):
            peaks, kind = [a, m, e], '三つ'
            ext = max(hs)
    else:
        if len(q) >= 3:
            a, m, e = (int(x) for x in q[-3:])
            if m - a >= 2 and e - m >= 2 and H[m] > H[a] and H[m] > H[e] and abs(H[a] - H[e]) <= 0.5 * atr + EPS:
                peaks, kind, ext = [a, m, e], '三尊', H[m]
        if peaks is None:
            a, e = (int(x) for x in q[-2:])
            if e - a >= 4 and abs(H[a] - H[e]) <= 0.5 * atr + EPS:
                peaks, kind, ext = [a, e], '二つ', max(H[a], H[e])
    if peaks is None:
        return None
    neckm = min(Lm[x + 1:z].min() for x, z in zip(peaks, peaks[1:]))
    after = C[peaks[-1] + 1:n]
    over = np.flatnonzero(after > ext + 0.01 + EPS)
    under = np.flatnonzero(after < neckm)
    broken = False
    if len(over):
        if not len(under) or over[0] < under[0]:
            return None
        broken = True
    names = {('二つ', -1): '二つの山', ('二つ', 1): '二つの底', ('三尊', -1): '三尊', ('三尊', 1): '逆三尊',
             ('三つ', -1): '三つの山', ('三つ', 1): '三つの底'}
    pts = make_pts(H, Lm, d, peaks)
    return dict(cat='three' if three else 'neck', name=names[(kind, d)], kind=kind, dir=d, tf=tf, n=n, peaks=peaks,
                neck=abs(neckm), broken=broken, ext=ext, pts=pts, established=len(under) > 0,
                new=max(b.ct[p[0]] for p in pts))


def shape(mk, ty, rounded=True):
    """首の型の形の決まり。True=合う"""
    b = mk.B[ty['tf']]
    H, Lm, C, O, sw = mirror(b, ty['dir'])
    pk = ty['peaks']
    atr = b.atr[ty['n'] - 1]
    lo = max(pk[0] - 20, 0)
    if H[lo:pk[-1] + 1].max() > ty['ext'] + EPS:
        return False
    if ty['kind'] == '三尊' or (ty['cat'] == 'scene' and len(pk) == 3):
        if H[pk[1]] - max(H[pk[0]], H[pk[2]]) < 0.5 * atr - EPS:
            return False
    if ty['kind'] == '三つ' and ty['cat'] == 'three':
        v = [(min(H[x], H[z]) - Lm[x + 1:z].min()) / atr for x, z in zip(pk, pk[1:])]
        if rounded:
            v = [round(float(x), 2) for x in v]
        if min(v) < 1.5 - EPS:
            return False
    return True


def scene_type(mk, row):
    ln = row.sline
    tf = ln['tf']
    b = mk.B[tf]
    n = b.n_at(row.T)
    nm = ln['name']
    d = -1 if ('山' in nm and '逆' not in nm) or ('三尊' in nm and '逆' not in nm) else 1
    H, Lm, C, O, sw = mirror(b, d)
    a, e = b.idx_of(tmin(ln['a_t'])), b.idx_of(tmin(ln['b_t']))
    peaks = [a, e]
    if ln['type'] == '3':
        mid = [i for i in range(a + 2, e - 1) if sw[i]]
        if mid:
            peaks = [a, max(mid, key=lambda i: H[i]), e]
    ext = max(H[p] for p in peaks)
    if len(peaks) == 3:
        ext = H[peaks[1]]
    neckm = min(Lm[x + 1:z].min() for x, z in zip(peaks, peaks[1:]))
    broken = bool(np.any(C[peaks[-1] + 1:n] > ext + EPS))
    kind = '三尊' if ln['type'] == '3' else '二つ'
    name = {('二つ', -1): '二つの山', ('二つ', 1): '二つの底', ('三尊', -1): '三尊', ('三尊', 1): '逆三尊'}[(kind, d)]
    pts = make_pts(H, Lm, d, peaks)
    return dict(cat='scene', name=name, kind=kind, dir=d, tf=tf, n=n, peaks=peaks, neck=abs(neckm), broken=broken,
                ext=ext, pts=pts, new=max(b.ct[p[0]] for p in pts))


def rename10(u, lw, nm):
    if nm in FLAG:
        return nm
    L = max(u['a'], lw['a'])
    Hh = val(u, L) - val(lw, L)
    sg = lambda x: 0 if abs(x['pb'] - x['pa']) <= 0.1 * Hh + EPS else (1 if x['pb'] > x['pa'] else -1)
    return {(0, 1): '上昇三角', (-1, 0): '下降三角', (-1, 1): '対称三角', (1, 1): '上昇ウェッジ', (-1, -1): '下降ウェッジ'}.get((sg(u), sg(lw)))


def line_points(mk, tf, u, lw, atr05):
    """2端と触れ + 0.5ATR の足した点。(上の足の番号, 下の足の番号)"""
    b = mk.B[tf]
    out = []
    for ln in (u, lw):
        sw = b.pk if ln['up'] else b.tr_
        px = b.h if ln['up'] else b.l
        used = [ln['a'], ln['b']] + list(ln['touch'])
        for m in sw[np.searchsorted(sw, ln['a'] + 4):np.searchsorted(sw, ln['b'] - 4, side='right')]:
            m = int(m)
            if abs(px[m] - val(ln, m)) <= 0.5 * atr05 + EPS and all(abs(m - x) >= 4 for x in used):
                used.append(m)
        out.append(used)
    return out


def mk_line_type(mk, tf, n, u, lw, name, pts_atr):
    b = mk.B[tf]
    d = 1 if name == '上昇フラッグ' else -1 if name == '下降フラッグ' else 0
    pts = [(i, 1, b.h[i]) for i in [u['a'], u['b']] + u['touch']] + [(i, -1, b.l[i]) for i in [lw['a'], lw['b']] + lw['touch']]
    return dict(cat='line', name=name, dir=d, tf=tf, n=n, u=u, lw=lw, pts=pts, broken=False, pts_atr=pts_atr,
                new=max(b.ct[p[0]] for p in pts))


def line_e2(mk, tf, n, atr_T=True):
    t2 = mk.two(tf, n)
    if t2:
        u, lw, nm25 = t2
    else:
        u, lw = mk.newest_slants(tf, n)
        if u is None or lw is None:
            return None
        L = max(u['a'], lw['a'])
        w0 = val(u, L) - val(lw, L)
        if not (w0 > 0 and val(u, n) - val(lw, n) <= 0.75 * w0 + EPS):
            return None
        nm25 = None
    name = rename10(u, lw, nm25)
    if name is None:
        return None
    return mk_line_type(mk, tf, n, u, lw, name, mk.B[tf].atr[n - 1])


def tri_lines(mk, tri, atr_time):
    """三角の一覧の2点から線を引き直す"""
    tf = tri['tf']
    b = mk.B[tf]
    j = b.n_at(atr_time) - 1
    atr = b.atr[j]
    out = []
    for side, up in (('upper', True), ('lower', False)):
        a, z = b.idx_of(tmin(tri[side + '_a_t'])), b.idx_of(tmin(tri[side + '_b_t']))
        pa, pb = float(tri[side + '_a_px']), float(tri[side + '_b_px'])
        sl = (pb - pa) / (z - a)
        sw = b.pk if up else b.tr_
        px = b.h if up else b.l
        touch = []
        for m in sw[np.searchsorted(sw, a + 4):np.searchsorted(sw, z - 4, side='right')]:
            if abs(px[m] - (pa + sl * (m - a))) <= 0.25 * atr + EPS and (not touch or m - touch[-1] >= 4):
                touch.append(int(m))
        out.append(dict(a=a, b=z, pa=pa, pb=pb, sl=sl, touch=touch, up=up))
    return out[0], out[1], atr


def line_tri(mk, row):
    tri = row.tri
    t = min(tmin(tri['c_entry_t']), row.T) if tri['c_entry_t'] else row.T
    u, lw, _ = tri_lines(mk, tri, t)
    _, _, atr_found = tri_lines(mk, tri, tmin(tri['found_t']))
    u2, lw2, _ = tri_lines(mk, tri, tmin(tri['found_t']))
    ty = mk_line_type(mk, tri['tf'], mk.B[tri['tf']].n_at(row.T), u, lw, tri['name'], atr_found)
    ty['k38_lines'] = (u2, lw2)
    return ty


# ---------------- 骨組み ----------------
def skeleton(mk, tf, w0, n, lr, mult):
    b = mk.B[tf]
    w0 = max(w0, 1)
    h, l, c = b.h, b.l, b.c
    tr = np.maximum(h[w0:n], c[w0 - 1:n - 1]) - np.minimum(l[w0:n], c[w0 - 1:n - 1])
    m = len(tr)
    if m == 0:
        return [], 0.0
    wa = np.full(m, 1e-9)
    if m >= 14:
        wa[13] = tr[:14].mean()
        for i in range(14, m):
            wa[i] = (wa[i - 1] * 13 + tr[i]) / 14
    sw = []
    for i in range(w0 + lr, n - lr):
        hi, lo = h[i - lr:i + lr + 1], l[i - lr:i + lr + 1]
        if h[i] >= hi.max() and h[i] - lo.min() >= 0.3 * wa[i - w0]:
            sw.append((i, 1, h[i]))
        if l[i] <= lo.min() and hi.max() - l[i] >= 0.3 * wa[i - w0]:
            sw.append((i, -1, l[i]))
    atr = tr[-14:].mean()
    kept = []
    for p in sw:
        if not kept:
            kept.append(p)
            continue
        q = kept[-1]
        more = p[1] == q[1] and p[1] * (p[2] - q[2]) > 0
        if p[0] - q[0] < 2:
            if more:
                kept[-1] = p
        elif p[1] != q[1]:
            if abs(p[2] - q[2]) >= mult * atr:
                kept.append(p)
        elif more:
            kept[-1] = p
    for _ in range(100):
        changed = False
        for k, p in enumerate(kept):
            lo = kept[k - 1][0] if k else w0 - 1
            hi = kept[k + 1][0] if k + 1 < len(kept) else n
            for q in sw:
                if lo < q[0] < hi and q[1] == p[1] and p[1] * (q[2] - kept[k][2]) > 0:
                    kept[k] = q
                    changed = True
        if not changed:
            break
    return kept, atr


# ---------------- 項目 ----------------
def k38(mk, row, ty, d_need=None):
    """○×"""
    s = row.s if d_need is None else d_need
    if ty is None:
        return '×'
    if ty['cat'] in ('neck', 'three', 'scene'):
        if ty['dir'] != s or ty['broken']:
            return '×'
        return '○' if shape(mk, ty) else '×'
    if ty['dir'] and ty['dir'] != s:
        return '×'
    u, lw = ty.get('k38_lines', (ty['u'], ty['lw']))
    tf = ty['tf']
    pu, pl = line_points(mk, tf, u, lw, ty['pts_atr'])
    frm = max(u['a'], lw['a'])
    if sum(x >= frm for x in pu) < 2 or sum(x >= frm for x in pl) < 2:
        return '×'
    if ty['name'] in FLAG:
        d = ty['dir']
        b = mk.B[tf]
        a = (u if d > 0 else lw)['a']
        n = b.n_at(row.T)
        sk, _ = skeleton(mk, tf, a - 170, n, 3, 0.8)
        prev = [p for p in sk if p[0] < a and p[1] == -d]
        if not prev:
            return '×'
        if d > 0:
            pole, ret = b.h[a] - prev[-1][2], b.h[a] - b.l[a + 1:n].min()
        else:
            pole, ret = prev[-1][2] - b.l[a], b.h[a + 1:n].max() - b.l[a]
        if not (pole > 0 and ret <= pole + EPS):
            return '×'
    return '○'


def k33(mk, row, ty):
    """(答え, 理由)"""
    if ty is None:
        return '×', 'type none'
    s = row.s
    if ty['dir'] and ty['dir'] != s:
        return '×', 'dir'
    if ty['broken']:
        return '×', 'broken'
    if ty['cat'] == 'line':
        ln = ty['u'] if s > 0 else ty['lw']
        st, brk = row.line_state(ty['tf'], ln)
        if ty['name'] not in FLAG:
            if st in DONE or st in PRE:
                x = row.nform(ty['tf'], brk)
                if val(ty['u'], x) <= val(ty['lw'], x):
                    return '×', 'cross'
            if st == '抜けていない':
                x = row.nform(ty['tf'], row.last5)
                if val(ty['u'], x) <= val(ty['lw'], x):
                    return '×', 'cross'
        ans = to_ans(st)
    else:
        if not shape(mk, ty):
            return '×', 'shape'
        st, brk = row.neck_state(ty['tf'], ty['neck'], ty['dir'], ty['peaks'][-1])
        ans = to_ans(st)
    if ans != '×' and k38(mk, row, ty) == '×':
        return '×', 'k38 shape'
    return ans, st


def k34(mk, row, ty):
    if ty is None or ty['name'] not in ('二つの山', '二つの底') or ty['dir'] != row.s or ty['broken'] and ty['cat'] != 'scene':
        return '対象外'
    b = mk.B[ty['tf']]
    H, Lm, C, O, sw = mirror(b, ty['dir'])
    p1, p2 = ty['peaks'][0], ty['peaks'][-1]
    A = b.atr[b.n_at(row.T) - 1]
    v = Lm[p1 + 1:p2].min()
    if not abs(H[p1] - H[p2]) / A <= 0.5 + EPS:
        return '×'
    if not (min(H[p1], H[p2]) - v) / A >= 1.5 - EPS:
        return '×'
    body = min(max(O[p1], C[p1]), max(O[p2], C[p2]))
    if p2 - p1 < 2 or not (body - C[p1 + 1:p2].min()) / A >= 0.5:
        return '×'
    return '○'


def k39(mk, row, ty, a38):
    if ty is None:
        return '対象外'
    if a38 != '○':
        return '×'
    b = mk.B[ty['tf']]
    n = b.n_at(row.T)
    pts = ty['pts']
    sk, atr = skeleton(mk, ty['tf'], min(p[0] for p in pts) - 20, n, 2, 0.8)
    hit = sum(any(q[1] == p[1] and abs(q[0] - p[0]) <= 2 and abs(q[2] - p[2]) <= 0.25 * atr + EPS for q in sk) for p in pts)
    return '○' if 4 * hit >= 3 * len(pts) else '×'


def candidates(mk, row):
    tf = row.ktf
    n = mk.B[tf].n_at(row.T)
    t3 = row.tf3
    n3 = mk.B[t3].n_at(row.T)
    if row.form == 'e2':
        line = line_e2(mk, tf, n)
    else:
        line = line_tri(mk, row)
    s = row.s
    return dict(line=line, neck=neck_type(mk, tf, n, s), three=neck_type(mk, t3, n3, s, True),
                neckr=neck_type(mk, tf, n, -s), threer=neck_type(mk, t3, n3, -s, True))


def view_type(mk, row, C):
    s = row.s
    ok = lambda ty: ty is not None and k33(mk, row, ty)[0] == '○'
    newest = lambda L: max([x for x in L if x is not None], key=lambda x: x['new'], default=None)
    if row.sline is not None:
        st = scene_type(mk, row)
        pick = st if ok(st) else None
        if pick is None:
            for key in ('line', 'neck', 'three'):
                x = C[key]
                if x is None or (key != 'line' and x['name'] == st['name'] and x['tf'] == st['tf']):
                    continue
                if ok(x):
                    pick = x
                    break
        pick = pick or st
    else:
        pick = None
        for key in ('line', 'neck', 'three'):
            if ok(C[key]):
                pick = C[key]
                break
        if pick is None:
            ln = C['line']
            pick = newest([C['neck'], C['three'], ln if ln is not None and ln['dir'] in (0, s) else None])
        if pick is None:
            pick = newest([C['neckr'], C['threer'], C['line']])
    if pick is not None and k33(mk, row, pick)[1] == 'cross':
        pick = None
        for keys in (('neck', 'three'), ('neckr', 'threer')):
            L = [C[k] for k in keys if C[k] is not None]
            if L:
                pick = newest([x for x in L if ok(x)]) or newest(L)
                break
    return pick


def reverse(mk, row, C):
    s = row.s
    res = []
    r = -s
    # 線
    ln = C['line']
    if ln is None:
        res.append('×')
    else:
        x = ln['u'] if r > 0 else ln['lw']
        st, brk = row.line_state(ln['tf'], x)
        a = '○' if st in DONE else 'まだ' if st in PRE else '×'
        if a != '×' and ln['name'] not in FLAG:
            i = row.nform(ln['tf'], brk)
            if val(ln['u'], i) <= val(ln['lw'], i):
                a = '×'
        if a != '×' and k38(mk, row, ln, r) == '×':
            a = '×'
        res.append(a)
    # 首
    if row.form != 'c_cf':
        tf = row.tf
        ty = neck_type(mk, tf, mk.B[tf].n_at(row.T), r)
        if ty is None or ty['broken']:
            res.append('×')
        else:
            key = lambda y: (y['name'], mk.B[y['tf']].ct[y['peaks'][0]], mk.B[y['tf']].ct[y['peaks'][-1]], round(float(y['neck']), 4))
            use = ty
            for t in ('M5', 'M15', 'H1'):
                y = neck_type(mk, t, mk.B[t].n_at(row.T), r)
                if y is not None and key(y) == key(ty):
                    use = y
                    break
            st, _ = row.neck_state(use['tf'], use['neck'], r, use['peaks'][-1])
            a = '○' if st in DONE else 'まだ'
            if row.form == 'e2' and ty['established']:
                sh = dict(ty)
                if sh['kind'] == '三つ':
                    sh['kind'] = 'x'
                if not shape(mk, sh):
                    a = '×'
            res.append(a)
    # 三つ
    ty = C['threer']
    if ty is None or ty['broken']:
        res.append('×')
    else:
        st, _ = row.neck_state(ty['tf'], ty['neck'], r, ty['peaks'][-1])
        a = '○' if st in DONE else 'まだ'
        if not shape(mk, ty, rounded=False):
            a = '×'
        res.append(a)
    return '○' if '○' in res else 'まだ' if 'まだ' in res else '×'


def k25_p2(mk, row, u, lw, tf):
    out = {}
    b = mk.B[tf]
    for ln, sg in ((u, 1), (lw, -1)):
        st, brk = row.line_state(tf, ln)
        conf = st in DONE
        valid = False
        if conf:
            x = row.nform(tf, brk)
            valid = val(u, x) - val(lw, x) > 0
        cand = False
        if st in PRE:
            x = row.nform(tf, brk)
            cand = val(u, x) - val(lw, x) > 0
        out[sg] = (conf, valid, cand)
    s = row.s
    n = b.n_at(row.T)
    wT = val(u, n) - val(lw, n)
    if out[s][1]:
        return '○'
    if out[-s][1]:
        return '×'
    if out[1][2] or out[-1][2] or ((row.E > val(u, n) or row.E < val(lw, n)) and wT > 0):
        return 'まだ'
    if out[1][0] or out[-1][0]:
        return '対象外'
    return '×' if wT > 0 else '対象外'


def k25_conv(mk, row, tf):
    b = mk.B[tf]
    n = b.n_at(row.T)
    t2 = mk.two(tf, n)
    if not t2 or t2[2] not in TRI + WEDGE:
        return '収束なし'
    u, lw = t2[0], t2[1]
    hi, lo = val(u, n), val(lw, n)
    if hi - lo <= 0:
        return '収束なし'
    if lo <= row.E <= hi:
        return '間'
    side = 1 if row.E > hi else -1
    st, _ = row.line_state(tf, u if side > 0 else lw)
    if st not in DONE:
        return '確かめ前'
    return '同じ向き' if side == row.s else '逆へ'


def k25(mk, row):
    parts = []
    if row.form == 'c_cf':
        parts.append(('P1', '○'))
    # P2
    if row.form == 'c' or (row.form == 'e2' and row.k25fix in ('○', '×')):
        L = None
        tri = row.tri if row.form == 'c' else row.same_tri
        if tri is not None:
            u, lw, _ = tri_lines(mk, tri, tmin(tri['found_t']))
            L = (u, lw, tri['tf'])
        else:
            tf = row.tf
            n = mk.B[tf].n_at(row.scene_t)
            t2 = mk.two(tf, n)
            if t2:
                L = (t2[0], t2[1], tf)
            else:
                u, lw = mk.newest_slants(tf, n)
                if u is not None and lw is not None:
                    L = (u, lw, tf)
        if L:
            parts.append(('P2', k25_p2(mk, row, *L)))
    # P3
    if row.form == 'e2':
        tfs = [row.tf, {'M5': 'M15', 'M15': 'H1'}[row.tf]]
    else:
        tfs = [{'M5': 'M15', 'M15': 'H1'}[row.tf]]
    order = ['間', '逆へ', '確かめ前', '同じ向き', '収束なし']
    st = min((k25_conv(mk, row, t) for t in tfs), key=order.index)
    parts.append(('P3', {'間': '×', '逆へ': '×', '確かめ前': 'まだ', '同じ向き': '○', '収束なし': '○'}[st]))
    vals = [v for _, v in parts]
    ans = '×' if '×' in vals else 'まだ' if 'まだ' in vals else '○' if '○' in vals else '対象外'
    return ans, ';'.join(f'{a}={v}' for a, v in parts) + ';conv=' + st


# ---------------- 行 ----------------
def load_rows():
    m = rd(TB + 'step_dw7_main.csv.gz')
    txt = open(V7 + '/FINAL32.md').read()
    last = re.search(r'最後の 20[^:]*:([^\n]*)', txt).group(1).split()
    assert len(last) == 20, last
    m = m[~m.id.str.replace('_cf', '').isin(last)]
    cols = ['id', 'time_utc', 'side', 'tf', 'rep_type', 'rep_line_id', 'scene_ids', 'rep_line_px']
    info, slines = {}, {}
    for per in ('halfyear', '2y_extra'):
        it = rd(TB + f'items45_{per}.csv.gz', usecols=cols)
        sl = rd(TB + f'scene_lines_{per}.csv', usecols=['id', 'type', 'tf', 'name', 'line_id', 'a_t', 'b_t'])
        byk = {(r['id'], r['line_id']): r for r in sl.to_dict('records')}
        for r in it.to_dict('records'):
            info[r['id']] = r
            if r['rep_type'] in ('2', '3'):
                for sid in re.findall(r'S\d+', r['scene_ids']):
                    if (sid, r['rep_line_id']) in byk:
                        slines[r['id']] = byk[(sid, r['rep_line_id'])]
                        break
    tris = rd(TB + 'step_bl_tri.csv.gz', usecols=['id', 'tf', 'name', 'found_t', 'upper_a_t', 'upper_a_px', 'upper_b_t',
                                               'upper_b_px', 'lower_a_t', 'lower_a_px', 'lower_b_t', 'lower_b_px',
                                               'c_side', 'c_break_t', 'c_line_px', 'c_entry_t']).to_dict('records')
    trid = {r['id']: r for r in tris}
    fix = dict(rd(TB + 'step_cx2b_cols.csv.gz', usecols=['id', 'K25_fix']).values.tolist())
    three_tf = dict(rd(TB + 'step_dn3_k33.csv.gz', usecols=['id', '足']).values.tolist())
    rows = []
    for r in m.to_dict('records'):
        i = r['id']
        s = 1 if r['向き'] == '買い' else -1
        d = dict(id=i, form=r['形'], s=s, T=tmin(r['入る時刻_utc']), E=float(r['入る値段']), main=r['組_合わせ'],
                 sline=None, tri=None, same_tri=None, k25fix=fix.get(i, ''), scene_t=None)
        if r['形'] == 'e2':
            x = info[i]
            d['tf'] = x['tf']
            d['scene_t'] = tmin(x['time_utc'])
            if x['rep_type'] in ('2', '3'):
                d['sline'] = slines[i]
        else:
            d['tri'] = trid[i.replace('_cf', '')]
            d['tf'] = d['tri']['tf']
        d['ktf'] = d['tf'] if d['tf'] in ('M5', 'M15') else 'M15'
        d['tf3'] = three_tf.get(i) or d['ktf']
        rows.append(d)
    return rows, tris


def same_tri(mk, row, tris):
    if row['form'] != 'e2':
        return None
    x = row['scene_t']
    px = row['rep_px']
    b5 = mk.B['M5']
    atr = b5.atr[b5.n_at(x) - 1]
    best = None
    for t in tris:
        if not t['c_break_t'] or not t['c_line_px']:
            continue
        bt = tmin(t['c_break_t'])
        if bt <= x and x - bt <= 30 and (1 if t['c_side'] == '上' else -1) == row['s'] and abs(float(t['c_line_px']) - px) <= atr * 0.25 + EPS:
            if best is None or bt > tmin(best['c_break_t']):
                best = t
    return best


def rep_px():
    out = {}
    for per in ('halfyear', '2y_extra'):
        out.update(dict(rd(TB + f'items45_{per}.csv.gz', usecols=['id', 'rep_line_px']).values.tolist()))
    return out


def answer(mk, d, tris, px):
    d = dict(d)
    if d['form'] == 'e2':
        d['rep_px'] = float(px[d['id']])
        d['same_tri'] = same_tri(mk, d, [t for t in tris if t['c_break_t'] and tmin(t['c_break_t']) <= d['scene_t']])
    row = Row(mk, d)
    C = candidates(mk, row)
    ty = view_type(mk, row, C)
    a33, why = k33(mk, row, ty)
    a38 = k38(mk, row, ty)
    a25, why25 = k25(mk, row)
    return dict(id=row.id, main=row.main, K25=a25, K33=a33, K34=k34(mk, row, ty), K38=a38, K39=k39(mk, row, ty, a38),
                rev=reverse(mk, row, C), cat=ty['cat'] if ty else 'なし', name=ty['name'] if ty else '型なし',
                ttf=ty['tf'] if ty else '', why33=why, why25=why25)


def main():
    out, a, z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    rows, tris = load_rows()
    px = rep_px()
    m1 = load_m1()
    res = []
    if '--cut' in sys.argv:
        pick = random.Random(1).sample(range(len(rows)), z - a)
        for k in pick:
            d = rows[k]
            cut = m1[m1.index < pd.Timestamp(np.datetime64(d['T'], 'm'))]
            res.append(answer(Market(cut), d, tris, px))
    else:
        mk = Market(m1)
        for d in rows[a:z]:
            res.append(answer(mk, d, tris, px))
            if len(mk.cache) > 400000:
                mk.cache.clear()
    pd.DataFrame(res).to_csv(out, index=False)
    print(len(res), 'rows of', len(rows))


if __name__ == '__main__':
    main()
