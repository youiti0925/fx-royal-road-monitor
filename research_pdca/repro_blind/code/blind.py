"""Blind rebuild of research_pdca/confirm_2024/PREREG.md, written from the text only.
Replication check, not a performance claim (study_gate not passed, same as the original).
Choices for points the text leaves open are options in OPT; defaults = README list."""
import gzip, sys, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
PIP = 0.01
LAST = pd.Timestamp('2025-07-01', tz='UTC')
OPT = dict(strict_pivot=True, dir_mode='literal', touch_can_signal=False,
           once_per_high=True, overlap='visit', k=5,
           # variants used only for the after-comparison diagnosis (compare step)
           dir_at_touch=True, update_lines=False, lookback=True, replace=False, tie='H4', min_spread=0.0, memory='all')

def load():
    rows = []
    for y in (2022, 2023, 2024, 2025):
        with gzip.open(f'{ROOT}/data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz', 'rt') as f:
            next(f)
            for line in f:
                if y == 2025 and line[:2] > '06':   # July or later: stop, do not use
                    break
                rows.append(line.rstrip().split(','))
                if y == 2025 and line.startswith('06/30/2025 23:59'):
                    break
    d = pd.DataFrame(rows, columns='t bo bh bl bc ao ah al ac'.split())
    d['t'] = pd.to_datetime(d.t, format='%m/%d/%Y %H:%M:%S.%f').dt.tz_localize('UTC')
    for c in d.columns[1:]:
        d[c] = d[c].astype(float)
    d = d.drop_duplicates('t').sort_values('t').reset_index(drop=True)
    assert d.t.max() < LAST
    return d

def m15_bars(d):
    g = d.groupby(d.t.dt.floor('15min'))
    b = pd.DataFrame(dict(o=g.bo.first(), h=g.bh.max(), l=g.bl.min(), c=g.bc.last()))
    b['end'] = b.index + pd.Timedelta('15min')
    return b.reset_index()

def higher(m, frame):
    """Returns higher-frame bars and, per M15 bar, the id of the bucket holding it."""
    if frame == 'H1':
        key = m.t.dt.floor('1h'); end = key + pd.Timedelta('1h')
    else:
        sh = m.t.dt.tz_convert('America/New_York').dt.tz_localize(None) + pd.Timedelta('7h')
        key = sh.dt.floor('4h' if frame == 'H4' else '1D')
        end = (key + pd.Timedelta('4h' if frame == 'H4' else '1D') - pd.Timedelta('7h')).dt.tz_localize(
            'America/New_York', ambiguous=True, nonexistent='shift_forward').dt.tz_convert('UTC')
    ids = pd.factorize(key)[0]
    x = m.assign(id=ids, hend=end)
    g = x.groupby('id')
    b = pd.DataFrame(dict(t=g.t.first(), o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last(),
                          end=g.hend.first(), ih=g.h.idxmax(), il=g.l.idxmin()))
    return b.reset_index(drop=True), ids

def pivots(b, k, strict):
    h, l = b.h.values, b.l.values
    ph, pl = np.zeros(len(b), bool), np.zeros(len(b), bool)
    for i in range(k, len(b) - k):
        nh = np.r_[h[i-k:i], h[i+1:i+k+1]]; nl = np.r_[l[i-k:i], l[i+1:i+k+1]]
        ph[i] = h[i] > nh.max() if strict else h[i] >= nh.max()
        pl[i] = l[i] < nl.min() if strict else l[i] <= nl.min()
    return ph, pl

def direction(b, opt):
    """+1/-1/0 after each closed bar, and the index of the bar where it last changed."""
    k = opt['k']; h, l, c = b.h.values, b.l.values, b.c.values
    ph, pl = pivots(b, k, opt['strict_pivot'])
    highs, lows = [], []
    s, since, ext = 0, 0, 0
    out, turned = np.zeros(len(b), int), np.zeros(len(b), int)
    for i in range(len(b)):
        j = i - k
        if j >= 0 and ph[j]: highs.append(j)
        if j >= 0 and pl[j]: lows.append(j)
        if s == 1 and h[i] > h[ext]: ext = i
        if s == -1 and l[i] < l[ext]: ext = i
        up = bool(highs) and c[i] > h[highs[-1]]
        dn = bool(lows) and c[i] < l[lows[-1]]
        if s == 1:
            prior = [p for p in lows if p < ext]
            if opt['dir_mode'] == 'latest': prior = lows
            if prior and c[i] < l[prior[-1]]:
                s, since, ext = -1, i, i
        elif s == -1:
            if opt['dir_mode'] in ('literal', 'latest'):
                flip = up
            else:                                  # mirrored version
                prior = [p for p in highs if p < ext]
                flip = bool(prior) and c[i] > h[prior[-1]]
            if flip:
                s, since, ext = 1, i, i
        else:
            if up: s, since, ext = 1, i, i
            elif dn: s, since, ext = -1, i, i
        out[i], turned[i] = s, since
    return out, turned, ph, pl

def atr(m, n=14):
    h, l, c = m.h.values, m.l.values, m.c.values
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    a = np.full(len(m), np.nan); a[n-1] = tr[:n].mean()
    for i in range(n, len(m)):
        a[i] = (a[i-1] * (n-1) + tr[i]) / n
    return a

def signals(m, opt):
    F = {}
    for fr in ('H1', 'H4', 'D'):
        b, ids = higher(m, fr)
        s, since, ph, pl = direction(b, opt)
        ncl = np.searchsorted(b.end.values, m.end.values, side='right')  # closed bars at each M15 close
        F[fr] = dict(b=b, ids=ids, s=s, since=since, ph=ph, pl=pl, ncl=ncl)
    A = atr(m)
    visits = []
    for side in (1, -1):
        # sells: mirror prices so that the buy code applies
        H = m.h.values if side == 1 else -m.l.values
        L_ = m.l.values if side == 1 else -m.h.values
        O, C = side * m.o.values, side * m.c.values
        for fr in ('H4', 'H1'):
            f = F[fr]; b = f['b']; k = opt['k']
            bh = b.h.values if side == 1 else -b.l.values
            bl = b.l.values if side == 1 else -b.h.values
            bc = side * b.c.values
            bih = (b.ih if side == 1 else b.il).values
            piv_lo = np.flatnonzero(f['pl'] if side == 1 else f['ph'])
            used, act = set(), None
            prev_wave = None
            first_of = np.r_[0, np.flatnonzero(np.diff(f['ids'])) + 1]
            prev_n = 0
            for i in range(len(m)):
                n = f['ncl'][i]
                newbar = n > prev_n
                prev_n = n
                if n == 0: continue
                dirs = [F['D'], F['H4']] + ([f] if fr == 'H1' else [])
                ok = all(x['ncl'][i] > 0 and x['s'][x['ncl'][i]-1] == side for x in dirs)
                wave = None
                if f['s'][n-1] == side:
                    since = f['since'][n-1]
                    iT = since + int(np.argmax(bh[since:n])); T = bh[iT]
                    conf = piv_lo[:np.searchsorted(piv_lo, n - k)]   # pivot j known when j+k <= n-1
                    cur = f['ids'][i]
                    fh, fi = -np.inf, None
                    if cur >= n:                                       # a forming wave bar exists
                        a = first_of[cur]
                        fi = a + int(np.argmax(H[a:i+1])); fh = H[fi]
                    if fh > T:
                        if len(conf):
                            j = conf[-1]; wave = (j, bl[j], fh, fi)
                    else:
                        before = conf[conf < iT]
                        if len(before):
                            j = before[-1]; q = j + int(np.argmax(bh[j:n]))
                            wave = (j, bl[j], bh[q], int(bih[q]))
                    if wave and wave[2] <= wave[1]: wave = None
                if opt['memory'] == 'last':           # a wave that comes back after another one is new again
                    now = None if wave is None else (wave[1], wave[2])
                    if now is not None and now != prev_wave:
                        used.clear()
                    if now is not None:
                        prev_wave = now
                if act is not None:
                    if H[i] > act['end']:
                        act['close_i'] = i; act['why'] = 'new high'; act = None
                    elif newbar and bc[n-1] < act['end'] - 0.786 * (act['end'] - act['start']):
                        act['close_i'] = i; act['why'] = '78.6'; act = None
                if (act is not None and opt['replace'] and wave is not None and i > wave[3]
                        and (wave[1], wave[2]) != (act['start'], act['end'])):
                    act['close_i'] = i - 1; act = None
                if act is None and wave is not None:
                    j, st, en, ie = wave
                    key = ie if opt['once_per_high'] else (ie, j)
                    line = en - 0.5 * (en - st)
                    if key not in used and i > ie and L_[i] <= line:
                        used.add(key)
                        earlier = opt['lookback'] and (L_[ie+1:i] <= line).any()
                        if not earlier and (ok or not opt['dir_at_touch']) and H[i] <= en:
                            act = dict(side=side, frame=fr, start=st, end=en, start_t=b.t.iat[j],
                                       end_i=ie, touch_i=i, close_i=None, why='open', sig=None, done=False)
                            visits.append(act)
                            if newbar and bc[n-1] < en - 0.786 * (en - st):
                                act['close_i'] = i; act['why'] = '78.6'; act = None
                if act is not None and opt['update_lines'] and wave is not None and wave[2] == act['end']:
                    act['start'] = wave[1]
                if act is not None and not act['done'] and ok and i > 0:
                    if (i > act['touch_i'] or opt['touch_can_signal']) and C[i] > C[i-1] and C[i] > O[i]:
                        act['done'] = True
                        st, en = act['start'], act['end']
                        Lv = en - 0.786 * (en - st) - 0.5 * A[i]
                        c = C[i]
                        if c > Lv and en > c:
                            act['sig'] = dict(i=i, stop=side * (c - 1.5 * (c - Lv)),
                                              target=side * (c + 0.2 * (en - c)), C=side * c)
    for v in visits:
        if v['close_i'] is None: v['close_i'] = len(m) - 1
    return visits

def dedupe(visits, opt):
    kept = []
    cand = sorted([v for v in visits if v['sig']], key=lambda v: (v['sig']['i'], v['frame'] != opt['tie']))
    for v in cand:
        def clash(u):
            if u['side'] != v['side']: return False
            if opt['overlap'] == 'visit':
                return u['touch_i'] <= v['close_i'] and v['touch_i'] <= u['close_i']
            return False
        if not any(clash(u) for u in kept):
            kept.append(v)
    return kept

def settle(d, T, ts, side, i0, stop, target):
    if side == 1: o, h, l, ent = d['bo'], d['bh'], d['bl'], d['ao'][i0]
    else:         o, h, l, ent = d['ao'], d['ah'], d['al'], d['bo'][i0]
    o, h, l = side * o[i0:], (side * h[i0:] if side == 1 else -l[i0:]), (side * l[i0:] if side == 1 else -h[i0:])
    s, t = side * stop, side * target
    hit = np.flatnonzero((l <= s) | (h >= t) | (o <= s) | (o >= t))
    if not len(hit): return ent, None, None, None
    q = hit[0]
    if o[q] <= s: px = o[q]
    elif o[q] >= t: px = o[q]
    elif l[q] <= s: px = s
    else: px = t
    return ent, side * px, i0 + q, (px - side * ent) / PIP

def trades(d, m, kept):
    T = d.t
    arr = {c: d[c].values for c in d.columns[1:]}
    tv = d.t.values
    out = []
    for v in kept:
        sg = v['sig']; close = m.end.iat[sg['i']]
        i0 = int(np.searchsorted(tv, close.to_datetime64()))
        i1 = int(np.searchsorted(tv, (close + pd.Timedelta('1min')).to_datetime64()))
        if i1 >= len(d): continue
        r = dict(entry_time=T.iat[i0], side='buy' if v['side'] == 1 else 'sell', frame=v['frame'],
                 signal_bar=m.t.iat[sg['i']], wave_start_time=v['start_t'],
                 wave_start=abs(v['start']), wave_end_time=m.t.iat[v['end_i']], wave_end=abs(v['end']),
                 stop=round(sg['stop'], 4), target=round(sg['target'], 4))
        for tag, ii, extra in (('raw', i0, 0.0), ('main', i1, 0.5)):
            ent, px, ix, pips = settle(arr, T, None, v['side'], ii, sg['stop'], sg['target'])
            r[f'entry_{tag}'] = ent
            r[f'exit_{tag}'] = px
            r[f'exit_time_{tag}'] = T.iat[ix] if ix is not None else None
            r[f'pips_{tag}'] = None if pips is None else round(pips - extra, 2)
        out.append(r)
    return pd.DataFrame(out).sort_values('entry_time').reset_index(drop=True)

PERIODS = [('P1', '2022-02-11', '2023-02-01'), ('P2', '2023-02-01', '2024-02-01'), ('P3', '2024-02-01', '2025-07-01')]

def period(t):
    for p, a, b in PERIODS:
        if pd.Timestamp(a, tz='UTC') <= t < pd.Timestamp(b, tz='UTC'): return p

def build(d, m, opt):
    if opt['min_spread']:
        d = d.copy()
        for x in 'ohlc':
            d['a' + x] = np.maximum(d['a' + x], d['b' + x] + opt['min_spread'] * PIP)
    t = trades(d, m, dedupe(signals(m, opt), opt))
    t.insert(0, 'period', t.entry_time.map(period))
    return t[t.period.notna()].reset_index(drop=True)

if __name__ == '__main__':
    d = load(); m = m15_bars(d)
    print(len(d), d.t.min(), d.t.max())
    t = build(d, m, OPT)
    t.to_csv(f'{ROOT}/research_pdca/repro_blind/tables/trades_blind.csv', index=False)
    for p, g in t.groupby('period'):
        for tag in ('raw', 'main'):
            x = g[f'pips_{tag}'].dropna().astype(float)
            print(p, tag, 'n', len(g), 'settled', len(x), 'win', int((x > 0).sum()), 'total', round(x.sum(), 1))
        print(p, g.side.value_counts().to_dict(), g.frame.value_counts().to_dict())
