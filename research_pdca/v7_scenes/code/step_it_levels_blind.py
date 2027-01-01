# 実験。観測専用 / 売買未使用。items_text_levels.csv の「文」の列だけから K10 K17 K18 K52 K53 K54 K56 の ○× を作り直す。勝ち負けは計算しない。
import pandas as pd, numpy as np, re, gzip, os
T_ = 'tables/'; D = '/home/user/fx-royal-road-monitor/data/ohlc/'
END = pd.Timestamp('2024-02-01'); M5_START = pd.Timestamp('2022-02-11')
EPS = 1e-9

def m1(path):
    x = pd.read_csv(path, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
    x.index = pd.to_datetime(x.pop('DateTime'), format='%m/%d/%Y %H:%M:%S.%f')
    x.columns = ['o', 'h', 'l', 'c']
    return x[x.index < END]

M = pd.concat([m1(D + f'fxcm_m1_old/USDJPY_m1_{y}.csv.gz') for y in range(2015, 2022)] +
              [m1(D + f'fxcm_m1/USDJPY_m1_{y}.csv.gz') for y in (2022, 2023, 2024)]).sort_index()
M = M[~M.index.duplicated()]

def agg(x, key):
    return x.groupby(key).agg(h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))

class Bars:
    def __init__(s, df, close_times):
        s.t = close_times.values.astype('datetime64[ns]')
        s.h = df.h.values.round(3); s.l = df.l.values.round(3); s.c = df.c.values.round(3)
        pc = np.r_[np.nan, s.c[:-1]]
        tr = np.fmax(s.h - s.l, np.fmax(abs(s.h - pc), abs(s.l - pc)))
        s.atr = pd.Series(tr).ewm(alpha=1/14, adjust=False).mean().values
        s.idx = {t: i for i, t in enumerate(s.t)}
    def n(s, T):  # T に閉じた本数
        return int(np.searchsorted(s.t, np.datetime64(T, 'ns'), 'right'))

def intraday(x, mins):
    k = x.index.floor(f'{mins}min'); a = agg(x, k)
    return Bars(a, a.index + pd.Timedelta(minutes=mins))

B = {'M5': intraday(M[M.index >= M5_START], 5), 'M15': intraday(M[M.index >= M5_START], 15)}
h1 = intraday(M[(M.index >= '2021-01-01') & (M.index < M5_START)], 60)
sh = M.index + pd.Timedelta(hours=2); day = sh.normalize()
wd = day.weekday
day = day - pd.to_timedelta(np.where(wd == 5, 1, 0), unit='D') + pd.to_timedelta(np.where(wd == 6, 1, 0), unit='D')
da = agg(M, day)
DAY = Bars(da, da.index + pd.Timedelta(hours=22))
wk = da.index - pd.to_timedelta(da.index.weekday, unit='D')
wa = agg(da, wk)
WEEK = Bars(wa, wa.index + pd.Timedelta(days=4, hours=22))

# ---- 山谷(左右 k 本、同じ値も)
def pivots(b, upper, k=2):
    v = b.h if upper else -b.l
    ok = np.ones(len(v), bool); ok[:k] = False; ok[-k:] = False
    for d in range(1, k+1):
        ok[d:] &= v[d:] >= v[:-d]
        ok[:-d] &= v[:-d] >= v[d:]
    return np.nonzero(ok)[0]
PIV = {(tf, u): pivots(B[tf], u) for tf in B for u in (True, False)}

# ---- 斜めの線
def window(tf, upper, born, N):
    p = PIV[tf, upper]
    return p[np.searchsorted(p, born-N, 'left'):np.searchsorted(p, born-3, 'right')]

def all_lines(tf, upper, born, N, need_unbroken):
    b = B[tf]; p = window(tf, upper, born, N)
    v = b.h if upper else b.l; sg = 1 if upper else -1
    if len(p) == 0: return None, []
    s = int(p[np.argmax(sg*v[p])])  # 同じ値は古い方
    atr = b.atr[born-1]; out = []
    for e in p:
        e = int(e)
        if abs(e-s) < 20: continue
        a, c = min(s, e), max(s, e)
        sl = (v[c]-v[a])/(c-a)
        tch = []
        for q in p[(p >= a+4) & (p <= c-4)]:
            if abs(v[q] - (v[a]+sl*(q-a))) <= 0.25*atr + EPS and (not tch or q - tch[-1] >= 4):
                tch.append(int(q))
        if len(tch) < 2: continue
        if need_unbroken:
            i = np.arange(a, born)
            if np.any(sg*(b.c[a:born] - (v[a]+sl*(i-a))) > 0.001 + EPS): continue
        out.append(dict(a=a, b=c, e=e, s=s, sl=sl, tch=tuple(tch), av=v[a], bv=v[c], born=born, N=N))
    return s, out

CACHE = {}
def line(tf, upper, born, N):
    key = (tf, upper, born, N)
    if key not in CACHE:
        r = None
        if born >= N and len(window(tf, upper, born, N)) >= 4:
            _, ls = all_lines(tf, upper, born, N, True)
            if ls:
                r = sorted(ls, key=lambda d: (-round(abs(d['sl']), 10), -len(d['tch']), -d['b'], d['e']))[0]
        CACHE[key] = r
    return CACHE[key]

def born_range(n):
    return range(n, max(n-24, 60), -1)

def tri_name(tf, born, u, l):
    b = B[tf]
    left = max(u['a'], l['a']); k = born - left
    if k < 10: return None
    val = lambda d, i: d['av'] + d['sl']*(i-d['a'])
    wl = val(u, left) - val(l, left); wb = val(u, born) - val(l, born)
    if wl <= 0 or wb <= 0: return None
    dirn = lambda d: 0 if abs(d['sl']*k) <= 0.25*wl + EPS else (1 if d['sl'] > 0 else -1)
    du, dl = dirn(u), dirn(l); r = wb/wl
    if r <= 0.75 + EPS:
        if du == dl and du != 0: return 'ウェッジ'
        if du == -1 and dl == 1: return '対称三角'
        if du == 0 and dl == 1: return '上昇三角'
        if du == -1 and dl == 0: return '下降三角'
        return None
    if r <= 1.25 + EPS and du == dl and du != 0 and k <= 100 and left - k >= 0:
        mid = (val(u, left) + val(l, left))/2
        up = b.h[left-k:left].max() - mid >= 2*wl - EPS
        dn = mid - b.l[left-k:left].min() >= 2*wl - EPS
        # 下側に遠い足がある = 前の動きは上げ → 線は下向き(と読んだ)
        if up != dn and du == (-1 if dn else 1): return '旗'
    return None

TRI = {}
def tri_group(tf, n):
    if (tf, n) not in TRI:
        first = None; chosen = None
        for born in born_range(n):
            for N in (210, 120, 60):
                u = line(tf, True, born, N); l = line(tf, False, born, N)
                if not u or not l: continue
                nm = tri_name(tf, born, u, l)
                if not nm: continue
                g = (u, l, born, nm)
                first = first or g
                left = max(u['a'], l['a'])
                if all(any(x >= left for x in (d['a'], d['b']) + d['tch']) for d in (u, l)):
                    chosen = g; break
            if chosen: break
        TRI[tf, n] = chosen or first
    return TRI[tf, n]

def current_lines(tf, n):
    res = {}
    for upper in (True, False):
        got = {}
        for born in born_range(n):
            for N in (210, 120, 60):
                d = line(tf, upper, born, N)
                if d:
                    got.setdefault((d['a'], d['b']), (born, N)); break
        res[upper] = got
    g = tri_group(tf, n)
    if g:
        for upper, d in ((True, g[0]), (False, g[1])):
            key = (d['a'], d['b']); born = g[2]
            if key in res[upper]:
                for N in (210, 120, 60):
                    x = line(tf, upper, born, N)
                    if x and (x['a'], x['b']) == key and x['tch'] == d['tch']:
                        res[upper][key] = (born, N); break
            else:
                res[upper][key] = (born, d['N'])
    return res

def bar_index(tf, t):
    return B[tf].idx.get(np.datetime64(pd.Timestamp(t), 'ns'))

def find_current(tf, T, upper, a_t, b_t):
    a, b = bar_index(tf, a_t), bar_index(tf, b_t)
    if a is None or b is None: return None
    return current_lines(tf, B[tf].n(T))[upper].get((a, b))

# ---- 場面
main = pd.read_csv(T_ + 'step_dw7_main.csv.gz', comment='#')
final = open('FINAL32.md', encoding='utf-8').read()
hold = set(re.findall(r'[A-Z]+\d{4}', [l for l in final.splitlines() if '最後の 20(直しには使わない' in l][0].split(':', 1)[1]))
assert len(hold) == 20
main = main[~main.id.str.replace('_cf', '').isin(hold)]
ev = pd.read_csv(T_ + 'step_bn_events.csv.gz', comment='#').set_index('id')
tri = pd.read_csv(T_ + 'step_bl_tri.csv.gz', comment='#', usecols=['id', 'tf', 'found_t', 'found_ago_bars',
    'upper_a_t', 'upper_a_px', 'upper_b_t', 'upper_b_px', 'lower_a_t', 'lower_a_px', 'lower_b_t', 'lower_b_px', 'c_break_t']).set_index('id')
cols = ['side', 'type', 'tf', 'time_utc', 'a_t', 'a_px', 'b_t', 'b_px', 'line_px', 'after_touch_t', 'after_back_t', 'after_outcome']
LT = {}
for p, f in (('R', 'scene_lines_halfyear.csv'), ('X', 'scene_lines_2y_extra.csv')):
    x = pd.read_csv(T_ + f, comment='#', usecols=cols, low_memory=False)
    x = x[(x.after_outcome == '戻って返した') & (x.time_utc < '2024-02-01') & (x.after_back_t < '2024-02-01')]
    LT[p] = {k: g.to_dict('records') for k, g in x.groupby(['after_back_t', 'side'])}

def value_at(r, t5_close):  # その 5 分足の時の線の値
    if r['type'] != 1: return r['line_px']
    tf = r['tf']; b = B[tf]
    a, c = bar_index(tf, r['a_t']), bar_index(tf, r['b_t'])
    m = b.n(pd.Timestamp(t5_close) - pd.Timedelta(minutes=5))
    return r['a_px'] + (r['b_px']-r['a_px'])/(c-a)*(m-a)

def order_rows(rows, side, rank):
    same = {}
    for r in rows:
        k = (r['type'], r['tf'], r['a_t'], r['b_t'])
        if k not in same or r['time_utc'] > same[k][-1]['time_utc']:
            pass
        same.setdefault(k, []).append(r)
    def key(r):
        grp = same[r['type'], r['tf'], r['a_t'], r['b_t']]
        nw = max(grp, key=lambda z: z['time_utc'])
        if isinstance(nw['after_touch_t'], str):
            i = bar_index('M5', nw['after_touch_t'])
            px = B['M5'].l[i] if side == '買い' else B['M5'].h[i]
            diff = (0, round(abs(px - value_at(nw, nw['after_touch_t'])), 6))
        else:
            diff = (1, 0)
        return (rank[r['type']], diff, ['H4', 'H1', 'M15', 'M5'].index(r['tf']), r['line_px'], r['a_t'], r['b_t'])
    return sorted(rows, key=key)
R1 = {1: 0, 2: 1, 3: 1, 4: 2}
R2 = {2: 0, 3: 0, 4: 1, 1: 2}

# ---- K10
def swings_in(b, n, count, k):
    lo = max(0, n-count); h = b.h[lo:n]; l = b.l[lo:n]
    out = []
    for i in range(k, len(h)-k):
        if h[i] >= h[i-k:i+k+1].max(): out.append(h[i])
        if l[i] <= l[i-k:i+k+1].min(): out.append(l[i])
    return out

def old_points(b, upper):
    v = b.h if upper else -b.l; c = b.c if upper else -b.c
    out = []
    for i in range(5, len(v)-5):
        if v[i] > v[i-5:i].max() and v[i] >= v[i+1:i+6].max(): out.append(i)
    return out, v, c
OLD_D = {}; OLD_W = {}
for upper in (True, False):
    sg = 1 if upper else -1
    idx, v, c = old_points(DAY, upper); lst = []
    for i in idx:
        beat = []
        j = np.nonzero(c[i+1:] - v[i] > 0.01 + 1e-6)[0]
        if len(j): beat.append(DAY.t[i+1+j[0]])
        for b in (B['M5'], h1):
            s = np.searchsorted(b.t, DAY.t[i], 'right')
            j = np.nonzero(sg*b.c[s:] - v[i] >= 0.01 - 1e-6)[0]
            if len(j): beat.append(b.t[s+j[0]])
        lst.append((i, sg*v[i], min(beat) if beat else None))
    OLD_D[upper] = lst
    idx, v, c = old_points(WEEK, upper); lst = []
    for i in idx:
        j = np.nonzero(c[i+1:] - v[i] > 0.01 + 1e-6)[0]
        lst.append((i, sg*v[i], WEEK.t[i+1+j[0]] if len(j) else None))
    OLD_W[upper] = lst

def k10_walls(T, side, entry):
    buy = side == '買い'; sg = 1 if buy else -1; t64 = np.datetime64(T, 'ns')
    nd, nw = DAY.n(T), WEEK.n(T)
    walls = [('日足', x) for x in swings_in(DAY, nd, 800, 5)] + [('週足', x) for x in swings_in(WEEK, nw, 200, 2)]
    for i, px, bt in OLD_D[buy]:
        if i < nd-800 and not (bt is not None and bt <= t64): walls.append(('昔の日足', px))
    m5 = B['M5']
    s = np.searchsorted(m5.t, WEEK.t[nw-1], 'right'); e = m5.n(T)
    ext = (sg*m5.c[s:e]).max() if e > s else -1e18
    for i, px, bt in OLD_W[buy]:
        if i < nw-200 and not (bt is not None and bt <= t64) and not (ext - sg*px > 0.01 + 1e-6): walls.append(('昔の週足', px))
    walls.append(('1円', float(np.floor(entry)+1) if buy else float(np.ceil(entry)-1)))
    ahead = [(sg*(px-entry), nm, px) for nm, px in walls if sg*(px-entry) > 0.0005]
    return min(ahead) if ahead else None

out = []
def put(i, item, ans, why): out.append((i, item, ans, why))
unknown_info = []
for r in main.itertuples(index=False):
    rid = r.id; base = rid.replace('_cf', ''); side = r.向き; buy = side == '買い'; sg = 1 if buy else -1
    E = pd.Timestamp(r.入る時刻_utc); entry = float(r.入る値段); stop = float(r.損切り); target = float(r.利確)
    m5 = B['M5']; ke = m5.n(E) - 1; atr5 = m5.atr[ke]
    # K52 K54 K56
    put(rid, 'K52', '○' if pd.notna(r.損切り) and pd.notna(r.利確) else '分からない', f'損切り={stop} 利確={target}')
    put(rid, 'K54', '○', '表の行は全部○(文の決め)')
    loss = round(sg*(entry-stop)*100, 1); gain = round(sg*(target-entry)*100, 1)
    put(rid, 'K56', '○' if gain/loss >= 2 - EPS else '×', f'損={loss} 得={gain} 比={gain/loss:.4f}')
    flat_out = False; bornN = None; sline = None
    if base.startswith('BL'):
        t = tri.loc[base]; tf = t.tf
        upper = buy
        atr_f = B[tf].atr[B[tf].n(t.found_t)-1]
        def shape(p):
            d = t[p+'_b_px'] - t[p+'_a_px']
            return 0 if abs(d) <= 0.25*atr_f + EPS else (1 if d > 0 else -1)
        su, sl_ = shape('upper'), shape('lower')
        flat_out = (buy and su == 0 and sl_ == 1) or ((not buy) and su == -1 and sl_ == 0)
        p = 'upper' if buy else 'lower'
        a, b = bar_index(tf, t[p+'_a_t']), bar_index(tf, t[p+'_b_t'])
        born = B[tf].n(t.found_t) - int(t.found_ago_bars)
        for N in (210, 120, 60):
            x = line(tf, upper, born, N)
            if x and (x['a'], x['b']) == (a, b): bornN = (born, N); break
        sline = (tf, upper, a, b)
        info = f'三角 {tf} 上={su} 下={sl_}'
        # K53
        j = m5.n(t.c_break_t) - 1 if not rid.endswith('_cf') else ke
        mm = B[tf].n(pd.Timestamp(m5.t[j-1]))
        av, bv = t[p+'_a_px'], t[p+'_b_px']
        lv = av + (bv-av)/(b-a)*(mm-a)
        w = sg*(lv-stop)
        put(rid, 'K53', '○' if w >= 0.5*atr5 - 1e-6 else '×', f'三角 線={lv:.5f} 幅={w:.5f} 0.5ATR={0.5*atr5:.5f}')
        k10tf = tf
    else:
        T = ev.loc[base, 't']
        rows = LT[base[0]].get((T, side), [])
        if not rows:
            unknown_info.append(rid)
            for it in ('K10', 'K17', 'K18', 'K53'): put(rid, it, '分からない', '線の表に行が無い')
            continue
        od = order_rows(rows, side, R1)
        sc = od[0]
        samek = lambda z: (z['type'], z['tf'], z['a_t'], z['b_t']) == (sc['type'], sc['tf'], sc['a_t'], sc['b_t'])
        cand = sorted([z for z in rows if samek(z)], key=lambda z: (str(z['after_touch_t']), z['time_utc']))
        # K10 の足
        k10tf = None
        for z in od:
            if z['type'] == 1 and z['tf'] in B and find_current(z['tf'], T, buy, z['a_t'], z['b_t']):
                k10tf = z['tf']; break
        if k10tf is None:
            k10tf = order_rows(rows, side, R2)[0]['tf']
            if k10tf not in B: k10tf = 'M15'
        z = cand[0]; ty = z['type']; info = f"場面の線 種類{ty} {z['tf']} a={z['a_t']} b={z['b_t']} T={T}"
        # K53
        if ty == 4:
            w = sg*(z['line_px']-stop)
            put(rid, 'K53', '○' if w > 1e-6 else '×', f"水平 線={z['line_px']} 幅={w:.4f}")
        elif ty == 2:
            p = PIV['M5', not buy]; p = p[p <= ke-2]
            v = m5.l if buy else m5.h
            q = p[sg*(z['line_px'] - v[p]) > EPS]
            px = v[q[-1]]; w = sg*(px-stop)
            put(rid, 'K53', '○' if w > 1e-6 else '×', f"首2 首={z['line_px']} 山谷={px} 足={m5.t[q[-1]]} 幅={w:.4f}")
        elif ty == 3:
            px = round(z['b_px'], 3); w = sg*(px-stop)
            put(rid, 'K53', '○' if w > 1e-6 else '×', f"首3 右肩={px} 幅={w:.4f}")
        else:
            tf = z['tf']; a, b = bar_index(tf, z['a_t']), bar_index(tf, z['b_t'])
            mm = B[tf].n(pd.Timestamp(m5.t[ke-1]))
            lv = z['a_px'] + (z['b_px']-z['a_px'])/(b-a)*(mm-a)
            w = sg*(lv-stop)
            put(rid, 'K53', '○' if w >= 0.5*atr5 - 1e-6 else '×', f'斜め {tf} 線={lv:.5f} 幅={w:.5f} 0.5ATR={0.5*atr5:.5f}')
        flat_out = ty != 1
        if ty == 1:
            tf = z['tf']
            bornN = find_current(tf, z['time_utc'], buy, z['a_t'], z['b_t'])
            sline = (tf, buy, bar_index(tf, z['a_t']), bar_index(tf, z['b_t']))
    # K10
    atr = B[k10tf].atr[B[k10tf].n(E)-1]
    wl = k10_walls(E, side, entry)
    put(rid, 'K10', '○' if wl[0] > 3*atr + EPS else '×', f'足={k10tf} 3ATR={3*atr:.5f} 距離={wl[0]:.4f} 壁={wl[1]} {wl[2]:.3f}')
    # K17 K18
    if flat_out:
        for it in ('K17', 'K18'): put(rid, it, '対象外', info)
        continue
    if bornN is None:
        for it in ('K17', 'K18'): put(rid, it, '分からない', info + ' 線が読み直せない')
        continue
    tf, upper, a, b = sline; born, N = bornN
    bb = B[tf]; v = bb.h if upper else bb.l; sgl = 1 if upper else -1
    p = window(tf, upper, born, N); s = int(p[np.argmax(sgl*v[p])])
    slope = (v[b]-v[a])/(b-a)
    atrb = bb.atr[born-1]; tch = []
    for q in p[(p >= a+4) & (p <= b-4)]:
        if abs(v[q]-(v[a]+slope*(q-a))) <= 0.25*atrb + EPS and (not tch or q-tch[-1] >= 4): tch.append(q)
    ok17 = s in (a, b) and b-a >= 20 and len(tch) >= 2
    put(rid, 'K17', '○' if ok17 else '×', f'{tf} born={born} N={N} s={s} a={a} b={b} 触れ={len(tch)}')
    _, cmp_ = all_lines(tf, upper, born, N, False)
    if not cmp_:
        put(rid, 'K18', '分からない', '比べる線が無い'); continue
    mx = max(abs(d['sl']) for d in cmp_)
    A = abs(slope) >= mx - EPS; I = a == s
    put(rid, 'K18', '○' if A or I else '×', f'{tf} born={born} N={N} 傾き={slope:.6f} 最大={mx:.6f} 1点目がs={"○" if I else "×"}')

res = pd.DataFrame(out, columns=['id', '項目', '答え', '理由の数字'])
res.to_csv(T_ + 'step_it_levels_blind.csv.gz', index=False, compression={'method': 'gzip', 'mtime': 0})
print(len(main), len(res), '線の行が無い', len(unknown_info), unknown_info[:10])
print(res.groupby(['項目', '答え']).size())
