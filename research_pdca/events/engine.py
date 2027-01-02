"""Event study engine for DESIGN.md. Discovery (2015-2020) only: the locked phase is not implemented.

Times are UTC epoch minutes. usage: python engine.py cache PAIR   (build one npz cache)
"""
import os, sys, gzip
from pathlib import Path
from zoneinfo import ZoneInfo
from datetime import datetime, timezone
import numpy as np
import pandas as pd

ROOT = Path('/home/user/fx-royal-road-monitor')
HERE = ROOT / 'research_pdca/events'
CACHE = HERE / 'cache'
PAIRS = ['USDJPY', 'EURUSD', 'GBPUSD', 'AUDUSD', 'EURJPY', 'GBPJPY', 'AUDJPY']
RAW = ['BidOpen', 'BidHigh', 'BidLow', 'BidClose', 'AskOpen', 'AskHigh', 'AskLow', 'AskClose']
COLS = ['bo', 'bh', 'bl', 'bc', 'ao', 'ah', 'al', 'ac']
CSV_SHA = '63e6ea10729855a59d4cbf7d4008a4ca828b69ac29fcb0f6b6cfb3b2f5146c83'
SEED = 20261223
DAY = 1440
LOCK = int(np.datetime64('2021-01-01T00:00', 'm').astype(np.int64))
ZONE = {'FOMC': 'America/New_York', 'NFP': 'America/New_York', 'CPI': 'America/New_York',
        'ECB': 'Europe/Berlin', 'BOJ': 'Asia/Tokyo', 'BOE': 'Europe/London'}
USD = {'USDJPY': 1, 'EURUSD': -1, 'GBPUSD': -1, 'AUDUSD': -1}
BASKET = {'FOMC': USD, 'NFP': USD, 'CPI': USD,
          'ECB': {'EURUSD': 1, 'EURJPY': 1}, 'BOE': {'GBPUSD': 1, 'GBPJPY': 1},
          'BOJ': {'USDJPY': -1, 'EURJPY': -1, 'GBPJPY': -1, 'AUDJPY': -1}}
PRIMARY = {'FOMC': 'USDJPY', 'NFP': 'USDJPY', 'CPI': 'USDJPY', 'ECB': 'EURUSD', 'BOE': 'GBPUSD', 'BOJ': 'USDJPY'}
ALL6 = ['FOMC', 'NFP', 'CPI', 'ECB', 'BOJ', 'BOE']
TESTS = {'T01': ['FOMC'], 'T02': ['FOMC'], 'T03': ALL6, 'T04': ['NFP', 'CPI'], 'T05': ['NFP', 'CPI'],
         'T06': ['NFP', 'CPI'], 'T07': ['FOMC', 'ECB', 'BOE'], 'T08': ['FOMC', 'ECB', 'BOE'],
         'T09': ['NFP', 'CPI'], 'T10': ALL6, 'T11': ALL6, 'T12': ['BOJ'], 'T13': ['BOJ'], 'T14': ['BOJ']}
FIXED = {'T01', 'T02', 'T12'}
AGAINST = {'T03', 'T06', 'T08', 'T09', 'T11', 'T14'}


def pip(pair):
    return 0.01 if pair.endswith('JPY') else 0.0001


def day_of(t):
    return int(t) // DAY


def weekday(d):
    return (d + 3) % 7  # Mon=0


def to_local(t, zone):
    return datetime.fromtimestamp(int(t) * 60, timezone.utc).astimezone(ZoneInfo(zone))


def from_local(d, hh, mm, zone):
    """Epoch minute of local clock time hh:mm on epoch day d (a local date) in zone."""
    x = datetime.fromtimestamp(d * 86400, timezone.utc)
    return int(datetime(x.year, x.month, x.day, hh, mm, tzinfo=ZoneInfo(zone)).timestamp()) // 60


def local_day(t, zone):
    x = to_local(t, zone)
    return int(datetime(x.year, x.month, x.day, tzinfo=timezone.utc).timestamp()) // 86400


def datestr(d):
    return str(np.datetime64(int(d), 'D'))


def year_of(t):
    return int(str(np.datetime64(int(t), 'm'))[:4])


# ---------------- loader ----------------
def cache_pair(pair, phase='discovery'):
    assert phase == 'discovery', 'locked phase is not implemented: it stays closed'
    assert pair in PAIRS
    ts, vs = [], []
    for y in range(2015, 2021):
        path = ROOT / 'data/ohlc/fxcm_m1_old' / f'{pair}_m1_{y}.csv.gz'
        assert int(path.name.split('_')[-1][:4]) < 2021
        df = pd.read_csv(path)
        t = pd.to_datetime(df['DateTime'], format='%m/%d/%Y %H:%M:%S.%f').values.astype('datetime64[m]').astype(np.int64)
        assert t.max() < LOCK
        ts.append(t)
        vs.append(df[RAW].to_numpy(np.float64))
    t, v = np.concatenate(ts), np.concatenate(vs)
    o = np.argsort(t, kind='stable')
    t, v = t[o], v[o]
    keep = np.r_[True, t[1:] != t[:-1]]
    t, v = t[keep], v[keep]
    ok = np.isfinite(v).all(1)
    t, v = t[ok], v[ok]
    crossed = int((v[:, 4:] < v[:, :4]).any(1).sum())
    v[:, 4:] = np.maximum(v[:, 4:], v[:, :4])
    ok = np.ones(len(t), bool)
    for k in (0, 4):
        op, h, l, c = v[:, k], v[:, k + 1], v[:, k + 2], v[:, k + 3]
        ok &= (h >= np.maximum(op, c) - 1e-9) & (l <= np.minimum(op, c) + 1e-9) & (l > 0)
    bad = int((~ok).sum())
    t, v = t[ok], v[ok]
    # drop weekend bars (Fri 17:00 NY to Sun 17:00 NY)
    h = t // 60
    u, inv = np.unique(h, return_inverse=True)
    idx = pd.DatetimeIndex((u * 60).astype('datetime64[m]').astype('datetime64[s]')).tz_localize('UTC')
    off = (idx.tz_convert('America/New_York').tz_localize(None).values.astype('datetime64[m]').astype(np.int64) - u * 60)[inv]
    loc = t + off
    dow, mod = (loc // DAY + 3) % 7, loc % DAY
    closed = ((dow == 4) & (mod >= 1020)) | (dow == 5) | ((dow == 6) & (mod < 1020))
    t, v = t[~closed], v[~closed]
    assert t.max() < LOCK
    CACHE.mkdir(exist_ok=True)
    np.savez(CACHE / f'{pair}.npz', t=t, v=v)
    print(pair, 'rows', len(t), 'crossed', crossed, 'inconsistent', bad, 'weekend', int(closed.sum()),
          'first', np.datetime64(int(t[0]), 'm'), 'last', np.datetime64(int(t[-1]), 'm'), flush=True)


class P:
    """Bars of one pair."""

    def __init__(self, pair, t, v):
        self.pair, self.t, self.v = pair, t, v
        for i, c in enumerate(COLS):
            setattr(self, c, v[:, i])
        self._atr = {}

    def bar(self, tm):
        """Index of the first bar at or after tm, if within 5 minutes."""
        i = int(np.searchsorted(self.t, tm))
        if i < len(self.t) and self.t[i] - tm <= 5:
            return i
        return None

    def atr(self, d):
        """Mean mid high-low of the last 20 weekdays (>=720 bars) before epoch day d."""
        if d not in self._atr:
            a, b = np.searchsorted(self.t, [(d - 45) * DAY, d * DAY])
            out = None
            if b > a:
                days = self.t[a:b] // DAY
                s = np.flatnonzero(np.r_[True, days[1:] != days[:-1]])
                n = np.diff(np.r_[s, b - a])
                hi = np.maximum.reduceat((self.bh[a:b] + self.ah[a:b]) / 2, s)
                lo = np.minimum.reduceat((self.bl[a:b] + self.al[a:b]) / 2, s)
                ok = (n >= 720) & (((days[s] + 3) % 7) < 5)
                r = (hi - lo)[ok]
                if len(r) >= 20:
                    out = float(r[-20:].mean())
            self._atr[d] = out
        return self._atr[d]


def load(phase='discovery'):
    assert phase == 'discovery'
    out = {}
    for p in PAIRS:
        z = np.load(CACHE / f'{p}.npz')
        assert z['t'].max() < LOCK
        out[p] = P(p, z['t'], z['v'])
    return out


# ---------------- calendar ----------------
class Cal:
    def __init__(self, path=HERE / 'events.csv', phase='discovery'):
        assert phase == 'discovery'
        e = pd.read_csv(path)
        e = e[e.date_local < '2021-01-01'].copy()
        self.rows = []
        busy = set()
        for r in e.itertuples():
            tm = None
            if isinstance(r.ts_utc, str) and r.ts_utc.strip():
                tm = int(np.datetime64(r.ts_utc.replace(' ', 'T'), 'm').astype(np.int64))
                if tm >= LOCK:
                    continue
                d = tm // DAY
            else:
                d = int(np.datetime64(r.date_local, 'D').astype(np.int64))
            busy.add(d)
            used = r.unscheduled == 0 and tm is not None and r.confidence not in ('date_only', 'unverified')
            self.rows.append(dict(type=r.type, T=tm, d=d, used=used))
        self.busy = busy
        st = sorted((r['T'], r['T'] + (35 if r['type'] == 'BOJ' else 5)) for r in self.rows if r['T'] is not None)
        self.sa = np.array([a for a, _ in st], np.int64)
        self.sb = np.maximum.accumulate(np.array([b for _, b in st], np.int64))
        self.events = sorted((r for r in self.rows if r['used']), key=lambda r: r['T'])
        from importlib.util import spec_from_file_location, module_from_spec
        sp = spec_from_file_location('cload', ROOT / 'research_pdca/confluence/trackA/cload.py')
        m = module_from_spec(sp)
        sys.dont_write_bytecode = True
        sp.loader.exec_module(m)
        self.gotobi = set(int(x) for x in m.gotobi_days(2015, 2021))

    def stress(self, tm):
        i = int(np.searchsorted(self.sa, tm, 'right')) - 1
        return bool(i >= 0 and tm <= self.sb[i])

    def placebos(self, ev, test):
        """Same weekday within +-30 days, no calendar row on that UTC date or the one before."""
        zone = ZONE[ev['type']]
        lt = to_local(ev['T'], zone)
        ld = local_day(ev['T'], zone)
        out = []
        for k in (-28, -21, -14, -7, 7, 14, 21, 28):
            T = from_local(ld + k, lt.hour, lt.minute, zone)
            d = T // DAY
            if d < 16436 or T >= LOCK - 3 * DAY or d in self.busy or (d - 1) in self.busy:  # 16436 = 2015-01-01
                continue
            if test == 'T12' and ((d in self.gotobi) != (ev['T'] // DAY in self.gotobi)):
                continue
            out.append(dict(type=ev['type'], T=T, d=d, used=True))
        return out


# ---------------- rule ----------------
def spec(test, ev):
    """(reaction window or None, entry time, exit time, stop in ATR)."""
    T, typ = ev['T'], ev['type']
    d = day_of(T)
    if test == 'T01':
        return None, T - DAY, T - 15, 1.0
    if test == 'T02':
        return None, T - 15, T + 120, 1.0
    if test == 'T03':
        if typ == 'BOJ':
            entry, ex = (d - 1) * DAY + 23 * 60 + 30, d * DAY + 120
        else:
            entry, ex = T - 360, T - 15
        return (entry - DAY, entry), entry, ex, 0.5
    if test in ('T05', 'T06'):
        return (T - 5, T + 30), T + 30, T + 240, 0.5
    if test in ('T07', 'T08'):
        entry = T + {'FOMC': 90, 'ECB': 120, 'BOE': 90}[typ]
        ex = (d + 1) * DAY + 420 if typ == 'FOMC' else T + 360
        return (T - 5, entry), entry, ex, 1.0 if typ == 'FOMC' else 0.5
    if test == 'T09':
        nd = local_day(T, 'America/New_York')
        entry = from_local(nd, 11, 0, 'America/New_York')
        return (T - 5, entry), entry, from_local(nd, 16, 55, 'America/New_York'), 0.5
    if test in ('T10', 'T11'):
        c = d * DAY + 20 * 60 + 55
        n = d + 1
        while weekday(n) >= 5:
            n += 1
        return (T - 5, c), n * DAY + 420, n * DAY + 20 * 60 + 55, 1.0
    if test == 'T12':
        return None, d * DAY, d * DAY + 120, 0.5
    if test in ('T13', 'T14'):
        entry = d * DAY + 480
        return (T - 5, entry), entry, d * DAY + 900, 0.5
    raise ValueError(test)


def basket_of(test, typ):
    if test in ('T01', 'T02'):
        return {'EURUSD': -1, 'GBPUSD': -1, 'AUDUSD': -1}
    if test == 'T04':
        return {'USDJPY': 1, 'EURUSD': -1}
    return BASKET[typ]


def primary_of(test, typ):
    return 'EURUSD' if test in ('T01', 'T02') else PRIMARY[typ]


def exit_index(p, i, exit_t):
    """Exit bar and the capped exit time: never past Friday 16:55 New York after the entry."""
    nd = local_day(p.t[i], 'America/New_York')
    fri = nd + (4 - weekday(nd)) % 7
    cap = from_local(fri, 16, 55, 'America/New_York')
    et = min(exit_t, cap)
    j = int(np.searchsorted(p.t, et))
    if j >= len(p.t) or p.t[j] >= cap + 5:
        j -= 1  # no bar left before the weekend: last bar
    return max(j, i)


def execute(p, cal, side, i, price, stop, exit_t, target=None, target_from=None):
    """One trade. side +1 long, -1 short. price = entry fill, stop/target = price levels or None."""
    ps = pip(p.pair)
    j = exit_index(p, i, exit_t)
    hs = ht = None
    if j > i:
        if stop is not None:
            hit = (p.bl[i:j] <= stop) if side > 0 else (p.ah[i:j] >= stop)
            if hit.any():
                hs = i + int(hit.argmax())
        if target is not None:
            k0 = i if target_from is None else target_from
            if j > k0:
                hit = (p.bh[k0:j] >= target) if side > 0 else (p.al[k0:j] <= target)
                if hit.any():
                    ht = k0 + int(hit.argmax())
    how = 'time'
    if hs is not None and (ht is None or hs <= ht):
        how, k = 'stop', hs
        s = cal.stress(p.t[k])
        if side > 0:
            px = min(stop, p.bo[k], p.bc[k]) if s else min(stop, p.bo[k])
        else:
            px = max(stop, p.ao[k], p.ac[k]) if s else max(stop, p.ao[k])
    elif ht is not None:
        how, k, px = 'target', ht, target
    else:
        k = j
        px = p.bo[k] if side > 0 else p.ao[k]
    return dict(pair=p.pair, side=side, gross=side * (px - price) / ps,
                stress=int(cal.stress(p.t[i])) + int(cal.stress(p.t[k])),
                spread=(p.ao[i] - p.bo[i]) / ps, how=how, t_in=int(p.t[i]), t_out=int(p.t[k]),
                t_exit_bar=int(p.t[j]), entry=float(price), exit=float(px),
                stopdist=None if stop is None else abs(price - stop) / ps)


def net(tr, level):
    s = {1: 1.0, 2: 2.0, 3: 1.0}[level]
    return tr['gross'] - 0.3 - s * tr['stress'] - (1.0 if level == 3 else 0.0)


def plan_market(data, test, ev, delay=0):
    """Decision using only prices up to the open of the entry bar. Returns (status, plan)."""
    rw, entry, ex, k = spec(test, ev)
    bk = basket_of(test, ev['type'])
    # only days completed before the entry: T01 and T03-BOJ enter on the date before the event
    d = day_of(min(ev['T'], entry))
    atr = {pr: data[pr].atr(d) for pr in bk}
    if any(a is None or a <= 0 for a in atr.values()):
        return 'no_atr', None
    r = None
    if rw is not None:
        vals = []
        for pr, s in bk.items():
            p = data[pr]
            a, b = p.bar(rw[0]), p.bar(rw[1])
            if a is None or b is None:
                return 'no_data', None
            vals.append(s * ((p.bo[b] + p.ao[b]) - (p.bo[a] + p.ao[a])) / 2 / atr[pr])
        r = float(np.mean(vals))
        if abs(r) < 0.25:
            return 'filtered', None
    idx = {}
    for pr in bk:
        i = data[pr].bar(entry + delay)
        if i is None:
            return 'no_data', None
        idx[pr] = i
    if test in FIXED:
        side = {pr: 1 for pr in bk}
    else:
        D = int(np.sign(r)) * (-1 if test in AGAINST else 1)
        side = {pr: D * s for pr, s in bk.items()}
    return 'trade', dict(r=r, side=side, idx=idx, exit=ex, atr=atr, k=k, bk=bk,
                         start=rw[0] if rw else entry)


def mkt(data, cal, pl, pr, side, target=False):
    p = data[pr]
    i = pl['idx'][pr]
    price = p.ao[i] if side > 0 else p.bo[i]
    dist = pl['k'] * pl['atr'][pr]
    return execute(p, cal, side, i, price, price - side * dist, pl['exit'],
                   target=price + side * dist / 2 if target else None)


def run_market(data, cal, test, ev, full=True):
    status, pl = plan_market(data, test, ev)
    if status != 'trade':
        return status, None
    bk = pl['bk']
    res = dict(trades=[mkt(data, cal, pl, pr, pl['side'][pr]) for pr in bk], start=pl['start'], r=pl['r'])
    if full:
        res['v70'] = [mkt(data, cal, pl, pr, pl['side'][pr], True) for pr in bk]
        ref = {pr: (1 if test in FIXED else s) for pr, s in bk.items()}  # D = +1
        res['plus'] = [mkt(data, cal, pl, pr, ref[pr]) for pr in bk]
        res['minus'] = [mkt(data, cal, pl, pr, -ref[pr]) for pr in bk]
        st, pl5 = plan_market(data, test, ev, delay=5)
        res['late'] = None
        if st == 'trade':
            res['late'] = [mkt(data, cal, pl5, pr, pl['side'][pr]) for pr in bk]
    return 'trade', res


def plan_breakout(p, T):
    a, b = np.searchsorted(p.t, [T - 60, T])
    if b - a < 30:
        return 'no_data', None
    ps = pip(p.pair)
    hi = float(((p.bh[a:b] + p.ah[a:b]) / 2).max()) + 2 * ps
    lo = float(((p.bl[a:b] + p.al[a:b]) / 2).min()) - 2 * ps
    c, e = np.searchsorted(p.t, [T, T + 6])
    if e <= c:
        return 'no_data', None
    for i in range(c, e):
        buy, sell = p.ah[i] >= hi, p.bl[i] <= lo
        if not (buy or sell):
            continue
        fb, fs = max(hi, p.ao[i], p.ac[i]), min(lo, p.bo[i], p.bc[i])
        if buy and sell:
            side = 1 if (p.bc[i] - fb) <= (fs - p.ac[i]) else -1
        else:
            side = 1 if buy else -1
        return 'trade', dict(i=i, side=side, fill=fb if side > 0 else fs, stop=lo if side > 0 else hi,
                             both=bool(buy and sell))
    return 'no_fill', None


def run_breakout(data, cal, ev, full=True):
    T = ev['T']
    out = dict(trades=[], v70=[], plus=[], minus=[], late=[], start=T - 60, r=None)
    status = []
    for pr, s in basket_of('T04', ev['type']).items():
        p = data[pr]
        st, pl = plan_breakout(p, T)
        status.append(st)
        if st != 'trade':
            continue
        i, side, fill, stop = pl['i'], pl['side'], pl['fill'], pl['stop']
        ex = T + 60
        tr = execute(p, cal, side, i, fill, stop, ex)
        out['trades'].append(tr)
        if not full:
            continue
        dist = abs(fill - stop)
        out['v70'].append(execute(p, cal, side, i, fill, stop, ex, target=fill + side * dist / 2, target_from=i + 1))
        # coin flip: the other side pays the same slippage beyond the trigger bar close
        if side > 0:
            alt = p.bc[i] - (fill - p.ac[i])
        else:
            alt = p.ac[i] + (p.bc[i] - fill)
        other = execute(p, cal, -side, i, alt, alt + side * dist, ex)
        both = {side: tr, -side: other}
        out['plus'].append(both[s])
        out['minus'].append(both[-s])
        k = p.bar(p.t[i] + 5)
        if k is not None:
            out['late'].append(execute(p, cal, side, k, p.ao[k] if side > 0 else p.bo[k], stop, ex))
    if not out['trades']:
        return ('no_fill' if 'no_fill' in status else 'no_data'), None
    if full and len(out['late']) == 0:
        out['late'] = None
    return 'trade', out


def run_event(data, cal, test, ev, full=True):
    if test == 'T04':
        return run_breakout(data, cal, ev, full)
    return run_market(data, cal, test, ev, full)


def value(trs, level):
    return float(np.mean([net(t, level) for t in trs]))
