#!/usr/bin/env python3
# 実験。観測専用 / 売買未使用。K36 を notes/step_k36_rule.md の文だけから作り直す。勝ち負けは読まない。
# python -B step_gb2_blind_c.py FROM TO [--cut]   出力 scratchpad/k36/ans_FROM.csv(--cut は後の足を消した 20 行)
# 文に無い所で選んだ読み(R1〜R9):
#  R0 4 時間足の区切りは文に無い。最初の答えは世界時 0 時区切り。--ny は表と比べた後に足した読み(ニューヨーク 17 時区切り)。
#  R1 1 時間足・4 時間足は手元の一番古い 1 分足(日足と同じく 2015 年から)で作る。5 分足は文の通り 2022-02-11 から。
#  R2 山谷は見る本数の中の足だけで数える(左 5 本も範囲内)。
#  R3 まとめる幅の「その足の値幅」= その時間足の、入る時刻の ATR。K17 の「足」は山と谷を混ぜて並べる。
#  R4 「帯の外」(9)は ±3pips の外。10 の「足全体が帯の外」は安値>上端、28 の終値は上端より上。
#  R5 10・11・9 の「足」は 1 時間足。抜けより後 = 閉じた時刻が抜けの足より後。
#  R6 10 の「その次より後」= 離れた足の次の足から。
#  R7 「間が 3 本未満」= 触れた足どうしの間に挟まる足が 3 本未満。
#  R8 15 の「逆向きの抜け」は使った抜けより後のどれでも。16 で数える止まりは抜け返しの足と次の抜けの間。
#  R9 まだ の帯にも 12・13 の × を当てる。日足の帯は入れない(文 1 は 4 時間足と 1 時間足。決め 47 は日足も)。
import os, sys, glob
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = '/tmp/claude-0/s/297670254253/scratchpad/k36/'
Z = 0.03
E = 1e-9
START5 = np.datetime64('2022-02-11')


def load_m1():
    parts = []
    for f in sorted(glob.glob(ROOT + '/data/ohlc/fxcm_m1_old/USDJPY_m1_*.csv.gz') + glob.glob(ROOT + '/data/ohlc/fxcm_m1/USDJPY_m1_*.csv.gz')):
        y = int(f.split('_m1_')[-1][:4])
        if y > 2024:
            continue
        d = pd.read_csv(f, usecols=['DateTime', 'BidOpen', 'BidHigh', 'BidLow', 'BidClose'])
        d.index = pd.to_datetime(d.pop('DateTime'), format='%m/%d/%Y %H:%M:%S.%f')
        parts.append(d[d.index < '2024-02-01'])
    m = pd.concat(parts).sort_index()
    return m[~m.index.duplicated()]


def bars(m, mins):
    key = m.index.floor(f'{mins}min')
    if mins == 240 and '--ny' in sys.argv:
        ny = m.index.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None) + pd.Timedelta(hours=7)
        key = ny.floor('240min') - (ny - m.index)
    g = m.groupby(key)
    o = pd.DataFrame({'o': g.BidOpen.first(), 'h': g.BidHigh.max(), 'l': g.BidLow.min(), 'c': g.BidClose.last()})
    t = (o.index + pd.Timedelta(minutes=mins)).values
    b = {k: o[k].values for k in 'ohlc'}
    b['t'] = t
    h, l, c = b['h'], b['l'], b['c']
    tr = h - l
    tr[1:] = np.maximum.reduce([tr[1:], np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])])
    b['atr'] = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
    return b


def build(m, cutT=None):
    if cutT is not None:
        m = m[m.index < cutT]
    out = {}
    for tf, mins in (('M5', 5), ('H1', 60), ('H4', 240)):
        src = m[m.index >= pd.Timestamp(START5)] if tf == 'M5' else m
        b = bars(src, mins)
        if cutT is not None:
            n = int(np.searchsorted(b['t'], np.datetime64(cutT), 'right'))
            b = {k: v[:n] for k, v in b.items()}
        out[tf] = b
    return out


def pivots(b):
    h, l = pd.Series(b['h']), pd.Series(b['l'])
    lh = h.shift(1).rolling(5).max()
    rh = h[::-1].shift(1).rolling(5).max()[::-1]
    ll = l.shift(1).rolling(5).min()
    rl = l[::-1].shift(1).rolling(5).min()[::-1]
    return np.flatnonzero((h > lh + E) & (h >= rh - E)), np.flatnonzero((l < ll - E) & (l <= rl + E))


def bands(B, tf, look, n):
    """帯の一覧: (lo, hi, 最初の山谷の確定した時刻, 範囲の最初の足の時刻)"""
    b = B[tf]
    a = max(n - look, 0)
    PH, PL = B['piv'][tf]
    pts = []
    for i in PH[(PH >= a + 5) & (PH + 5 < n)]:
        pts.append((b['h'][i], max(b['o'][i], b['c'][i]), b['h'][i], i))
    for i in PL[(PL >= a + 5) & (PL + 5 < n)]:
        pts.append((b['l'][i], b['l'][i], min(b['o'][i], b['c'][i]), i))
    pts.sort()
    w = 0.5 * b['atr'][n - 1]
    res, grp = [], []
    for p in pts + [(1e9, 0, 0, 0)]:
        if grp and p[0] - grp[0][0] > w + E:
            lo, hi = min(q[1] for q in grp), max(q[2] for q in grp)
            if hi - lo < Z - E:
                mid = (hi + lo) / 2
                lo, hi = mid - Z / 2, mid + Z / 2
            i0 = min(q[3] for q in grp)
            res.append((lo, hi, b['t'][i0 + 5], b['t'][a]))
            grp = []
        grp.append(p)
    return res


def view(B, sg):
    """sg=-1 は上下を返した見方"""
    out = {}
    for tf in ('M5', 'H1', 'H4'):
        b = B[tf]
        if sg > 0:
            out[tf] = b
        else:
            out[tf] = dict(t=b['t'], atr=b['atr'], o=-b['o'], c=-b['c'], h=-b['l'], l=-b['h'])
    return out


def breaks(V, lo, hi, after, n5, n1):
    """上への抜け。(抜けの足の閉じた時刻) の一覧"""
    m, h = V['M5'], V['H1']
    res = []
    s = int(np.searchsorted(m['t'], after, 'right'))
    s = max(s, 1)
    if n5 - 1 > s:
        k = np.arange(s, n5 - 1)
        c, o, atr = m['c'], m['o'], m['atr']
        lv = hi + 0.3 * atr[k]
        ok = (c[k] >= lv - E) & (c[k - 1] < lv - E) & (c[k] > o[k] + E) & (c[k + 1] > c[k] + E)
        ok &= (np.abs(c[k] - o[k]) >= atr[k] - E) | (np.abs(c[k + 1] - o[k + 1]) >= atr[k + 1] - E)
        res += list(m['t'][k[ok]])
    s = int(np.searchsorted(h['t'], after, 'right'))
    s = max(s, 1)
    out = h['c'][:n1] > hi + Z + E
    if n1 - 3 > s:
        k = np.arange(s, n1 - 3)
        ok = out[k] & out[k + 1] & out[k + 2] & out[k + 3] & ~out[k - 1]
        res += list(h['t'][k[ok]])
    return sorted(set(res))


def choose(V, lo, brk, n1):
    h = V['H1']
    back = np.flatnonzero(h['c'][:n1] < lo - Z - E)
    best = None
    for t in brk:
        j = np.searchsorted(h['t'][back], t, 'left') - 1
        key = h['t'][back[j]] if j >= 0 else np.datetime64('1900-01-01')
        if best is None or key > best[0]:
            best = (key, t)
    return best[1]


def stops(V, lo, hi, t_from, t_break, n1):
    """t_from より後の 1 時間足で、手前から来て止まった回。外で閉じた足が t_break より前"""
    h = V['H1']
    c = h['c'][:n1]
    s = int(np.searchsorted(h['t'], t_from, 'right'))
    idx = s + np.flatnonzero((h['h'][s:n1] >= lo - Z - E) & (h['l'][s:n1] <= hi + Z + E))
    if not len(idx):
        return 0
    cut = np.flatnonzero(np.diff(idx) - (0 if '--gap2' in sys.argv else 1) >= 3) + 1   # --gap2: 比べた後に足した読み(番号の差が 3 未満を 1 回)
    above, below = c > hi + Z + E, c < lo - Z - E
    outs = np.flatnonzero(above | below)
    count = 0
    for g in np.split(idx, cut):
        a, z = g[0], g[-1]
        p = np.searchsorted(outs, a, 'left') - 1
        q = np.searchsorted(outs, z, 'right')
        if p < 0 or q >= len(outs) or not below[outs[p]] or not below[outs[q]]:
            continue
        if above[a:z + 1].any() or h['t'][outs[q]] >= t_break:
            continue
        count += 1
    return count


def support(V, lo, hi, t_break, p, n1):
    """10・11。戻り値 ○/まだ/× と段"""
    h = V['H1']
    c = h['c'][:n1]
    s = int(np.searchsorted(h['t'], t_break, 'right'))
    left = np.flatnonzero((h['l'][s:n1] > hi + E) & (c[s:] >= hi + h['atr'][s:n1] - E))
    sup = None
    if len(left):
        a = s + left[0] + 1
        k = np.arange(a, n1)
        ok = (h['h'][k] >= lo - Z - E) & (h['l'][k] <= hi + Z + E) & (c[k] > hi + E) & (c[k - 1] >= lo - Z - E)
        if ok.any():
            sup = k[ok][-1]
    after = sup + 1 if sup is not None else s
    if (c[after:] < lo - Z - E).any() or p < lo - Z - E:
        return '×'
    return '○' if sup is not None else 'まだ'


def judge(V, VR, band, p, n5, n1, atr1, atr4):
    """p・帯は買いの見方。戻り値 (答え, 段, 理由)"""
    lo, hi, conf, first = band
    brk = breaks(V, lo, hi, conf, n5, n1)
    stage = 0
    if not brk:
        nst = stops(V, lo, hi, first, np.datetime64('2100-01-01'), n1)
        return '×', 1 if nst >= 2 else 0, '抜け無し'
    t = choose(V, lo, brk, n1)
    if stops(V, lo, hi, first, t, n1) < 2:
        return '×', 2, '止まり不足'
    ans = support(V, lo, hi, t, p, n1)
    why = '支え' if ans == '○' else '支え待ち' if ans == 'まだ' else '割れた'
    rev = breaks(VR, -hi, -lo, conf, n5, n1)
    rev = [x for x in rev if x > t]
    if rev:
        ans, why = '×', '抜け返し'
        tr = rev[-1]
        again = [x for x in brk if x > tr]
        if again and stops(V, lo, hi, tr, again[0], n1) >= 2:
            a2 = support(V, lo, hi, again[0], p, n1)
            if a2 != '×':
                ans, why = a2, 'もう一度'
    stage = 4 if ans == 'まだ' else 3
    if ans != '×':
        h = V['H1']
        c = h['c'][max(n1 - 120, 0):n1]
        side = np.where(c > hi + atr1 + E, 1, np.where(c < lo - atr1 - E, -1, 0))
        side = side[side != 0]
        if int((np.diff(side) != 0).sum()) >= 4:
            ans, why = '×', 'もみ合い'
        elif hi - lo > atr4 + E:
            ans, why = '×', '広い'
        elif ans == '○' and max(lo - p, p - hi, 0) > atr1 + E:
            ans, why = '×', '遠い'
    return ans, stage, why


def one(B, V2, sid, side, T):
    sg = 1 if side == '買い' else -1
    V, VR = V2[sg], V2[-sg]
    n = {tf: int(np.searchsorted(B[tf]['t'], T, 'right')) for tf in ('M5', 'H1', 'H4')}
    p = float(B['M5']['c'][n['M5'] - 1])
    atr1, atr4 = B['H1']['atr'][n['H1'] - 1], B['H4']['atr'][n['H4'] - 1]
    res = []
    for tf, look in (('H4', 600), ('H1', 240)):
        for lo, hi, conf, first in bands(B, tf, look, n[tf]):
            if max(lo - p, p - hi, 0) > atr4 + E or (p < lo - E if sg > 0 else p > hi + E):
                continue
            blo, bhi = (lo, hi) if sg > 0 else (-hi, -lo)
            a, st, why = judge(V, VR, (blo, bhi, conf, first), sg * p, n['M5'], n['H1'], atr1, atr4)
            res.append((a, st, why, max(lo - p, p - hi, 0), hi - lo, tf, lo, hi))
    ok = [r for r in res if r[0] == '○'] or [r for r in res if r[0] == 'まだ']
    if ok:
        rep = min(ok, key=lambda r: (r[3], r[4]))
    else:
        rep = min(res, key=lambda r: (-r[1], r[3], r[4])) if res else None
    d = dict(id=sid, 向き=side, K36=rep[0] if rep else '×', 帯の数=len(res))
    if rep:
        d.update(理由=rep[2], 帯の足=rep[5], 下=round(rep[6], 3), 上=round(rep[7], 3), 全部='|'.join(f'{r[5]}:{r[6]:.3f}-{r[7]:.3f}:{r[0]}:{r[2]}' for r in res))
    return d


def main():
    a, z = int(sys.argv[1]), int(sys.argv[2])
    sc = pd.read_csv(ROOT + '/research_pdca/v7_scenes/tables/step_dw7_main.csv.gz', comment='#', dtype=str, usecols=['id', '向き', '入る時刻_utc'])
    m = load_m1()
    cut = '--cut' in sys.argv
    rows = sc.iloc[np.linspace(0, len(sc) - 1, 20).astype(int)] if cut else sc.iloc[a:z]
    out, B = [], None
    for r in rows.itertuples(index=False):
        T = pd.Timestamp(r.入る時刻_utc).tz_localize(None)
        if cut or B is None:
            B = build(m, T if cut else None)
            B['piv'] = {tf: pivots(B[tf]) for tf in ('H1', 'H4')}
            V2 = {1: view(B, 1), -1: view(B, -1)}
        out.append(one(B, V2, r.id, r.向き, np.datetime64(T)))
    pd.DataFrame(out).to_csv(OUT + (('ny_' if '--ny' in sys.argv else '') + ('g2_' if '--gap2' in sys.argv else '') + ('ans_cut.csv' if cut else f'ans_{a:05d}.csv')), index=False)
    print(len(out), pd.Series([o['K36'] for o in out]).value_counts().to_dict())


main()
