"""実験・観測専用 / READY通知不可 / 売買未使用。
tables/step_ej_j5.csv.gz を、作った係のプログラムを開かずに 1 分足から計算し直して照らす。勝ち負けは読まない・計算しない。
読み方(文に無い所は自分で決めた。押し安値の決め方と高値の窓の終わりは、何通りか試して表の数に合う物を選んだので、
上げが合うことは独立の確認ではない):
  足は Bid(売りは上下を返す)。押し安値 = 5 分足で左 2 本より低く(同じは不可)、右 2 本以下(同じは可)の足のうち、
  抜けた足(終わり = break_t)より前の足で一番新しい物。
  高値 = 押し安値の 5 分足の頭から、窓の終わりまでの 1 分足の一番高い値段(同じなら先)。
    窓: touch = 戻る足の終わり(touch_t) / bot = e2 の底の分まで / min・max = その早い方・遅い方 / brk = 抜けた足の終わり(j5b)
  戻し = 高値 - その後の一番安い値段(e2 の底の分まで)。
    close = 高値の分は終値だけ使う / incl = 高値の分の安値も使う / strict = 次の分から
    all5 = 高値の 5 分足の頭から(高値より前も入る。表を再現する読み。文には合わない)
  ○ = 戻し×2 < 上げ。0.001 円の整数。
使い方: nice python3 -B step_ej_j5_blind.py [--out 新しいフォルダ]
"""
import argparse, glob, gzip, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
TAB = os.path.join(ROOT, 'research_pdca', 'v7_scenes', 'tables')
SKIP = ('X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 '
        'X2132 X5674 BL0137 BL0125 BL0184 BL0256').split()
CHANGED_COLS = ['前の答え', '新しい答え']


def read(name, cols=None):
    p = os.path.join(TAB, name)
    with (gzip.open if p.endswith('gz') else open)(p, 'rt') as h:
        skip = 1 if h.readline().startswith('#') else 0
    return pd.read_csv(p, skiprows=skip, usecols=cols)


def load_m1():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz'))):
        d = pd.read_csv(f)
        d['t'] = pd.to_datetime(d.DateTime, format='%m/%d/%Y %H:%M:%S.%f')
        out.append(d.loc[d.t < '2024-02-01', ['t', 'BidHigh', 'BidLow', 'BidClose']])
    return pd.concat(out).drop_duplicates('t').sort_values('t').reset_index(drop=True)


def load_rows():
    m = read('step_ej_j5.csv.gz')
    e = read('step_bj_e2.csv.gz', ['id', 'e2_bottom_t', 'e2_t'])
    p = read('step_bj_pre.csv.gz', ['id', 'side'])
    b = read('step_bs_line.csv.gz', ['id', 'break_t'])
    a = pd.concat([read(f, ['id', 'touch_t']) for f in ('step_ba_halfyear.csv.gz', 'step_ba_2y_extra.csv.gz')])
    for t in (e, p, b, a.drop_duplicates('id')):
        m = m.merge(t, on='id', how='left', validate='one_to_one')
    assert not m[['side', 'break_t', 'touch_t', 'e2_bottom_t', 'e2_t']].isna().any().any()
    return m


def minute(s):
    return np.datetime64(s, 'm').astype(np.int64)


class Bars:
    def __init__(self, d):
        k = lambda s: np.rint(s.values * 1000).astype(np.int64)
        self.T = d.t.values.astype('datetime64[m]').astype(np.int64)
        f = d.groupby(d.t.dt.floor('5min')).agg(h=('BidHigh', 'max'), l=('BidLow', 'min'))
        self.B = f.index.values.astype('datetime64[m]').astype(np.int64)
        self.m = {'買い': (k(d.BidHigh), k(d.BidLow), k(d.BidClose)),
                  '売り': (-k(d.BidLow), -k(d.BidHigh), -k(d.BidClose))}
        self.low5 = {'買い': k(f.l), '売り': -k(f.h)}
        self.piv = {}
        for s, l in self.low5.items():
            x = l[2:-2]
            ok = (l[1:-3] > x) & (l[:-4] > x) & (l[3:-1] >= x) & (l[4:] >= x)
            self.piv[s] = np.flatnonzero(ok) + 2

    def j5(self, r, window='touch', after='close'):
        h, l, c = self.m[r.side]
        T = self.T
        ib = np.searchsorted(self.B, minute(r.break_t) - 5)
        j = np.searchsorted(self.piv[r.side], ib - 1, 'right') - 1
        iL = self.piv[r.side][j]
        L0 = self.low5[r.side][iL]
        a = np.searchsorted(T, self.B[iL])
        tch = np.searchsorted(T, minute(r.touch_t))
        bot = np.searchsorted(T, minute(r.e2_bottom_t), 'right')
        end = {'touch': tch, 'bot': bot, 'min': min(tch, bot), 'max': max(tch, bot),
               'brk': np.searchsorted(T, minute(r.break_t))}[window]
        ih = a + int(np.argmax(h[a:end]))
        H = h[ih]
        if after == 'all5':
            s = np.searchsorted(T, T[ih] - T[ih] % 5)
            low = l[s:max(bot, ih + 1)].min()
        else:
            low = {'close': c[ih], 'incl': l[ih], 'strict': H}[after]
            if bot > ih + 1:
                low = min(low, l[ih + 1:bot].min())
        # 使った値段が入る時刻より前に全部そろうか
        ent = minute(r.e2_t)
        assert self.B[iL + 2] + 5 <= ent and T[max(end, bot, ih + 1) - 1] < ent
        return int(H - low), int(H - L0)


def run(bars, m, window, after):
    v = np.array([bars.j5(r, window, after) for r in m.itertuples()])
    return v[:, 0], v[:, 1], np.where(2 * v[:, 0] < v[:, 1], '○', '×')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    args = ap.parse_args()
    d = load_m1()
    bars = Bars(d)
    m = load_rows()
    n0 = len(m)
    m = m[~m.id.isin(SKIP)].reset_index(drop=True)
    new = m['新しい答え'].values
    tb, ta = m['戻し'].values, m['上げ'].values
    print(f'表 {n0} 行、見ない場面を除き {len(m)} 行')
    print('表の中: 答えと数の食い違い', int((np.where(2 * tb < ta, '○', '×') != new).sum()),
          '/ ちょうど半分', int((2 * tb == ta).sum()), '/ 前と替わった', int((m['前の答え'] != new).sum()))
    allv = np.ones(len(m), bool)
    allo = np.ones(len(m), bool)
    keep = {}
    reads = [('touch', 'all5')] + [(w, a) for w in ('touch', 'bot', 'min', 'max') for a in ('close', 'incl', 'strict')]
    reads += [('brk', 'close'), ('brk', 'incl')]
    for w, a in reads:
        b, up, mk = run(bars, m, w, a)
        keep[w, a] = (b, up, mk)
        dv = (b != tb) | (up != ta)
        do = mk != new
        if a != 'all5' and w != 'brk':
            allv &= dv
            allo &= do
        print(f'{w:5s} {a:6s} 値違い {dv.sum():5d} (戻し {(b != tb).sum():5d} 上げ {(up != ta).sum():5d}) '
              f'○×違い {do.sum():5d} (○→× {((new == "○") & (mk == "×")).sum():4d} ×→○ {((new == "×") & (mk == "○")).sum():4d}) '
              f'○ {(mk == "○").sum()}')
    print('j5 のどの読み(all5 と brk を除く)でも 値が違う', int(allv.sum()), '/ ○×が違う', int(allo.sum()))
    print('前と替わった行(表 戻し/上げ、自分 touch close)')
    b, up, mk = keep['touch', 'close']
    for i in np.flatnonzero(m['前の答え'].values != new):
        print(' ', m.id[i], m.side[i], f'表 {tb[i]}/{ta[i]} {m["前の答え"][i]}->{new[i]} 自分 {b[i]}/{up[i]} {mk[i]}')
    # 乱数 40 行: 入る時刻から後の足を消して作り直す
    pick = np.random.default_rng(12345).choice(len(m), 40, replace=False)
    diff = 0
    for i in pick:
        r = next(m.iloc[[i]].itertuples())
        cut = d[(d.t < pd.Timestamp(r.e2_t)) & (d.t >= pd.Timestamp(r.break_t) - pd.Timedelta(days=40))]
        bc = Bars(cut.reset_index(drop=True))
        for key in (('touch', 'all5'), ('touch', 'close'), ('bot', 'close')):
            if bc.j5(r, *key) != (keep[key][0][i], keep[key][1][i]):
                diff += 1
    print('後の足を消した 40 行(3 通り)の違い', diff)
    if args.out:
        os.makedirs(args.out, exist_ok=False)
        o = m[['id', 'side', '戻し', '上げ', '新しい答え']].copy()
        for key in (('touch', 'close'), ('bot', 'close'), ('brk', 'close')):
            tag = '_'.join(key)
            o[tag + '_戻し'], o[tag + '_上げ'], o[tag] = keep[key]
        o.to_csv(os.path.join(args.out, 'step_ej_j5_blind_rows.csv'), index=False)


if __name__ == '__main__':
    main()
