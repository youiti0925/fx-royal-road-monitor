"""Track B library: locked loader, bars, the 8 swing rules, accounting, combination. numpy + pandas only."""
import os, glob, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CACHE = os.path.join(HERE, 'out', 'cache')
PAIRS = ['USDJPY', 'EURUSD', 'GBPUSD', 'AUDUSD', 'EURJPY', 'GBPJPY', 'AUDJPY']
CCY = ['USD', 'EUR', 'GBP', 'AUD', 'JPY']
RULES = ['B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8']
LOCK_MIN = int((dt.datetime(2024, 1, 1) - dt.datetime(1970, 1, 1)).total_seconds() // 60)
COLS = ['bo', 'bh', 'bl', 'bc', 'ao', 'ah', 'al', 'ac']
CSVCOLS = ['BidOpen', 'BidHigh', 'BidLow', 'BidClose', 'AskOpen', 'AskHigh', 'AskLow', 'AskClose']
SEED = 20261223

def pip(p): return 0.01 if p.endswith('JPY') else 0.0001

def files(pair):
    if pair not in PAIRS: raise ValueError('closed pair ' + pair)
    d2 = 'fxcm_m1_holdout' if pair in ('GBPJPY', 'AUDJPY') else 'fxcm_m1'
    out = []
    for y in range(2015, 2024):               # development: file years <= 2023 only
        d = 'fxcm_m1_old' if y <= 2021 else d2
        f = os.path.join(REPO, 'data', 'ohlc', d, f'{pair}_m1_{y}.csv.gz')
        if not os.path.exists(f): raise FileNotFoundError(f)
        out.append(f)
    return out

def ny_shift(t):
    """minutes to add to UTC epoch minutes to get New York local + 7h (so 17:00 NY = midnight)."""
    hrs = t // 60
    u = np.unique(hrs)
    ny = ZoneInfo('America/New_York')
    off = np.array([int(dt.datetime.fromtimestamp(int(h) * 3600, ny).utcoffset().total_seconds() // 60) for h in u])
    return off[np.searchsorted(u, hrs)] + 420

def build_pair(pair):
    parts = []
    for f in files(pair):
        df = pd.read_csv(f, dtype={'DateTime': str})
        df = df[df['DateTime'].str.slice(6, 10).astype(int) < 2024]   # lock: raw string, before prices are used
        ts = pd.to_datetime(df['DateTime'], format='%m/%d/%Y %H:%M:%S.%f')
        t = ts.values.astype('datetime64[m]').astype(np.int64)
        assert len(t) == 0 or t.max() < LOCK_MIN
        parts.append((t, df[CSVCOLS].to_numpy(np.float64)))
    t = np.concatenate([p[0] for p in parts]); x = np.concatenate([p[1] for p in parts])
    o = np.argsort(t, kind='stable'); t, x = t[o], x[o]
    keep = np.r_[True, np.diff(t) > 0]; t, x = t[keep], x[keep]
    x[:, 4:] = np.maximum(x[:, 4:], x[:, :4])                        # crossed quotes
    ok = np.isfinite(x).all(1)
    for k in (0, 4):
        o_, h, l, c = x[:, k], x[:, k+1], x[:, k+2], x[:, k+3]
        ok &= (h >= np.maximum(o_, c) - 1e-9) & (l <= np.minimum(o_, c) + 1e-9) & (l > 0)
    t, x = t[ok], x[ok]
    tl = t + ny_shift(t)
    wd = (tl // 1440 + 3) % 7
    m = (wd < 5) & (tl < LOCK_MIN)                                   # drop Fri 17:00 - Sun 17:00 NY; no 2024 trading day
    t, x, tl = t[m], x[m], tl[m]
    assert t.max() < LOCK_MIN and np.all(np.diff(tl) > 0)
    d = {c: x[:, i] for i, c in enumerate(COLS)}
    d['t'] = t; d['tl'] = tl
    return d

def load_all():
    data = {}
    for p in PAIRS:
        z = np.load(os.path.join(CACHE, p + '.npz'))
        d = {k: z[k] for k in z.files}
        assert d['t'].max() < LOCK_MIN, 'lock violated'
        data[p] = d
    return data

# ---------------- bars ----------------
def agg(d, width):
    key = d['tl'] // width
    s = np.flatnonzero(np.r_[True, np.diff(key) != 0]); e = np.r_[s[1:], len(key)] - 1
    return dict(k=key[s], n=e - s + 1, o=d['bo'][s], h=np.maximum.reduceat(d['bh'], s),
                l=np.minimum.reduceat(d['bl'], s), c=d['bc'][e], mc=(d['bc'][e] + d['ac'][e]) / 2)

def prev_ext(a, n, fn):
    """max/min of the previous n values, excluding the current one."""
    s = pd.Series(a).rolling(n)
    return (s.max() if fn == 'max' else s.min()).shift(1).to_numpy()

def wilder(a, n):
    return pd.Series(a).ewm(alpha=1/n, adjust=False, min_periods=n).mean().to_numpy()

def atr(b, n=14):
    pc = np.r_[np.nan, b['c'][:-1]]
    tr = np.fmax(b['h'] - b['l'], np.fmax(np.abs(b['h'] - pc), np.abs(b['l'] - pc)))
    return wilder(tr, n)

def rsi(c, n=3):
    dlt = np.r_[0.0, np.diff(c)]
    up, dn = wilder(np.maximum(dlt, 0), n), wilder(np.maximum(-dlt, 0), n)
    with np.errstate(invalid='ignore', divide='ignore'):
        return 100 * up / (up + dn)

def calendar(data):
    lo = min(int(d['tl'][0] // 1440) for d in data.values()); hi = max(int(d['tl'][-1] // 1440) for d in data.values())
    days = np.arange(lo, hi + 1)
    return days[(days + 3) % 7 < 5]

def nextwd(d):
    return d + (3 if (d + 3) % 7 == 4 else 1)

def exec_time(d):   # 20:00 NY after the 17:00 close of trading day d (Friday -> Sunday 20:00)
    return nextwd(d) * 1440 + 180

def prep(pair, d, cal):
    D = agg(d, 1440)
    valid = D['n'] >= 720
    D = {k: v[valid] for k, v in D.items()}
    r = np.r_[np.nan, np.diff(np.log(D['mc']))]
    sig = np.sqrt(pd.Series(r ** 2).ewm(halflife=33, min_periods=60).mean().to_numpy())
    D['r'] = r; D['sig'] = sig
    with np.errstate(invalid='ignore'):
        D['w'] = np.minimum(3.0, 0.005 / sig)
    D['atr'] = atr(D); D['rsi'] = rsi(D['c'])
    D['sma100'] = pd.Series(D['c']).rolling(100).mean().to_numpy()
    D['sma50'] = pd.Series(D['c']).rolling(50).mean().to_numpy()
    H = agg(d, 240)
    H = {k: v[H['n'] >= 120] for k, v in H.items()}
    H['atr'] = atr(H); H['hi'] = prev_ext(H['h'], 30, 'max'); H['lo'] = prev_ext(H['l'], 30, 'min')
    mid_o = (d['bo'] + d['ao']) / 2
    mid_c = (d['bc'] + d['ac']) / 2
    # mark at each calendar close: last mid before 17:00 NY
    i = np.searchsorted(d['tl'], (cal + 1) * 1440, 'left') - 1
    mark = np.where(i >= 0, mid_c[np.maximum(i, 0)], np.nan)
    return dict(pair=pair, D=D, H=H, mid_o=mid_o, mark=mark, **{k: d[k] for k in ('tl', 'bo', 'bh', 'bl', 'ao', 'ah', 'al')})

# ---------------- rules ----------------
class Book:
    """position holder for one rule x pair; fills are (m1 index, new signed weight, price, mid)."""
    def __init__(self, P):
        self.P = P; self.tl = P['tl']; self.w = 0.0; self.fills = []; self.dec = []
        self.stop = None; self.checked = 0

    def idx(self, T):
        return int(self.tl.searchsorted(T, 'left'))

    def check_stop(self, j):
        """scan bars [checked, j) for the active stop. True if stopped out."""
        i0 = self.checked
        if j > i0: self.checked = j
        if self.w == 0 or self.stop is None or j <= i0: return False
        P = self.P
        hit = (P['bl'][i0:j] <= self.stop) if self.w > 0 else (P['ah'][i0:j] >= self.stop)
        k = int(hit.argmax())
        if not hit[k]: return False
        i = i0 + k
        half = (P['ao'][i] - P['bo'][i]) / 2
        if self.w > 0:
            px = min(self.stop, P['bo'][i]); mid = px + half
        else:
            px = max(self.stop, P['ao'][i]); mid = px - half
        self.fills.append((i, 0.0, float(px), float(mid)))
        self.w = 0.0; self.stop = None
        return True

    def trade(self, i, target):
        """market fill at bar i if the sign changes or the size moves more than 20%."""
        if i >= len(self.tl): return False
        w = self.w
        if np.sign(target) == np.sign(w) and (target == 0 or abs(target - w) <= 0.2 * abs(w)): return False
        P = self.P
        buy = target > w
        px = P['ao'][i] if buy else P['bo'][i]
        self.fills.append((i, float(target), float(px), float(P['mid_o'][i])))
        self.w = float(target)
        if target == 0: self.stop = None
        return True

def run_daily(P, sigfn, lag=0):
    """sigfn(k, state) -> (direction or fraction, stop_distance or None) for D1 bar k."""
    B = Book(P); D = P['D']; st = {}
    for k in range(len(D['k'])):
        day = int(D['k'][k])
        c_i = B.idx((day + 1) * 1440)
        B.check_stop(c_i)
        ks = k - lag
        if ks < 0 or ks >= len(D['k']) or not np.isfinite(D['w'][ks]): continue
        res = sigfn(ks, B, st)
        if res is None: continue
        frac, stopdist = res
        target = frac * D['w'][ks]
        B.dec.append((day, float(target)))
        i = B.idx(exec_time(day))
        was = np.sign(B.w)
        stopped = B.check_stop(i)
        if stopped and np.sign(target) == was: continue      # a hold/resize is void after a stop
        old = np.sign(B.w)
        if B.trade(i, target) and stopdist is not None and target != 0 and np.sign(target) != old:
            B.stop = B.fills[-1][2] - np.sign(target) * stopdist
            B.checked = i
    B.check_stop(len(P['tl']))
    return B

def weekly(D):
    """decision points: every Friday calendar date, on the latest valid D1 bar of that week (no look-ahead)."""
    k = D['k']
    fri = np.unique(k - (k + 3) % 7 + 4)
    idx = np.searchsorted(k, fri, 'right') - 1
    return list(zip(fri.tolist(), idx.tolist()))

def run_weekly(P, fracfn, lag=0, last_tl=None):
    B = Book(P); D = P['D']
    for fri, k in weekly(D):
        k -= lag
        if k < 0 or k >= len(D['k']) or not np.isfinite(D['w'][k]): continue
        if (fri + 1) * 1440 > P['tl'][-1] + 3000: continue    # week not finished in the data
        frac = fracfn(k)
        if frac is None: continue
        target = frac * D['w'][k]
        B.dec.append((fri, float(target)))
        B.trade(B.idx(exec_time(fri)), target)
    return B

def mom_sig(D, n):
    def f(k):
        if k < n: return None
        return float(np.sign(D['mc'][k] - D['mc'][k - n]))
    return f

def breakout_sig(D, n_in, n_out):
    hi, lo = prev_ext(D['h'], n_in, 'max'), prev_ext(D['l'], n_in, 'min')
    xh, xl = prev_ext(D['h'], n_out, 'max'), prev_ext(D['l'], n_out, 'min')
    c = D['c']
    def f(k, B, st):
        if not np.isfinite(hi[k]): return None
        pos = np.sign(B.w)
        if c[k] > hi[k]: pos = 1
        elif c[k] < lo[k]: pos = -1
        elif pos > 0 and c[k] < xl[k]: pos = 0
        elif pos < 0 and c[k] > xh[k]: pos = 0
        return float(pos), None
    return f

def b5_sig(D):
    c, s, q, a = D['c'], D['sma100'], D['rsi'], D['atr']
    def f(k, B, st):
        if not np.isfinite(s[k]): return None
        pos = np.sign(B.w)
        if pos != 0:
            st['held'] += 1
            if (pos > 0 and q[k] >= 50) or (pos < 0 and q[k] <= 50) or st['held'] >= 10:
                return 0.0, None
            return float(pos), None
        if c[k] > s[k] and q[k] < 20: st['held'] = 0; return 1.0, 2.5 * a[k]
        if c[k] < s[k] and q[k] > 80: st['held'] = 0; return -1.0, 2.5 * a[k]
        return 0.0, None
    return f

def b6_sig(D):
    mc = D['mc']
    r5 = np.r_[np.full(5, np.nan), mc[5:] / mc[:-5] - 1]
    sd = pd.Series(mc).pct_change().rolling(60).std().to_numpy() * np.sqrt(5)
    def f(k, B, st):
        if not np.isfinite(sd[k]): return None
        if abs(r5[k]) > 1.5 * sd[k]:
            st['held'] = 0
            return float(-np.sign(r5[k])), None
        pos = np.sign(B.w)
        if pos != 0:
            st['held'] += 1
            if st['held'] >= 3: return 0.0, None
        return float(pos), None
    return f

def strength(Ps):
    """per pair-day-index rank fraction for B7 from 63-day vol-scaled returns known at each calendar day."""
    days = np.unique(np.concatenate([P['D']['k'] for P in Ps.values()]))
    S = {c: np.zeros(len(days)) for c in CCY}; N = {c: 0 for c in CCY}
    for p, P in Ps.items():
        D = P['D']; mc = D['mc']
        z = np.full(len(mc), np.nan)
        z[63:] = np.log(mc[63:] / mc[:-63]) / (D['sig'][63:] * np.sqrt(63))
        j = np.searchsorted(D['k'], days, 'right') - 1
        zz = np.where(j >= 0, z[np.maximum(j, 0)], np.nan)
        S[p[:3]] += zz; S[p[3:]] -= zz; N[p[:3]] += 1; N[p[3:]] += 1
    M = np.column_stack([S[c] / N[c] for c in CCY])
    rank = M.argsort(1, kind='stable').argsort(1, kind='stable') + 1.0
    rank[~np.isfinite(M).all(1)] = np.nan
    return days, rank

def b7_sig(P, days, rank):
    a, b = CCY.index(P['pair'][:3]), CCY.index(P['pair'][3:])
    def f(k):
        j = np.searchsorted(days, P['D']['k'][k])
        v = (rank[j, a] - rank[j, b]) / 4
        return float(v) if np.isfinite(v) else None
    return f

def run_h4(P, lag=0):
    B = Book(P); D, H = P['D'], P['H']
    dclose = (D['k'] + 1) * 1440
    best = 0.0
    for k in range(len(H['k'])):
        T = int((H['k'][k] + 1) * 240)
        c_i = B.idx(T)
        B.check_stop(c_i)
        ks = k - lag
        if ks < 0 or ks >= len(H['k']): continue
        j = int(dclose.searchsorted((H['k'][ks] + 1) * 240, 'right')) - 1
        if j < 0 or not np.isfinite(D['w'][j]) or not np.isfinite(D['sma50'][j]) or not np.isfinite(H['hi'][ks]):
            continue
        c, a = H['c'][ks], H['atr'][ks]
        trend = np.sign(D['c'][j] - D['sma50'][j])
        sig = 1 if (c > H['hi'][ks] and trend > 0) else (-1 if (c < H['lo'][ks] and trend < 0) else 0)
        pos = np.sign(B.w)
        d = sig if sig != 0 else pos
        target = d * D['w'][j]
        ex = exec_time(T // 1440 - 1) if T % 1440 == 0 else T + 5
        B.dec.append((T, float(target)))
        i = B.idx(ex)
        # trailing level is known at the H4 close; the old level stays active until then
        if pos != 0 and d == pos:
            best = max(best, c) if pos > 0 else min(best, c)
            lvl = best - pos * 3 * a
            B.stop = max(B.stop, lvl) if pos > 0 else min(B.stop, lvl)
        stopped = B.check_stop(i)
        if stopped and d == pos: continue
        old = np.sign(B.w)
        if target == 0: continue
        if B.trade(i, target) and np.sign(target) != old:
            best = c; B.stop = best - d * 3 * a; B.checked = i
    B.check_stop(len(P['tl']))
    return B

def run_rules(Ps, lag=0, rules=RULES):
    books = {r: {} for r in rules}
    days, rank = strength(Ps) if 'B7' in rules else (None, None)
    for p, P in Ps.items():
        D = P['D']
        mk = {'B1': lambda: run_weekly(P, mom_sig(D, 63), lag), 'B2': lambda: run_weekly(P, mom_sig(D, 252), lag),
              'B3': lambda: run_daily(P, breakout_sig(D, 20, 10), lag), 'B4': lambda: run_daily(P, breakout_sig(D, 55, 20), lag),
              'B5': lambda: run_daily(P, b5_sig(D), lag), 'B6': lambda: run_daily(P, b6_sig(D), lag),
              'B7': lambda: run_weekly(P, b7_sig(P, days, rank), lag), 'B8': lambda: run_h4(P, lag)}
        for r in rules:
            books[r][p] = mk[r]()
    return books

# ---------------- accounting ----------------
NEED = {'B1': 64, 'B2': 253, 'B3': 61, 'B4': 61, 'B5': 101, 'B6': 66, 'B7': 64, 'B8': 61}

def load_rates():
    r = pd.read_csv(os.path.join(HERE, 'rates.csv')).set_index('year')
    return r

def rate_diff(pair, cal, rates):
    yr = (np.datetime64('1970-01-01') + cal.astype('timedelta64[D]')).astype('datetime64[Y]').astype(int) + 1970
    return np.array([rates.at[y, pair[:3]] - rates.at[y, pair[3:]] for y in yr]) / 100

def account(P, B, cal, rd, meta=None):
    """daily arrays (price pnl incl. spread, turnover in price units, interest, positive interest, 1% margin)
    and one record per position."""
    n = len(cal); out = np.zeros((5, n)); trades = []
    fills = B.fills
    fday = [int(P['tl'][f[0]] // 1440) for f in fills]
    pp = pip(P['pair']); mark = P['mark']
    qty = 0.0; fi = 0; prev_val = 0.0; cash = 0.0; pos = None
    cl = cal.tolist(); ml = mark.tolist()
    for r in range(n):
        day = cl[r]
        if r > 0 and qty != 0:
            nights = day - cl[r-1]
            notional = qty * ml[r-1]
            it = notional * rd[r-1] * nights / 365
            mg = -abs(notional) * 0.01 * nights / 365
            out[2, r] += it; out[3, r] += max(it, 0); out[4, r] += mg
            pos['int'] += it; pos['intpos'] += max(it, 0); pos['mg'] += mg
        while fi < len(fills) and fday[fi] <= day:
            i, w, px, mid = fills[fi]; fi += 1
            newq = w / mid if w != 0 else 0.0
            dq = newq - qty
            cash -= dq * px
            out[1, r] += abs(dq) * pp
            closing = pos is not None and (newq == 0 or np.sign(newq) != np.sign(qty))
            if closing:
                pos['cash'] -= -qty * px; pos['turn'] += abs(qty) * pp
                pos.update(exit_row=r, exit_i=i, exit_px=px, closed=True)
                trades.append(pos); pos = None; opened = newq
            elif pos is not None:
                pos['cash'] -= dq * px; pos['turn'] += abs(dq) * pp
                opened = 0
            else:
                opened = newq
            if pos is None and opened != 0:
                pos = dict(side=int(np.sign(opened)), entry_row=r, entry_i=i, entry_px=px, q0=abs(opened),
                           qmax=abs(opened), cash=-opened * px, turn=abs(opened) * pp, int=0.0, intpos=0.0, mg=0.0, closed=False)
            qty = newq
            if pos is not None: pos['qmax'] = max(pos['qmax'], abs(qty))
        val = cash + qty * ml[r] if qty != 0 else cash
        out[0, r] = val - prev_val; prev_val = val
    if pos is not None:
        pos.update(cash=pos['cash'] + qty * ml[n-1], exit_row=n-1, exit_i=-1, exit_px=ml[n-1])
        trades.append(pos)
    return out, trades

VARIANTS = {'base': (1.0, False), 'nocredit': (1.0, True), 'margin2': (2.0, False), 'nofin': (None, False)}
COSTS = {0.3: 0.15, 0.8: 0.4, 1.5: 0.75}

def net_daily(a, c, variant):
    m, nocred = VARIANTS[variant]
    x = a[0] - COSTS[c] * a[1]
    if m is None: return x
    return x + (a[2] - a[3] if nocred else a[2]) + m * a[4]

def rule_start(Ps, cal, rule):
    s = 0
    for P in Ps.values():
        D = P['D']; n = NEED[rule]
        if len(D['k']) <= n: return len(cal)
        s = max(s, int(np.searchsorted(cal, D['k'][n])) + 1)
    return s

def combine(R, starts):
    """R: (rules, days) rule returns. Returns combined daily, scales, per-rule weight (scale / number live)."""
    nr, n = R.shape
    sd = pd.DataFrame(R.T).rolling(252).std().shift(1).to_numpy().T
    with np.errstate(divide='ignore', invalid='ignore'):
        sc = np.minimum(3.0, 0.10 / (sd * np.sqrt(252)))
    for i in range(nr):
        sc[i, :starts[i] + 252] = np.nan
    live = np.isfinite(sc)
    k = live.sum(0)
    wt = np.where(live, sc, 0) / np.maximum(k, 1)
    return (wt * R).sum(0), sc, wt

def pipeline(data, lag=0, rates=None):
    cal = calendar(data)
    Ps = {p: prep(p, data[p], cal) for p in PAIRS}
    books = run_rules(Ps, lag)
    rates = load_rates() if rates is None else rates
    A = np.zeros((len(RULES), len(PAIRS), 5, len(cal))); T = []
    for j, p in enumerate(PAIRS):
        rd = rate_diff(p, cal, rates)
        for i, r in enumerate(RULES):
            a, tr = account(Ps[p], books[r][p], cal, rd)
            A[i, j] = a
            for x in tr: x.update(rule=r, pair=p)
            T += tr
    starts = [rule_start(Ps, cal, r) for r in RULES]
    return dict(cal=cal, Ps=Ps, books=books, A=A, trades=T, starts=starts)

def ball(res, c=0.3, variant='base'):
    X = net_daily(np.moveaxis(res['A'], 2, 0), c, variant)          # rules x pairs x days
    R = X.mean(1)
    comb, sc, wt = combine(R, res['starts'])
    return comb, R, X, sc, wt

# ---------------- statistics ----------------
def dates(cal): return (np.datetime64('1970-01-01') + cal.astype('timedelta64[D]'))

def nw_t(x, lags=4):
    x = np.asarray(x, float); n = len(x)
    if n < 10: return np.nan
    e = x - x.mean(); v = (e @ e) / n
    for l in range(1, lags + 1):
        v += 2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l]) / n
    return float(x.mean() / np.sqrt(v / n)) if v > 0 else np.nan

def weekly_sum(x, cal):
    wk = (cal + 3) // 7
    u, inv = np.unique(wk, return_inverse=True)
    return np.bincount(inv, weights=x, minlength=len(u))

def cluster_t(v, g):
    v = np.asarray(v, float)
    if len(v) < 2: return np.nan
    u, inv = np.unique(g, return_inverse=True)
    if len(u) < 2: return np.nan
    s = np.bincount(inv, weights=v - v.mean())
    se = np.sqrt((s @ s) * len(u) / (len(u) - 1)) / len(v)
    return float(v.mean() / se) if se > 0 else np.nan

def maxdd(x):
    c = np.r_[0, np.cumsum(x)]
    return float((np.maximum.accumulate(c) - c).max())
