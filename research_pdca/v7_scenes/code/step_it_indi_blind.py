#!/usr/bin/env python3
# 実験。観測専用 / 売買未使用。K44・K45 を文(draft_count/items_text_indi.csv の「文」)だけから作り直す。勝ち負けは読まない。
# K45 で文が名前を挙げる「斜めの線:どの線が今あるか」は fz6_line_text.csv の文から作る。
# K44 は探し直しを作っていない(文の「今の答え」どおり ○ を置くだけ。独立の確かめではない)。
import os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
T_ = ROOT + '/research_pdca/v7_scenes/tables/'
OUT = T_ + 'step_it_indi_blind.csv.gz'
LAST20 = 'X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256'.split()


def load_bars():
    parts = []
    for y in (2022, 2023, 2024):
        d = pd.read_csv(f'{ROOT}/data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz', usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
        d.index = pd.to_datetime(d.pop('DateTime'), format='%m/%d/%Y %H:%M:%S.%f')
        parts.append(d[(d.index >= '2022-02-11') & (d.index < '2024-02-01')])
    m = pd.concat(parts).sort_index()
    out = {}
    for tf, mins in (('M5', 5), ('M15', 15)):
        g = m.groupby(m.index.floor(f'{mins}min'))
        o = pd.DataFrame({'o': g.BidOpen.first(), 'h': g.BidHigh.max(), 'l': g.BidLow.min(), 'c': g.BidClose.last()})
        o.index = o.index + pd.Timedelta(minutes=mins)
        h, l, c = o.h.values, o.l.values, o.c.values
        atr = np.empty(len(o))
        atr[0] = h[0] - l[0]
        for i in range(1, len(o)):
            tr = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
            atr[i] = atr[i - 1] + (tr - atr[i - 1]) / 14
        piv_h = [i for i in range(2, len(o) - 2) if h[i] >= h[i - 2:i + 3].max() - 1e-9]
        piv_l = [i for i in range(2, len(o) - 2) if l[i] <= l[i - 2:i + 3].min() + 1e-9]
        out[tf] = dict(t=o.index.values, h=h, l=l, c=c, atr=atr, up=np.array(piv_h), dn=np.array(piv_l))
    return out


BARS = load_bars()


def nclosed(tf, T):
    return int(np.searchsorted(BARS[tf]['t'], np.datetime64(T), side='right'))


# ---------- 斜めの線 ----------
_cache = {}


def draw(tf, upper, born, N):
    key = (tf, upper, born, N)
    if key in _cache:
        return _cache[key]
    B = BARS[tf]
    s_ = 1 if upper else -1
    y = s_ * (B['h'] if upper else B['l'])
    c = s_ * B['c']
    P = B['up'] if upper else B['dn']
    P = P[(P >= born - N) & (P <= born - 3)]
    res = None
    if born >= N and len(P) >= 4:
        s = int(P[np.argmax(y[P])])
        tol = 0.25 * B['atr'][born - 1]
        best = None
        for e in P:
            e = int(e)
            if abs(e - s) < 20:
                continue
            a, b = min(s, e), max(s, e)
            k = (y[b] - y[a]) / (b - a)
            cnt, last = 0, None
            for p in P:
                p = int(p)
                if a + 4 <= p <= b - 4 and abs(y[p] - (y[a] + k * (p - a))) <= tol + 1e-9:
                    if last is None or p - last >= 4:
                        cnt, last = cnt + 1, p
                        if cnt == 1:
                            first = p
            if cnt < 2:
                continue
            x = np.arange(a, born)
            if np.any(c[a:born] - (y[a] + k * (x - a)) > 0.001 + 1e-9):
                continue
            touches = []
            last = None
            for p in P:
                p = int(p)
                if a + 4 <= p <= b - 4 and abs(y[p] - (y[a] + k * (p - a))) <= tol + 1e-9 and (last is None or p - last >= 4):
                    touches.append(p)
                    last = p
            rank = (round(abs(k), 10), cnt, b)
            if best is None or rank > best[0]:
                best = (rank, dict(a=a, b=b, ya=s_ * y[a], k=s_ * k, pts=[a, b] + touches))
        if best:
            res = best[1]
    _cache[key] = res
    return res


def val(L, x):
    return L['ya'] + L['k'] * (x - L['a'])


def pattern(tf, U, D, born):
    B = BARS[tf]
    left = max(U['a'], D['a'])
    span = born - left
    if span < 10:
        return None
    wl = val(U, left) - val(D, left)
    wr = val(U, born) - val(D, born)
    if wl <= 0 or wr <= 0:
        return None
    sg = lambda k: 0 if abs(k * span) <= 0.25 * wl + 1e-9 else (1 if k > 0 else -1)
    u, d = sg(U['k']), sg(D['k'])
    same = u == d and u != 0
    if wr <= 0.75 * wl + 1e-9:
        if same:
            return 'wedge'
        if u == -1 and d == 1:
            return 'sym'
        if u == 0 and d == 1:
            return 'asc'
        if u == -1 and d == 0:
            return 'desc'
        return None
    if wr <= 1.25 * wl + 1e-9 and same and span <= 100 and left - span >= 0:
        mid = (val(U, left) + val(D, left)) / 2
        rose = mid - B['l'][left - span:left].min() >= 2 * wl   # 手前に下から上がって来た
        fell = B['h'][left - span:left].max() - mid >= 2 * wl
        if rose != fell and ((rose and u == -1) or (fell and u == 1)):
            return 'flag'
    return None


def lines_now(tf, upper, T):
    n = nclosed(tf, T)
    borns = range(n, max(n - 24, 60), -1)
    found = set()
    for born in borns:
        for N in (210, 120, 60):
            L = draw(tf, upper, born, N)
            if L:
                found.add((L['a'], L['b']))
                break
    first = chosen = None
    for born in borns:
        for N in (210, 120, 60):
            U, D = draw(tf, True, born, N), draw(tf, False, born, N)
            if not (U and D) or not pattern(tf, U, D, born):
                continue
            left = max(U['a'], D['a'])
            if first is None:
                first = (U, D)
            if any(p >= left for p in U['pts']) and any(p >= left for p in D['pts']):
                chosen = (U, D)
                break
        if chosen:
            break
    pat = chosen or first
    if pat:
        L = pat[0 if upper else 1]
        found.add((L['a'], L['b']))
    t = BARS[tf]['t']
    return {(pd.Timestamp(t[a]), pd.Timestamp(t[b])) for a, b in found}


# ---------- 場面と線 ----------
def load_scenes():
    d = pd.read_csv(T_ + 'step_dw7_main.csv.gz', skiprows=1)
    return d[~d.id.str.replace('_cf', '').isin(LAST20)]


def load_lines():
    out = {}
    for f, p in (('scene_lines_halfyear.csv', 'R'), ('scene_lines_2y_extra.csv', 'X')):
        L = pd.read_csv(T_ + f, skiprows=1, low_memory=False)
        B = L[L.after_outcome == '戻って返した'].copy()
        B['o'] = (B.side != '売り').astype(int)
        keys = sorted(set(zip(B.after_back_t, B.o)))
        ids = {k: f'{p}{i + 1:04d}' for i, k in enumerate(keys)}
        for k, g in B.groupby(['after_back_t', 'o']):
            out[ids[k]] = g
    return out


KIND = {1: '斜め', 2: '首', 3: '首', 4: '水平', 5: '水平'}
TFR = {'H4': 0, 'H1': 1, 'M15': 2, 'M5': 3}
m15 = lambda tf: 'M5' if tf == 'M5' else 'M15'


def touch_diff(r, buy):
    if pd.isna(r.after_touch_t):
        return None
    tt = pd.Timestamp(r.after_touch_t)
    j = nclosed('M5', tt) - 1
    ext = BARS['M5']['l' if buy else 'h'][j]
    if KIND[r.type] == '斜め':
        tf = r.tf
        t = BARS[tf]['t']
        a = int(np.searchsorted(t, np.datetime64(pd.Timestamp(r.a_t))))
        b = int(np.searchsorted(t, np.datetime64(pd.Timestamp(r.b_t))))
        m = nclosed(tf, tt - pd.Timedelta(minutes=5))
        v = r.a_px + (r.b_px - r.a_px) / (b - a) * (m - a)
    else:
        v = r.line_px
    return round(abs(ext - v), 6)


def representative(g, T, buy):
    rows = []
    for key, x in g.groupby(['type', 'tf', 'a_t', 'b_t'], sort=False):
        r = x.sort_values('time_utc').iloc[-1].copy()       # 差は抜けが一番新しい行
        r['after_touch_t'] = x.after_touch_t.min()          # 戻りの足が一番古い物
        rows.append(r)

    def ordered(rs):
        cnt = {}
        for r in rs:
            cnt[KIND[r.type]] = cnt.get(KIND[r.type], 0) + 1

        def key(r):
            d = touch_diff(r, buy) if cnt[KIND[r.type]] > 1 else 0
            return ({'首': 0, '水平': 1, '斜め': 2}[KIND[r.type]], d is None, d or 0, TFR[r.tf], r.line_px, r.a_t, r.b_t)
        return sorted(rs, key=key)

    sl = [r for r in rows if r.type == 1]
    if sl:
        for r in ordered(sl):
            if (pd.Timestamp(r.a_t), pd.Timestamp(r.b_t)) in lines_now(r.tf, buy, T):
                return r, '斜め(今も読まれている)'
    return ordered(rows)[0], '首→水平→斜めの順'


# ---------- K45 ----------
def ewm(x, a):
    o = np.empty(len(x))
    o[0] = x[0]
    for i in range(1, len(x)):
        o[i] = o[i - 1] + a * (x[i] - o[i - 1])
    return o


def k45(tf, T, buy):
    n = nclosed(tf, T)
    c = BARS[tf]['c'][max(0, n - 1000):n]
    N = len(c)
    if N < 140:
        return '分からない', f'足{N}本<140'
    ci = np.rint(c * 1000).astype(np.int64)
    cs = np.concatenate([[0], np.cumsum(ci)])
    S = lambda i, w: int(cs[i + 1] - cs[i + 1 - w])        # i で終わる w 本の和
    sd = lambda i: float(np.std(ci[i - 19:i + 1])) / 1000
    ma = lambda i: S(i, 20) / 20000
    i = N - 1
    width = [4 * sd(j) / ma(j) for j in range(N - 120, N)]
    less = sum(w < width[-1] for w in width)
    if less <= 24:
        return 'まだ', f'スクイーズ 幅{width[-1]:.6f} 小さい本数{less}/120'
    d20 = S(i, 20) - S(i - 10, 20)
    d75 = S(i, 75) - S(i - 10, 75)
    cross = S(i, 20) * 75 - S(i, 75) * 20
    up = d20 > 0 and d75 > 0 and cross > 0
    dn = d20 < 0 and d75 < 0 and cross < 0
    sg = 1 if buy else -1
    macd = ewm(c, 2 / 13) - ewm(c, 2 / 27)
    sig = ewm(macd, 2 / 10)
    hist = macd - sig
    if up or dn:
        A = sg * (int(ci[i]) * 20 - S(i, 20)) > 0 and sg * (S(i, 20) - S(i - 3, 20)) > 0
        v = [sg * macd[i] > 0, sg * (macd[i] - sig[i]) > 0, sg * (hist[i] - hist[i - 1]) > 0]
        Bm = sum(v) >= 2
        walk = sum(sg * (c[j] - (ma(j) - sg * sd(j))) < -1e-9 for j in range(N - 5, N))
        why = f'トレンド{"上" if up else "下"} A={int(A)} B={"".join(str(int(x)) for x in v)} 逆の歩き{walk}/5'
        if A and Bm:
            return ('分からない' if walk >= 3 else '○'), why
        if not A and not Bm:
            return '×', why
        return '分からない', why
    seg = ci[N - 49:]
    path = int(np.abs(np.diff(seg)).sum()) / 1000
    er = abs(int(seg[-1] - seg[0])) / 1000 / (path if path else 1e-9)
    if er > 0.20 + 1e-12:
        return '分からない', f'不明 効率{er:.4f}'
    df = np.diff(c)
    au = ewm(np.where(df > 0, df, 0.0), 1 / 14)[-1]
    ad = ewm(np.where(df < 0, -df, 0.0), 1 / 14)[-1]
    rsi = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    why = f'レンジ 効率{er:.4f} RSI{rsi:.3f} MACD-シグナル{macd[i] - sig[i]:.6f}'
    if rsi >= 70 or rsi <= 30:
        good = rsi <= 30 if buy else rsi >= 70
        return ('○' if good else '×'), why
    return ('○' if sg * (macd[i] - sig[i]) > 0 else '×'), why


def main():
    sc = load_scenes()
    lines = load_lines()
    tri = pd.read_csv(T_ + 'step_bl_tri.csv.gz', skiprows=1, usecols=['id', 'tf']).set_index('id').tf
    rows = []
    for r in sc.itertuples(index=False):
        sid, form, side = r.id, r.形, r.向き
        T = pd.Timestamp(r.入る時刻_utc)
        buy = side == '買い'
        if form == 'e2':
            g = lines[sid]
            assert (g.side == side).all() and pd.Timestamp(g.after_back_t.iloc[0]) <= T, sid
            tfs = {m15(x) for x in g.tf}
            if len(tfs) == 1:
                tf, how = tfs.pop(), '線の足が全部同じ'
            else:
                rep, how = representative(g, T, buy)
                tf = m15(rep.tf)
                how = f'分かれる:代表 {KIND[rep.type]} {rep.tf} a={rep.a_t} b={rep.b_t} {how}'
        else:
            tf, how = tri[sid.replace('_cf', '')], '三角を見つけた足'
        ans, why = k45(tf, T, buy)
        rows.append((sid, 'K44', '○', '文の「今の答え」による(場面の探し方の文に指標が無い)。探し直しは未実施'))
        rows.append((sid, 'K45', ans, f'{tf} T={T:%Y-%m-%dT%H:%M} {why} / {how}'))
    o = pd.DataFrame(rows, columns=['id', '項目', '答え', '理由の数字'])
    o.to_csv(OUT, index=False, compression={'method': 'gzip', 'mtime': 0})
    print(len(sc), o.groupby(['項目', '答え']).size().to_dict())


def check_slant():
    # 作った斜めの線の読み方の自己確認(線の行の抜けの時刻で、その 2 点が今ある線に入るか)。答えの表は使わない。
    hit = tot = 0
    L = load_lines()
    for sid, g in list(L.items())[::7]:
        for r in g[g.type == 1].itertuples():
            tot += 1
            hit += (pd.Timestamp(r.a_t), pd.Timestamp(r.b_t)) in lines_now(r.tf, r.side == '買い', pd.Timestamp(r.time_utc))
            if tot >= 150:
                break
        if tot >= 150:
            break
    print('斜めの線 再現', hit, '/', tot)


if __name__ == '__main__':
    check_slant() if sys.argv[1:] == ['slant'] else main()
