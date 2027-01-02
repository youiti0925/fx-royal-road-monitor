"""実験。観測専用 / READY通知不可 / 売買未使用。
入った後をたどる計算(設計者が SPEC_BJ_D65.md の 3・4 の文から書いた。係の step_bj_out.py とは別)。
ここには合計・勝率は無い。単体で動かすと、確かめ用に取ってある 12 行だけを係の答えと突き合わせる。
数えるスクリプトは conditions_gate / looked_gate / study_gate を通してから、この sim を呼ぶ。"""
import glob
import numpy as np, pandas as pd
PIP, EPS = .01, 1e-6


def load():
    L = []
    for x in sorted(glob.glob('data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz')):
        m = pd.read_csv(x); m['t'] = pd.to_datetime(m.DateTime, format='%m/%d/%Y %H:%M:%S.%f'); L.append(m[m.t < '2024-02-01'])
    m = pd.concat(L).drop_duplicates('t').sort_values('t').reset_index(drop=True)
    g = m.set_index('t').resample('5min', label='right', closed='left').agg({'BidOpen': 'first', 'BidHigh': 'max', 'BidLow': 'min', 'BidClose': 'last'}).dropna()
    return m, g


class Engine:
    def __init__(self):
        m, g = load(); self.t = m.t.values.astype('datetime64[ns]')
        self.p = {k: m[k].values for k in ('BidOpen', 'BidHigh', 'BidLow', 'AskOpen', 'AskHigh', 'AskLow')}
        self.e = g.index.values.astype('datetime64[ns]'); h, l, c = (g[k].values for k in ('BidHigh', 'BidLow', 'BidClose')); self.c = c
        self.ma = pd.Series(c).rolling(20).mean().values
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); self.atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
        self.sw = {1: self._swing(l, 1), -1: self._swing(-h, -1)}

    @staticmethod
    def _swing(x, s):
        """j 本目が終わった時に確かめ終わっている(右の 2 本が j より前)一番新しい押し安値。売りは戻り高値。"""
        n = len(x); ok = np.zeros(n, bool); i = np.arange(2, n - 2)
        ok[i] = (x[i] < x[i - 1]) & (x[i] < x[i - 2]) & (x[i] <= x[i + 1]) & (x[i] <= x[i + 2])
        last = np.maximum.accumulate(np.where(ok, np.arange(n), -1)); j = np.r_[[-1] * 3, last[:-3]]
        return np.where(j >= 0, s * x[np.maximum(j, 0)], np.nan)

    def side(self, s):
        P = self.p
        return (P['BidOpen'], P['BidLow'], P['BidHigh'], P['AskOpen']) if s > 0 else (P['AskOpen'], P['AskHigh'], P['AskLow'], P['BidOpen'])

    def exit_bar(self, style, s, k0, line, upto):
        """形で降りる 5 分足(k0 の時刻より後に終わる物のうち最初)。無ければ None"""
        a = int(np.searchsorted(self.e, self.t[k0], 'right')); b = int(np.searchsorted(self.e, upto, 'right')); j = np.arange(a, b); c = self.c[j]
        if style == 'xB': hit = s * (c - self.sw[s][j]) < -EPS
        elif style == 'xC':
            d = s * (c - self.ma[j]); arm = s * (self.c[a - 1] - self.ma[a - 1]) >= 0
            hit = (d < -EPS) & (arm | (np.cumsum(d >= 0) > 0))
        elif style == 'xD': hit = s * (c - line(j, self.e[j])) < -.25 * self.atr[j] - EPS
        else: return None
        w = np.flatnonzero(hit); return int(j[w[0]]) if len(w) else None

    def sim(self, s, k0, stop, tp, style='xA', line=None, chunk=4000):  # K58
        """-> (理由, 出た 1 分足, 値段, 5 分足)。同じ 1 分足で両方に届いたら損切り。窓が開いて越えたら始値。"""
        o, bad, good, _ = self.side(s); n = len(self.t); a = k0
        while a < n:
            z = min(a + chunk, n); w = np.flatnonzero((s * (bad[a:z] - stop) <= EPS) | (s * (good[a:z] - tp) >= -EPS))
            if len(w): break
            a = z
        k = a + int(w[0]) if a < n else None
        if style != 'xA':
            j = self.exit_bar(style, s, k0, line, self.t[k] if k is not None else self.t[-1])
            if j is not None:
                q = int(np.searchsorted(self.t, self.e[j], 'left'))
                if q < n and (k is None or q <= k): return '形', q, float(min(o[q], tp) if s > 0 else max(o[q], tp)), j   # 始値がもう利確を越えていても利確の値段(追記 7)
        if k is None: return 'まだ', n - 1, None, None
        if s * (bad[k] - stop) <= EPS: return '損切り', k, float(min(stop, o[k]) if s > 0 else max(stop, o[k])), None
        return '利確', k, float(tp), None

    def reenter(self, s, k0, x, stop, tp):
        """形で降りた後、入ってから降りるまでの一番良い終値を 5 分足の終値が越えたら 1 回だけ。-> None か (足, 値段, 損切り)"""
        a = int(np.searchsorted(self.e, self.t[k0], 'right')); best = (s * self.c[a:x[3] + 1]).max(); inn = self.side(s)[3]
        end = self.sim(s, x[1], stop, tp); j = np.arange(x[3] + 1, int(np.searchsorted(self.e, self.t[end[1]], 'right'))); w = np.flatnonzero(s * self.c[j] > best + EPS)
        if not len(w): return None
        q = int(np.searchsorted(self.t, self.e[j[w[0]]], 'left'))
        if q >= len(self.t) or q > end[1]: return None
        E = float(inn[q]); v = self.sw[s][j[w[0]]] - s * PIP
        if not s * (E - v) > EPS or not s * (tp - E) > EPS or s * (tp - E) < 2 * s * (E - v) - EPS: return None
        return q, E, round(v, 3)


if __name__ == '__main__':
    T = 'research_pdca/v7_scenes/tables/'; G = Engine(); ix = pd.Index(G.t)
    X = pd.read_csv(T + 'step_bj_check12.csv', comment='#', dtype=str, keep_default_na=False); n = 0; bad = []
    P = pd.read_csv(T + 'step_bj_pre.csv.gz', comment='#', low_memory=False).set_index('id')
    rows = [dict({k[3:]: v for k, v in r.items() if k[:3] == e + '_'}, id=r['id'], side=r['side'], e=e, flat='水平' in r['line'] or '首' in r['line']) for r in X.to_dict('records') for e in ('e0', 'e1', 'e2')]
    for r in rows:
        if r.get('status') != '確かめた': continue
        s = 1 if r['side'] == '買い' else -1; k0 = ix.get_loc(pd.Timestamp(r['entry_t'])); stop, tp = float(r['stop']), float(r['target'])
        px = P.loc[r['id'], 'e0_line_px']; line = (lambda j, t, px=px: px)
        for y in ('xA', 'xB', 'xC', 'xD')[:4 if r['flat'] else 3]:      # 斜めの線の xD は、線の値段を出す関数が要るのでここでは見ない
            a = G.sim(s, k0, stop, tp, y, line); n += 1
            if (a[0], str(G.t[a[1]])[:16]) != (r[y + '_reason'], r[y + '_t']) or (a[2] is not None and abs(a[2] - float(r[y + '_px'])) > .0011): bad.append((r['id'], r['e'], y, a[:3], r[y + '_reason'], r[y + '_t'], r[y + '_px']))
            if a[0] == '形':
                q = G.reenter(s, k0, a, stop, tp); n += 1; want = r[y + '_re'] == '入り直す'
                if (q is not None) != want or (want and (str(G.t[q[0]])[:16] != r[y + '_re_t'] or abs(q[2] - float(r[y + '_re_stop'])) > .0011)): bad.append((r['id'], y, '入り直し', q, r[y + '_re'], r.get(y + '_re_t')))
    print('突き合わせた所', n, '違い', len(bad)); [print(b) for b in bad[:12]]
    # 作り物の値動き(でたらめの 400 個)で、速い計算と 1 本ずつの計算を比べる。本当の場面の結果は読まない
    R = np.random.RandomState(1); d = 0
    for _ in range(400):
        k0 = R.randint(20000, 400000); s = R.choice([1, -1]); o, lo, hi, inn = G.side(s); E = inn[k0]; st, tp = E - s * R.uniform(.05, .3), E + s * R.uniform(.05, .6); k = k0
        while not (s * (lo[k] - st) <= EPS or s * (hi[k] - tp) >= -EPS): k += 1
        d += G.sim(s, k0, st, tp)[1] != k
    print('1 本ずつの計算との違い', d, '/ 400')
