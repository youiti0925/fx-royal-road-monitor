"""Features (DESIGN section 3). Everything at information time `a` uses M1 bars opened <= a-1
and bars whose scheduled close <= a.

Column kinds: d = long value, short is negated; n = same for both sides;
m = mirrored pair (long: (ahead,behind)=(A,B); short: (B,A)); p = pick (long A, short B)."""
import numpy as np
import pandas as pd
from numba import njit
import cload as C


def wilder(x, n=14):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().to_numpy()


def atr(b):
    pc = np.r_[b['c'][0], b['c'][:-1]]
    tr = np.maximum(b['h'] - b['l'], np.maximum(abs(b['h'] - pc), abs(b['l'] - pc)))
    return wilder(tr)


def rsi(c):
    d = np.diff(c, prepend=c[0])
    up, dn = wilder(np.maximum(d, 0)), wilder(np.maximum(-d, 0))
    with np.errstate(invalid='ignore', divide='ignore'):
        return 100 * up / (up + dn)


def last_bar(b, a):
    return np.searchsorted(b['close_t'], a, 'right') - 1


def take(x, i):
    x = np.asarray(x, float)
    out = x[np.maximum(i, 0)]
    out[i < 0] = np.nan
    return out


def atr_d1_at(m1, a):
    b = C.make_bars(m1, 'D1')
    return take(atr(b), last_bar(b, a))


@njit(cache=False)
def zigzag(h, l, c, a, k):
    """State as of the close of each bar. A pivot is confirmed at the close of the bar that has
    reversed k*ATR from the running extreme."""
    n = len(c)
    state = np.zeros(n)
    leg = np.zeros(n)
    llen = np.full(n, np.nan)
    since = np.full(n, np.nan)
    H6 = np.full((n, 6), np.nan)
    L6 = np.full((n, 6), np.nan)
    hs = np.full(6, np.nan)
    ls = np.full(6, np.nan)
    d = 0
    hi = h[0]
    lo = l[0]
    ihi = 0
    ilo = 0
    piv = np.nan
    ipiv = -1
    st = 0.0
    for i in range(n):
        new = False
        if a[i] > 0:
            th = k * a[i]
            if d >= 0 and h[i] > hi:
                hi = h[i]
                ihi = i
            if d <= 0 and l[i] < lo:
                lo = l[i]
                ilo = i
            if d >= 0 and hi - c[i] >= th:
                hs[1:] = hs[:5].copy()
                hs[0] = hi
                piv = hi
                ipiv = ihi
                d = -1
                # extreme of the new leg: lowest low since the pivot bar
                ilo = i
                lo = l[i]
                for m in range(ihi + 1, i + 1):
                    if l[m] < lo:
                        lo = l[m]
                        ilo = m
                new = True
            elif d <= 0 and c[i] - lo >= th:
                ls[1:] = ls[:5].copy()
                ls[0] = lo
                piv = lo
                ipiv = ilo
                d = 1
                ihi = i
                hi = h[i]
                for m in range(ilo + 1, i + 1):
                    if h[m] > hi:
                        hi = h[m]
                        ihi = m
                new = True
        if new and not np.isnan(hs[1]) and not np.isnan(ls[1]):
            if hs[0] > hs[1] and ls[0] > ls[1]:
                st = 1.0
            elif hs[0] < hs[1] and ls[0] < ls[1]:
                st = -1.0
            else:
                st = 0.0
        if st > 0 and c[i] < ls[0]:
            st = 0.0
        if st < 0 and c[i] > hs[0]:
            st = 0.0
        state[i] = st
        leg[i] = d
        if ipiv >= 0:
            ext = hi if d > 0 else lo
            llen[i] = d * abs(ext - piv)
            since[i] = i - ipiv
        H6[i] = hs
        L6[i] = ls
    return state, leg, llen, since, H6, L6


def nanmin_where(x, mask):
    y = np.where(mask, x, np.inf).min(1)
    return np.where(np.isfinite(y), y, np.nan)


def sameslot(v, slot, fn):
    """Statistic of the same slot over the previous 20 grid days (today excluded)."""
    m = pd.DataFrame(v.reshape(-1, 33))
    r = m.rolling(20, min_periods=10)
    r = r.mean() if fn == 'mean' else r.median()
    return r.shift(1).to_numpy().ravel()


class Cols(dict):
    """name -> (kind, block, A, B)"""
    def add(self, block, name, kind, A, B=None):
        self[name] = (kind, block, A, B)


def pair_features(m1, pair, slot, shift):
    """slot = decision times (the grid), information time a = slot - shift."""
    pip = C.pip(pair)
    a = slot - shift
    t = m1['t']
    N = len(a)
    F = Cols()
    bars = {k: C.make_bars(m1, k) for k in ('M15', 'H1', 'H4', 'D1')}
    idx = {k: last_bar(bars[k], a) for k in bars}
    ATR = {k: atr(bars[k]) for k in bars}
    atr_at = {k: take(ATR[k], idx[k]) for k in bars}
    U = 0.25 * atr_at['D1']
    j = np.searchsorted(t, a - 1, 'right') - 1
    jj = np.maximum(j, 0)
    p = np.where(j >= 0, m1['bc'][jj], np.nan)
    mc = (m1['bc'] + m1['ac']) / 2
    pm = np.where(j >= 0, mc[jj], np.nan)
    age = np.where(j >= 0, a - (t[jj] + 1), 10 ** 9)

    # swing trend and swing levels
    sumstate = np.zeros(N)
    h4state = None
    for tf, k in (('H1', 2.0), ('H4', 2.0), ('D1', 1.5)):
        b = bars[tf]
        st, leg, llen, since, H6, L6 = zigzag(b['h'], b['l'], b['c'], np.nan_to_num(ATR[tf]), k)
        i = idx[tf]
        A = atr_at[tf]
        s = take(st, i)
        sumstate += s
        if tf == 'H4':
            h4state = s
        F.add('trend', f'{tf}_state', 'd', s)
        F.add('trend', f'{tf}_leg', 'd', take(leg, i))
        F.add('trend', f'{tf}_leglen', 'd', take(llen / np.where(ATR[tf] > 0, ATR[tf], np.nan), i))
        F.add('trend', f'{tf}_since', 'n', take(since, i))
        H = H6[np.maximum(i, 0)]
        L = L6[np.maximum(i, 0)]
        H[i < 0] = np.nan
        L[i < 0] = np.nan
        F.add('swing', f'{tf}_last', 'm', (H[:, 0] - p) / A, (p - L[:, 0]) / A)
        with np.errstate(invalid='ignore'):
            up = nanmin_where(H - p[:, None], H > p[:, None]) / A
            dn = nanmin_where(p[:, None] - L, L < p[:, None]) / A
        F.add('swing', f'{tf}_near', 'm', up, dn)
    F.add('trend', 'sum_state', 'd', sumstate)

    # known levels
    D = bars['D1']
    i = idx['D1']
    pdh, pdl, pdc = take(D['h'], i), take(D['l'], i), take(D['c'], i)
    F.add('levels', 'pd_ext', 'm', (pdh - p) / U, (p - pdl) / U)
    F.add('levels', 'pd_close', 'd', (p - pdc) / U)
    off = C.offset_min(t, 'America/New_York')
    gid = (t + off - 1020) // 1440
    wk = C.week_of_day(gid + 1)
    ws = np.flatnonzero(np.r_[True, wk[1:] != wk[:-1]])
    wclose = (wk[ws] * 7 - 3 + 4) * 1440 + 1020  # Friday 17:00 NY, in local minutes
    wclose = wclose - C.offset_min(wclose + 300, 'America/New_York')
    wh = np.maximum.reduceat(m1['bh'], ws)
    wl = np.minimum.reduceat(m1['bl'], ws)
    wi = np.searchsorted(wclose, a, 'right') - 1
    F.add('levels', 'pw_ext', 'm', (take(wh, wi) - p) / U, (p - take(wl, wi)) / U)
    # current NY session and week
    aloc = a + C.offset_min(a, 'America/New_York')
    sess = (aloc - 1 - 1020) // 1440
    have = (j >= 0) & (gid[jj] == sess)
    ds = np.flatnonzero(np.r_[True, gid[1:] != gid[:-1]])
    grp = np.cumsum(np.r_[True, gid[1:] != gid[:-1]]) - 1
    cumh = pd.Series(m1['bh']).groupby(grp).cummax().to_numpy()
    cuml = pd.Series(m1['bl']).groupby(grp).cummin().to_numpy()
    dopen = np.where(have, m1['bo'][ds][grp[jj]], np.nan)
    F.add('levels', 'today_open', 'd', (p - dopen) / U)
    wgrp = np.cumsum(np.r_[True, wk[1:] != wk[:-1]]) - 1
    wopen = np.where((j >= 0) & (wk[jj] == C.week_of_day(sess + 1)), m1['bo'][ws][wgrp[jj]], np.nan)
    F.add('levels', 'week_open', 'd', (p - wopen) / U)
    dh = np.where(have, cumh[jj], np.nan)
    dl = np.where(have, cuml[jj], np.nan)
    with np.errstate(invalid='ignore'):
        F.add('levels', 'pd_broken', 'm', np.where(have, (dh > pdh) * 1.0, np.nan),
              np.where(have, (dl < pdl) * 1.0, np.nan))

    # round numbers
    for fig in (50, 100):
        x = p / (fig * pip)
        up = (np.ceil(x) - x) * fig * pip
        dn = (x - np.floor(x)) * fig * pip
        F.add('round', f'r{fig}', 'm', up / U, dn / U)
        F.add('round', f'r{fig}_near', 'n', np.where(np.isfinite(x), (np.minimum(up, dn) <= 5 * pip) * 1.0, np.nan))

    # session ranges
    utcday = t // 1440
    mod = t % 1440
    aday = slot // 1440
    lon_off = C.offset_min(t, 'Europe/London')
    ranges = {'asia': (mod < 420, aday * 1440 + 420, aday * 1440),
              'lon': (((mod + lon_off) >= 480) & ((mod + lon_off) < 540), None, None)}
    s_lon = aday * 1440 + 480 - C.offset_min(aday * 1440 + 720, 'Europe/London')
    ranges['lon'] = (ranges['lon'][0], s_lon + 60, s_lon)
    for nm, (inr, end, beg) in ranges.items():
        ri = np.flatnonzero(inr)
        g = utcday[ri]
        rh = pd.Series(m1['bh'][ri]).groupby(g).cummax().to_numpy()
        rl = pd.Series(m1['bl'][ri]).groupby(g).cummin().to_numpy()
        k = np.searchsorted(t[ri], np.minimum(a, end) - 1, 'right') - 1
        ok = (k >= 0) & (g[np.maximum(k, 0)] == aday)
        hi = np.where(ok, rh[np.maximum(k, 0)], np.nan)
        lo = np.where(ok, rl[np.maximum(k, 0)], np.nan)
        F.add(nm, f'{nm}_ext', 'm', (hi - p) / U, (p - lo) / U)
        F.add(nm, f'{nm}_width', 'n', (hi - lo) / atr_at['D1'])
        with np.errstate(invalid='ignore', divide='ignore'):
            pos = (p - lo) / (hi - lo)
            F.add(nm, f'{nm}_pos', 'd', pos - 0.5)
            F.add(nm, f'{nm}_state', 'd', np.where(ok, (p > hi) * 1.0 - (p < lo) * 1.0, np.nan))
        F.add(nm, f'{nm}_open', 'n', np.where(ok, (a < end) * 1.0, np.nan))
        # first break after the range is complete
        full = pd.DataFrame({'d': g, 'h': rh, 'l': rl}).groupby('d').last()
        dmin, dmax = utcday.min(), utcday.max()
        FH = np.full(dmax - dmin + 1, np.inf)
        FL = np.full(dmax - dmin + 1, -np.inf)
        FH[full.index.values - dmin] = full['h'].values
        FL[full.index.values - dmin] = full['l'].values
        endm = 420 if nm == 'asia' else None
        if endm is None:
            after = (mod + lon_off) >= 540
        else:
            after = mod >= 420
        br = after & ((m1['bh'] > FH[utcday - dmin]) | (m1['bl'] < FL[utcday - dmin]))
        bt = pd.Series(t[br]).groupby(utcday[br]).first()
        B = np.full(N, np.nan)
        first = bt.reindex(aday).to_numpy(float)
        with np.errstate(invalid='ignore'):
            B = np.where(first <= a - 1, a - first - 1, np.nan)
        F.add(nm, f'{nm}_sincebreak', 'n', B)
    F.add('session', 'day_range', 'n', (dh - dl) / atr_at['D1'])

    # moving averages
    above = np.zeros(N)
    below = np.zeros(N)
    for tf, lens in (('M15', (20, 75)), ('H1', (20, 75)), ('H4', (20, 75)), ('D1', (20, 100))):
        c = pd.Series(bars[tf]['c'])
        for n in lens:
            sma = c.rolling(n).mean()
            v = take(sma.to_numpy(), idx[tf])
            F.add('ma', f'{tf}_sma{n}', 'd', (p - v) / atr_at[tf])
            F.add('ma', f'{tf}_sma{n}_slope', 'd', take((sma - sma.shift(5)).to_numpy(), idx[tf]) / atr_at[tf])
            with np.errstate(invalid='ignore'):
                above += p > v
                below += p < v
    F.add('ma', 'ma_count', 'p', above, below)

    # oscillators
    for tf in ('M15', 'H1', 'H4', 'D1'):
        F.add('osc', f'{tf}_rsi', 'd', take(rsi(bars[tf]['c']), idx[tf]) - 50)
    for tf in ('M15', 'H1', 'H4'):
        c = pd.Series(bars[tf]['c'])
        m = c.rolling(20).mean()
        s = c.rolling(20).std(ddof=0)
        z = ((c - m) / s.where(s > 0)).to_numpy()
        F.add('osc', f'{tf}_bbz', 'd', take(z, idx[tf]))
        if tf == 'H1':
            bbw = (s / m).rolling(500, min_periods=100).rank(pct=True).to_numpy()
            bbw_at = take(bbw, idx[tf])

    # candles
    for tf in ('M15', 'H1', 'H4'):
        b = bars[tf]
        i = idx[tf]
        o, h, l, c = (take(b[x], i) for x in 'ohlc')
        rng = np.where(h - l > 0, h - l, np.nan)
        F.add('candle', f'{tf}_body', 'd', (c - o) / rng)
        F.add('candle', f'{tf}_cloc', 'd', (c - l) / rng - 0.5)
        F.add('candle', f'{tf}_wick', 'd', ((h - np.maximum(o, c)) - (np.minimum(o, c) - l)) / rng)
        F.add('candle', f'{tf}_rng', 'n', (h - l) / atr_at[tf])
        if tf == 'H1':
            po, pc = take(b['o'], i - 1), take(b['c'], i - 1)
            with np.errstate(invalid='ignore'):
                bull = (c > o) & (pc < po) & (c >= po) & (o <= pc)
                bear = (c < o) & (pc > po) & (c <= po) & (o >= pc)
            F.add('candle', 'H1_engulf', 'd', np.where(np.isfinite(po), bull * 1.0 - bear * 1.0, np.nan))

    # returns on mid, U scaled
    R = {}
    for name, mins in (('5m', 5), ('15m', 15), ('30m', 30), ('1h', 60), ('2h', 120), ('4h', 240), ('8h', 480)):
        k = np.searchsorted(t, a - mins - 1, 'right') - 1
        prev = np.where(k >= 0, mc[np.maximum(k, 0)], np.nan)
        R[name] = (pm - prev) / (U * np.sqrt(mins / 1440))
    for n in (1, 3, 5, 10, 20, 60):
        R[f'{n}d'] = (pm - take(D['mc'], idx['D1'] - (n - 1))) / (U * np.sqrt(n))
    for name, v in R.items():
        F.add('ret', f'ret_{name}', 'd', v)

    # volatility
    atrpct = pd.Series(ATR['D1']).rolling(250, min_periods=60).rank(pct=True).to_numpy()
    F.add('vol', 'atr_pct', 'n', take(atrpct, idx['D1']))
    r = np.diff(mc, prepend=mc[0])
    cs = np.r_[0.0, np.cumsum((r / pip) ** 2)]
    lo_ = np.searchsorted(t, a - 60, 'left')
    hi_ = np.searchsorted(t, a - 1, 'right')
    cnt = hi_ - lo_
    rv = np.where(cnt >= 20, np.sqrt(np.maximum(cs[hi_] - cs[lo_], 0) / np.maximum(cnt, 1)), np.nan)
    F.add('vol', 'rv_rel', 'n', rv / sameslot(rv, slot, 'mean'))
    F.add('vol', 'atr_h1_d1', 'n', atr_at['H1'] / atr_at['D1'])
    F.add('vol', 'bbw_pct', 'n', bbw_at)
    # cost
    sp = (m1['ac'] - m1['bc']) / pip
    lo_ = np.searchsorted(t, a - 15, 'left')
    med = medians(sp, lo_, hi_)
    F.add('cost', 'spread_u', 'n', med * pip / U)
    base = sameslot(med, slot, 'median')
    F.add('cost', 'spread_rel', 'n', med / np.where(base > 0, base, np.nan))

    stale = age > 5
    raw = dict(R={k: np.where(stale, np.nan, v) for k, v in R.items()}, h4=np.where(stale, np.nan, h4state))
    return F, raw


@njit(cache=False)
def medians(x, lo, hi):
    out = np.full(len(lo), np.nan)
    for i in range(len(lo)):
        if hi[i] > lo[i]:
            out[i] = np.median(x[lo[i]:hi[i]])
    return out


def clock_features(pair, slot, F):
    N = len(slot)
    day = slot // 1440
    mod = slot % 1440
    F.add('clock', 'slot', 'n', mod / 30)
    F.add('clock', 'weekday', 'n', (day + 3) % 7 * 1.0)
    F.add('clock', 'min_tokyo', 'n', mod - 55.0)
    fr = C.offset_min(slot, 'Europe/Berlin')
    lon = C.offset_min(slot, 'Europe/London')
    ny = C.offset_min(slot, 'America/New_York')
    F.add('clock', 'min_ecb', 'n', mod - (14 * 60 + 15 - fr) * 1.0)
    F.add('clock', 'min_ldnfix', 'n', mod - (16 * 60 - lon) * 1.0)
    F.add('clock', 'ldn_hour', 'n', ((slot + lon) % 1440) // 60 * 1.0)
    F.add('clock', 'ny_hour', 'n', ((slot + ny) % 1440) // 60 * 1.0)
    got = np.isin(day, C.gotobi_days()) * 1.0
    F.add('clock', 'gotobi', 'n', got)
    d = day.astype('datetime64[D]')
    nxt = np.busday_offset(d, 1, roll='forward')
    F.add('clock', 'last_bd', 'n', (nxt.astype('datetime64[M]') != d.astype('datetime64[M]')) * 1.0)
    base, quote = pair[:3], pair[3:]
    yen = -1.0 if quote == 'JPY' else 0.0
    usd = 1.0 if base == 'USD' else (-1.0 if quote == 'USD' else 0.0)
    F.add('clock', 'yen_exp', 'd', np.full(N, yen))
    F.add('clock', 'usd_exp', 'd', np.full(N, usd))
    F.add('clock', 'pair', 'n', np.full(N, C.PAIRS.index(pair) * 1.0))
    F.add('clock', 'gotobi_x_yen', 'd', got * yen)
    blk = np.minimum(mod // 240, 3)
    for b in range(4):
        F.add('clock', f'blk{b}_x_yen', 'd', (blk == b) * yen)
        F.add('clock', f'blk{b}_x_usd', 'd', (blk == b) * usd)


CUR = ['USD', 'EUR', 'GBP', 'AUD', 'JPY']


def vec(pair):
    v = np.zeros(5)
    v[CUR.index(pair[:3])] += 1
    v[CUR.index(pair[3:])] -= 1
    return v


def nanmean_list(xs, n):
    if not xs:
        return np.full(n, np.nan)
    m = np.vstack(xs)
    ok = np.isfinite(m)
    c = ok.sum(0)
    return np.where(c > 0, np.where(ok, m, 0).sum(0) / np.maximum(c, 1), np.nan)


def cross_features(pair, raws, F, N):
    base, quote = pair[:3], pair[3:]

    def strength(cur, key, exclude):
        xs = []
        for q in C.PAIRS:
            if q == exclude:
                continue
            if q[:3] == cur:
                xs.append(raws[q]['R'][key])
            elif q[3:] == cur:
                xs.append(-raws[q]['R'][key])
        return nanmean_list(xs, N)

    for key in ('30m', '2h', '1d', '5d'):
        F.add('cross', f'bq_{key}', 'd', strength(base, key, pair) - strength(quote, key, pair))
        usd = 1.0 if base == 'USD' else (-1.0 if quote == 'USD' else 0.0)
        yen = -1.0 if quote == 'JPY' else 0.0
        F.add('cross', f'usd_{key}', 'd', usd * strength('USD', key, None) if usd else np.zeros(N))
        F.add('cross', f'yen_{key}', 'd', yen * strength('JPY', key, None) if yen else np.zeros(N))
    for key in ('15m', '1h'):
        imp = strength(base, key, pair) - strength(quote, key, pair)
        F.add('cross', f'lead_{key}', 'd', raws[pair]['R'][key] - imp)
    up = np.zeros(N)
    dn = np.zeros(N)
    vp = vec(pair)
    for q in C.PAIRS:
        if q == pair:
            continue
        s = np.sign(vp @ vec(q))
        x = np.nan_to_num(raws[q]['h4']) * s
        up += x > 0
        dn += x < 0
    F.add('cross', 'h4_agree', 'p', up / 6, dn / 6)


def build_all(m1s, slot, shift=0):
    """{pair: M1 dict} -> {pair: Cols}; `slot` is the common weekday grid."""
    out, raws = {}, {}
    for p in C.PAIRS:
        out[p], raws[p] = pair_features(m1s[p], p, slot, shift)
    for p in C.PAIRS:
        cross_features(p, raws, out[p], len(slot))
        clock_features(p, slot, out[p])
    return out


def names(F):
    """Model column names, blocks, in fixed order."""
    nm, bl = [], []
    for k, (kind, block, A, B) in F.items():
        if kind == 'm':
            nm += [k + '_ahead', k + '_behind']
            bl += [block, block]
        else:
            nm.append(k)
            bl.append(block)
    return nm, bl


def side_matrix(F, side, rows):
    cols = []
    for k, (kind, block, A, B) in F.items():
        if kind == 'd':
            cols.append(side * A[rows])
        elif kind == 'n':
            cols.append(A[rows])
        elif kind == 'p':
            cols.append(A[rows] if side > 0 else B[rows])
        else:
            cols += [A[rows], B[rows]] if side > 0 else [B[rows], A[rows]]
    X = np.empty((len(rows), len(cols)), np.float32)
    nm, _ = names(F)
    for i, c in enumerate(cols):
        c = c.astype(np.float32)
        c[~np.isfinite(c)] = np.nan
        # prices/ratios are clipped to +-10; clock, counters and ages are not prices
        if not (nm[i].startswith(('slot', 'weekday', 'min_', 'ldn_hour', 'ny_hour', 'pair')) or
                nm[i].endswith(('_since', '_sincebreak', '_rsi', 'ma_count'))):
            c = np.clip(c, -10, 10)
        X[:, i] = c
    return X
