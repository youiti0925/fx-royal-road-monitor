"""Loader with the lock, bars, calendar. Development only: nothing dated 2024 or later."""
import gzip, io, os
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path('/home/user/fx-royal-road-monitor')
HERE = ROOT / 'research_pdca/confluence/trackA'
CACHE = HERE / 'out/cache'
PAIRS = ['USDJPY', 'EURUSD', 'GBPUSD', 'AUDUSD', 'EURJPY', 'GBPJPY', 'AUDJPY']
HOLD = {'GBPJPY', 'AUDJPY'}
LOCK = int(np.datetime64('2024-01-01T00:00', 'm').astype(np.int64))
SEED = 20261223
COLS = ['bo', 'bh', 'bl', 'bc', 'ao', 'ah', 'al', 'ac']
RAW = ['BidOpen', 'BidHigh', 'BidLow', 'BidClose', 'AskOpen', 'AskHigh', 'AskLow', 'AskClose']


def pip(pair):
    return 0.01 if pair.endswith('JPY') else 0.0001


def offset_min(tmin, zone):
    """UTC offset in minutes of each epoch minute, in zone."""
    h = np.asarray(tmin) // 60
    u, inv = np.unique(h, return_inverse=True)
    idx = pd.DatetimeIndex((u * 60).astype('datetime64[m]').astype('datetime64[s]')).tz_localize('UTC')
    loc = idx.tz_convert(zone).tz_localize(None).values.astype('datetime64[m]').astype(np.int64)
    return (loc - u * 60)[inv]


def files(pair):
    out = []
    for y in range(2015, 2024):
        d = 'fxcm_m1_old' if y <= 2021 else ('fxcm_m1_holdout' if pair in HOLD else 'fxcm_m1')
        out.append(ROOT / 'data/ohlc' / d / f'{pair}_m1_{y}.csv.gz')
    return out


def read_one(path):
    """Rows dated >= 2024 are dropped on the raw string, before any price is parsed."""
    with gzip.open(path, 'rt') as f:
        head = f.readline()
        assert head.startswith('DateTime,'), path
        keep = []
        for line in f:
            if line[2] != '/' or line[5] != '/':
                raise ValueError(f'bad date in {path}')
            if line[6:10] < '2024':
                keep.append(line)
    df = pd.read_csv(io.StringIO(head + ''.join(keep)))
    t = pd.to_datetime(df['DateTime'], format='%m/%d/%Y %H:%M:%S.%f').values.astype('datetime64[m]').astype(np.int64)
    assert len(t) == 0 or t.max() < LOCK
    return t, df[RAW].to_numpy(np.float64)


def load_m1(pair):
    if pair not in PAIRS:
        raise ValueError(f'{pair} is closed')
    cache = CACHE / f'm1_{pair}.parquet'
    if cache.exists():
        df = pd.read_parquet(cache)
        assert df['t'].max() < LOCK
        d = {'t': df['t'].to_numpy(np.int64)}
        for c in COLS:
            d[c] = df[c].to_numpy(np.float64)
        return d
    parts = [read_one(p) for p in files(pair)]
    t = np.concatenate([p[0] for p in parts])
    v = np.concatenate([p[1] for p in parts])
    order = np.argsort(t, kind='stable')
    t, v = t[order], v[order]
    first = np.r_[True, t[1:] != t[:-1]]
    t, v = t[first], v[first]
    ok = np.isfinite(v).all(1)
    t, v = t[ok], v[ok]
    crossed = int((v[:, 4:] < v[:, :4]).any(1).sum())
    v[:, 4:] = np.maximum(v[:, 4:], v[:, :4])
    ok = np.ones(len(t), bool)
    for k in (0, 4):
        o, h, l, c = v[:, k], v[:, k + 1], v[:, k + 2], v[:, k + 3]
        ok &= (h >= np.maximum(o, c) - 1e-9) & (l <= np.minimum(o, c) + 1e-9) & (l > 0)
    bad = int((~ok).sum())
    t, v = t[ok], v[ok]
    loc = t + offset_min(t, 'America/New_York')
    dow = ((loc // 1440) + 3) % 7  # Mon=0
    mod = loc % 1440
    closed = ((dow == 4) & (mod >= 1020)) | (dow == 5) | ((dow == 6) & (mod < 1020))
    t, v = t[~closed], v[~closed]
    assert t.max() < LOCK
    df = pd.DataFrame(v, columns=COLS)
    df.insert(0, 't', t)
    CACHE.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache, index=False)
    print(pair, 'rows', len(t), 'crossed', crossed, 'inconsistent', bad, 'weekend', int(closed.sum()), flush=True)
    d = {'t': t}
    for i, c in enumerate(COLS):
        d[c] = v[:, i]
    return d


# ---------- calendar ----------
def day_of(t):
    return t // 1440


def week_of_day(d):
    return (d + 3) // 7


def slot_grid(start='2015-07-01', end='2023-12-31'):
    """All weekday decision times 00:00..16:00 UTC, without 24 Dec - 1 Jan. Data independent."""
    d = pd.date_range(start, end, freq='B')
    md = d.month * 100 + d.day
    d = d[(md < 1224) & (md > 101)]
    days = d.values.astype('datetime64[D]').astype(np.int64)
    return (days[:, None] * 1440 + np.arange(33)[None, :] * 30).ravel()


def gotobi_days(y0=2014, y1=2024):
    out = []
    for y in range(y0, y1):
        for m in range(1, 13):
            last = pd.Timestamp(y, m, 1).days_in_month
            for dd in sorted({5, 10, 15, 20, 25, min(30, last), last}):
                x = pd.Timestamp(y, m, dd)
                while x.weekday() >= 5:
                    x -= pd.Timedelta(days=1)
                out.append(x.to_datetime64().astype('datetime64[D]').astype(np.int64))
    return np.unique(np.array(out, dtype=np.int64))


def year_of_min(t):
    return (np.asarray(t).astype('datetime64[m]').astype('datetime64[Y]').astype(np.int64) + 1970)


# ---------- bars ----------
def make_bars(m1, kind):
    t = m1['t']
    off = None
    if kind in ('M15', 'H1'):
        w = 15 if kind == 'M15' else 60
        gid = t // w
    else:
        w = 240 if kind == 'H4' else 1440
        off = offset_min(t, 'America/New_York')
        gid = (t + off - 1020) // w
    s = np.flatnonzero(np.r_[True, gid[1:] != gid[:-1]])
    e = np.r_[s[1:], len(t)] - 1
    g = gid[s]
    close_t = (g + 1) * w if off is None else (g + 1) * w + 1020 - off[s]
    b = dict(gid=g, close_t=close_t, n=e - s + 1,
             o=m1['bo'][s], h=np.maximum.reduceat(m1['bh'], s), l=np.minimum.reduceat(m1['bl'], s),
             c=m1['bc'][e], mc=(m1['bc'][e] + m1['ac'][e]) / 2)
    if kind == 'D1':
        ok = b['n'] >= 720
        b = {k: v[ok] for k, v in b.items()}
    return b
