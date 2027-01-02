# 実験。観測専用 / 売買未使用。K07 K08 K13 K14 K15 の○×を draft_count/items_text_flow.csv の「文」だけから作り直す。勝ち負けは計算しない。
# 場面の足(K14・K15): 文が指す step_fa2_cols は開いてはいけない step_fa* に当たるので読まない。
#   e2 は線の表から(after_back_t か after_back_t_m15 が入る時刻と同じで向きが同じ行。首→水平→斜めの順の1本目)。
#   c・c_cf と線が引けない e2 は 5分と15分の両方で出し、同じならその答え、違えば「分からない」。
import re, bisect
import numpy as np, pandas as pd

ROOT = '/home/user/fx-royal-road-monitor'
V7 = ROOT + '/research_pdca/v7_scenes'
END = pd.Timestamp('2024-02-01')
A0 = pd.Timestamp('2022-02-11')


def load(year, old=False):
    d = pd.read_csv(f"{ROOT}/data/ohlc/fxcm_m1{'_old' if old else ''}/USDJPY_m1_{year}.csv.gz",
                    usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
    d['t'] = pd.to_datetime(d.DateTime, format='%m/%d/%Y %H:%M:%S.%f')
    d = d[d.t < END]
    for a, b in zip('ohlc', ['BidOpen', 'BidHigh', 'BidLow', 'BidClose']):
        d[a] = np.rint(d[b] * 1000).astype(np.int64)   # 整数(1pip=10)
    return d[['t', 'o', 'h', 'l', 'c']].sort_values('t')


def agg(m, key):
    return m.groupby(key, sort=True).agg(o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))


def bars_min(m, n):
    g = agg(m, m.t.dt.floor(f'{n}min').rename('s')).reset_index()
    g['close'] = g.s + pd.Timedelta(minutes=n)
    return g


def bars_4h(m):
    ny = m.t.dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None)
    key = (ny - pd.Timedelta(hours=1)).dt.floor('4h') + pd.Timedelta(hours=1)
    g = agg(m, key.rename('ny')).reset_index()
    g = g[~((g.ny.dt.dayofweek == 4) & (g.ny.dt.hour >= 17))].reset_index(drop=True)

    def utc(x):
        return x.dt.tz_localize('America/New_York', ambiguous=True, nonexistent='shift_forward').dt.tz_convert('UTC').dt.tz_localize(None)
    g['s'] = utc(g.ny)
    g['close'] = utc(g.ny + pd.Timedelta(hours=4))
    return g.drop(columns='ny')


old = {y: load(y, True) for y in range(2015, 2022)}
new = pd.concat([load(y) for y in (2022, 2023, 2024)]).sort_values('t').reset_index(drop=True)
m1 = new[new.t >= A0].reset_index(drop=True)
pre = pd.concat([old[2021], new]).sort_values('t')


def joined(fn):
    a = fn(m1)
    b = fn(pre)
    return pd.concat([b[b.s < a.s.iloc[0]], a], ignore_index=True)


h1_all = pd.concat([bars_min(old[y], 60) for y in range(2015, 2022)] + [bars_min(new, 60)], ignore_index=True)
day = (h1_all.s + pd.Timedelta(hours=2)).dt.normalize()
day = day - pd.to_timedelta((day.dt.dayofweek == 5).astype(int), unit='D') + pd.to_timedelta((day.dt.dayofweek == 6).astype(int), unit='D')
D = agg(h1_all, day.rename('d')).reset_index()
D['close'] = D.d + pd.Timedelta(hours=22)
W = agg(h1_all, (day - pd.to_timedelta(day.dt.dayofweek, unit='D')).rename('d')).reset_index()
W['close'] = W.d + pd.Timedelta(days=4, hours=22)
last = new.t.iloc[-1] + pd.Timedelta(minutes=1)
D = D[D.close <= last].reset_index(drop=True)
W = W[W.close <= last].reset_index(drop=True)


class F:
    def __init__(self, df, R, mode):
        self.R = R
        self.o, self.h, self.l, self.c = (df[k].to_numpy() for k in 'ohlc')
        self.close = df.close.to_numpy().astype('datetime64[ns]')
        self.start = df.s.to_numpy().astype('datetime64[ns]') if 's' in df else None
        self.n = len(df)
        self.hi, self.lo = self.pivots(R, mode)

    def pivots(self, R, mode):
        h, l = self.h, self.l
        hi, lo = [], []
        for i in range(R, self.n - R):
            if mode == 'wide':    # 左は厳しく、右は以上
                if h[i] > h[i-R:i].max() and h[i] >= h[i+1:i+R+1].max():
                    hi.append(i)
                if l[i] < l[i-R:i].min() and l[i] <= l[i+1:i+R+1].min():
                    lo.append(i)
            else:
                if h[i] >= h[i-R:i+R+1].max():
                    hi.append(i)
                if l[i] <= l[i-R:i+R+1].min():
                    lo.append(i)
        return hi, lo

    def at(self, t):
        return int(np.searchsorted(self.close, np.datetime64(t), side='right')) - 1

    def last2(self, lst, i, since=0):
        k = bisect.bisect_right(lst, i - self.R)
        if k < 2 or lst[k-2] < since:
            return None
        return lst[k-2], lst[k-1]

    def shape(self, i):
        """形: +1/-1/0, 名前"""
        a, b = self.last2(self.hi, i), self.last2(self.lo, i)
        if a is None or b is None:
            return 0, '2つ無い'
        dh = self.h[a[1]] - self.h[a[0]]
        dl = self.l[b[1]] - self.l[b[0]]
        if dh > 10 and dl > 10:
            x = self.c[b[1]+1:i+1]
            return (0, '崩れ') if len(x) and x.min() < self.l[b[1]] - 10 else (1, '上')
        if dh < -10 and dl < -10:
            x = self.c[a[1]+1:i+1]
            return (0, '崩れ') if len(x) and x.max() > self.h[a[1]] + 10 else (-1, '下')
        return 0, 'レンジ'

    def flow(self, candle):
        """各足の (向き, 始点)"""
        o, h, l, c, R = self.o, self.h, self.l, self.c, self.R
        hs, ls = set(self.hi), set(self.lo)
        z = []   # (種類 +1山 -1谷, 足)
        d, end, st = 0, 0, 0
        dirs = np.zeros(self.n, int)
        sts = np.zeros(self.n, int)
        lomin = himax = 0

        def add(k, j):
            if z and z[-1][0] == k:
                p = z[-1][1]
                if (k == 1 and h[j] > h[p]) or (k == -1 and l[j] < l[p]):
                    z[-1] = (k, j)
            else:
                z.append((k, j))

        def newest(k, before=None):
            for kk, j in reversed(z):
                if kk == k and (before is None or j < before):
                    return j
            return None
        for i in range(self.n):
            if l[i] < l[lomin]:
                lomin = i
            if h[i] > h[himax]:
                himax = i
            j = i - R
            if j >= 0:
                H, L = j in hs, j in ls
                if H and L:
                    if not candle:
                        add(1, j); add(-1, j)
                    elif c[j] > o[j]:
                        add(-1, j); add(1, j)
                    elif c[j] < o[j]:
                        add(1, j); add(-1, j)
                elif H:
                    add(1, j)
                elif L:
                    add(-1, j)
            if d == 0:
                a, b = newest(1), newest(-1)
                if a is not None and c[i] > h[a]:
                    d, end, st = 1, i, lomin
                elif b is not None and c[i] < l[b]:
                    d, end, st = -1, i, himax
            elif d == 1:
                if h[i] > h[end]:
                    end = i
                p = newest(-1, end)
                if p is not None and c[i] < l[p]:
                    d, st = -1, end
                    end = st + int(np.argmin(l[st:i+1]))
            else:
                if l[i] < l[end]:
                    end = i
                p = newest(1, end)
                if p is not None and c[i] > h[p]:
                    d, st = 1, end
                    end = st + int(np.argmax(h[st:i+1]))
            dirs[i], sts[i] = d, st
        return dirs, sts

    def deep(self, dirs, sts):
        """深い戻りの決まり。dirs の向きと sts の始点(-1=始点なし)。返り: 読みの向き, 深く戻した事がある"""
        h, l, c = self.h, self.l, self.c
        out = np.array(dirs, int)
        flag = np.zeros(self.n, bool)
        key = None
        for i in range(self.n):
            d, st = int(dirs[i]), int(sts[i])
            if d == 0 or st < 0:
                key = None
                continue
            u = h if d == 1 else -l     # 上向きにそろえる
            if (d, st) != key:
                key = (d, st)
                end = st + int(np.argmax(u[st:i+1]))
                base = (d * (l if d == 1 else h)[st:end+1]).min()
                seg = d * c[end:i+1]
                dp = end + int(np.argmin(seg))
            elif u[i] > u[end]:
                end = i
                base = (d * (l if d == 1 else h)[st:end+1]).min()
                dp = i
            elif d * c[i] < d * c[dp]:
                dp = i
            top = u[end]
            size = top - base
            if size <= 0 or not (top - d * c[dp]) * 1000 > 618 * size:
                continue
            flag[i] = True
            ok = (top - d * c[i]) * 1000 <= 618 * size
            if ok:
                a, b = self.last2(self.hi, i, dp), self.last2(self.lo, i, dp)
                ok = a is not None and b is not None and d * (h[a[1]] - h[a[0]]) > 10 and d * (l[b[1]] - l[b[0]]) > 10
            if not ok:
                out[i] = 0
        return out, flag


frames = {
    'W': F(W.rename(columns={'d': 's'}), 5, 'wide'),
    'D': F(D.rename(columns={'d': 's'}), 5, 'wide'),
    'H4': F(joined(bars_4h), 5, 'wide'),
    'H1': F(joined(lambda m: bars_min(m, 60)), 5, 'wide'),
    'M15': F(bars_min(m1, 15), 2, 'tie'),
    'M5': F(bars_min(m1, 5), 2, 'tie'),
}
for k, f in frames.items():
    f.fd, f.fs = f.flow(True)
    f.read, f.flag = f.deep(f.fd, f.fs)
m15w = F(bars_min(m1, 15), 2, 'wide')

# 4時間の保つ向き
f4, fd = frames['H4'], frames['D']
R4, R4s = f4.flow(False)
Rd, _ = fd.flow(False)
hold = np.zeros(f4.n, int)
hst = np.full(f4.n, -1)
H = 0
start = -1
prevR = 0
dn = up = None   # [高値, 安値]
for i in range(f4.n):
    r = int(R4[i])
    if r != prevR and r == -1:
        s = R4s[i]
        dn = [f4.h[s], f4.l[s:i+1].min()]
    elif dn is not None:
        dn[1] = min(dn[1], f4.l[i])
    if r != prevR and r == 1:
        s = R4s[i]
        up = [f4.h[s:i+1].max(), f4.l[s]]
    elif up is not None:
        up[0] = max(up[0], f4.h[i])
    prevR = r
    before = H
    if r != 0 and r != H:
        j = fd.at(f4.close[i])
        dd = int(Rd[j]) if j >= 0 else 0
        if H == 0 or dd != H:
            H = r
        else:
            rec = dn if H == -1 else up
            size = rec[0] - rec[1]
            back = f4.c[i] - rec[1] if H == -1 else rec[0] - f4.c[i]
            if size > 0 and back * 1000 >= 618 * size:
                H = r
    if H != before:
        start = int(f4.fs[i]) if f4.fd[i] == H else -1
    hold[i], hst[i] = H, start
hread, _ = f4.deep(hold, hst)


def read4(i):
    F_ = int(f4.fd[i])
    if F_ != 0 and hold[i] == -F_ and f4.shape(i)[0] == F_ and not f4.flag[i]:
        return 0, True
    return int(hread[i]), False


def k14(foot, t, s):
    f = frames[foot]
    i = f.at(t)
    if s == 1:
        h, l, c, piv = f.h, f.l, f.c, f.hi
    else:
        h, l, c, piv = -f.l, -f.h, -f.c, f.lo
    hs = piv[bisect.bisect_left(piv, i - 499):bisect.bisect_right(piv, i - 2)]
    pair = None
    if hs and hs[-1] <= i - 2 and c[i] > h[hs[-1]]:
        pair = (hs[-1], i, '今の足')
    else:
        for k in range(len(hs) - 1, 0, -1):
            p, q = hs[k-1], hs[k]
            if h[q] > h[p] and q - p >= 2:
                pair = (p, q, '2山')
                break
    if pair is None:
        return '分からない', f'{foot} 組なし'
    p, q, how = pair
    cand = [(int(l[j]), j) for j in range(p + 1, q)]
    for j, isp in ((p, True), (q, False)):
        a = m1.t.searchsorted(pd.Timestamp(f.start[j]))
        b = m1.t.searchsorted(pd.Timestamp(f.close[j]))
        if b - a < 2:
            continue
        mh = m1.h.values[a:b] if s == 1 else -m1.l.values[a:b]
        ml = m1.l.values[a:b] if s == 1 else -m1.h.values[a:b]
        x, y = int(np.argmin(ml)), int(np.argmax(mh))
        if (x > y) if isp else (x < y):
            cand.append((int(l[j]), j))
    v, j = min(cand)
    broke = [k for k in range(j + 1, i + 1) if c[k] < v]
    def ts(k):
        return str(f.close[k])[:16]
    why = (f'{foot} {how} p={ts(p)}({abs(h[p])/1000:.3f}) t={ts(q)}({abs(h[q])/1000:.3f}) 押し={abs(v)/1000:.3f}@{ts(j)}'
           + (f' 割った終値={abs(c[broke[0]])/1000:.3f}@{ts(broke[0])}' if broke else ''))
    return ('×' if broke else '○'), why


def k15(foot, t, s):
    f = frames[foot]
    i = f.at(t)
    v = int(f.read[i])
    sh, nm = f.shape(i)
    return ('○' if v == s and sh == s else '×'), f'{foot} 読み={v} 形={nm} s={s}'


def run():
    sc = pd.read_csv(V7 + '/tables/step_dw7_main.csv.gz', comment='#')
    txt = open(V7 + '/FINAL32.md', encoding='utf-8').read()
    line = [x for x in txt.splitlines() if x.startswith('- 最後の 20')][0]
    ex = set(re.findall(r'(?:BL|R|X)\d{4}', line))
    assert len(ex) == 20
    sc = sc[~sc.id.str.replace('_cf', '').isin(ex)]
    assert len(sc) == 2869, len(sc)
    lines = {}
    for pre_, fn in (('R', 'halfyear'), ('X', '2y_extra')):
        L = pd.read_csv(f'{V7}/tables/scene_lines_{fn}.csv', comment='#',
                        usecols=['side', 'tf', 'name', 'after_back_t', 'after_back_t_m15'], dtype=str)
        L['ord'] = np.where(L.name.str.contains('首'), 0, np.where(L.name.str.startswith('水平'), 1, 2))
        for col in ('after_back_t', 'after_back_t_m15'):
            for n, r in enumerate(L.itertuples()):
                t = getattr(r, col)
                if isinstance(t, str):
                    lines.setdefault((pre_, t, r.side), []).append((r.ord, n, r.tf))
    rows = []
    for r in sc.itertuples():
        t = pd.Timestamp(r.入る時刻_utc)
        s = 1 if r.向き == '買い' else -1
        idx = {k: f.at(t) for k, f in frames.items()}
        V, Sh = {}, {}
        for k in ('W', 'D', 'H1'):
            V[k] = int(frames[k].read[idx[k]]) if idx[k] >= 0 else 0
        V['H4'], stop = read4(idx['H4'])
        for k in frames:
            Sh[k] = frames[k].shape(idx[k])
        rows.append((r.id, 'K07', '○', ' '.join(f'{k}={V[k]}' for k in ('W', 'D', 'H4', 'H1'))))
        vd, v4, Fd, F4 = V['D'], V['H4'], Sh['D'][0], Sh['H4'][0]
        bad4 = v4 == -s or F4 == -s
        if vd == 0 or Fd == 0:
            a = v4 == s and F4 != -s
        else:
            a = not (vd == -s or Fd == -s) and not bad4 and (vd == s or v4 == s)
        rows.append((r.id, 'K08', '○' if a else '×',
                     f's={s} V日={vd} F日={Sh["D"][1]} V4={v4} F4={Sh["H4"][1]} 保つ={hold[idx["H4"]]} 流れ4={f4.fd[idx["H4"]]} 止め={int(stop)}'))
        broken = [k for k in frames if Sh[k][1] in ('崩れ', '2つ無い')]
        if not broken:
            a13 = '○'
        else:
            ok = all(x.last2(x.hi, i) is not None and x.last2(x.lo, i) is not None
                     for x, i in ((frames['D'], idx['D']), (frames['H4'], idx['H4']), (frames['H1'], idx['H1']), (m15w, m15w.at(t))))
            a13 = '○' if ok else '分からない'
        rows.append((r.id, 'K13', a13, ' '.join(f'{k}={Sh[k][1]}' for k in frames)))
        foot = None
        if r.形 == 'e2':
            g = lines.get((r.id[0], r.入る時刻_utc, r.向き))
            if g:
                tf = min(g)[2]
                foot = tf if tf in ('M5', 'M15') else 'M15'
        for item, fn in (('K14', k14), ('K15', k15)):
            res = {ft: fn(ft, t, s) for ft in ('M5', 'M15')}
            if foot:
                a, why = res[foot]
                why = f'足={foot}(線) {why}'
            elif res['M5'][0] == res['M15'][0]:
                a, why = res['M5'][0], '足=不明(両方同じ)'
            else:
                a, why = '分からない', '足=不明(5分と15分で違う)'
            rows.append((r.id, item, a, why + f' || M5:{res["M5"][0]} {res["M5"][1]} || M15:{res["M15"][0]} {res["M15"][1]}'))
    out = pd.DataFrame(rows, columns=['id', '項目', '答え', '理由の数字'])
    out.to_csv(V7 + '/tables/step_it_flow_blind.csv.gz', index=False)
    print(out.groupby(['項目', '答え']).size())


if __name__ == '__main__':
    run()
