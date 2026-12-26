#!/usr/bin/env python3
"""audit_t01.py - auditor's independent recomputation of T01 (pre-FOMC long EURUSD+GBPUSD+AUDUSD).

Written without importing engine.py, run.py or judge_t01.py and without reading their caches.
Reads the raw CSVs, uses pandas timestamps (not epoch minutes) and its own trade loop.
The locked years were already opened once by the Confirm phase; this audit only re-checks that result.

  python3 audit_t01.py cache PAIR      (raw -> cache_audit/PAIR.pkl, both phases, one pair per call)
  python3 audit_t01.py run             (prints both phases, writes audit_t01_events.csv)
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path('/home/user/fx-royal-road-monitor')
HERE = ROOT / 'research_pdca/events'
CA = HERE / 'cache_audit'
PAIRS = ['EURUSD', 'GBPUSD', 'AUDUSD']
LOCK = pd.Timestamp('2021-01-01')
COLS = ['BidOpen', 'BidHigh', 'BidLow', 'BidClose', 'AskOpen', 'AskHigh', 'AskLow', 'AskClose']


def cache(pair):
    CA.mkdir(exist_ok=True)
    parts = []
    for y in range(2015, 2027):
        d = 'fxcm_m1_old' if y <= 2021 else 'fxcm_m1'
        f = ROOT / 'data/ohlc' / d / f'{pair}_m1_{y}.csv.gz'
        df = pd.read_csv(f)
        df.index = pd.to_datetime(df.pop('DateTime'), format='%m/%d/%Y %H:%M:%S.%f').dt.floor('min')
        parts.append(df[COLS])
        print(pair, y, len(df), flush=True)
    d = pd.concat(parts).sort_index(kind='stable')
    d = d[~d.index.duplicated(keep='first')].dropna()
    raw_cross = (d.AskOpen < d.BidOpen) | (d.AskHigh < d.BidHigh) | (d.AskLow < d.BidLow) | (d.AskClose < d.BidClose)
    for x in ('Open', 'High', 'Low', 'Close'):
        d['Ask' + x] = d[['Ask' + x, 'Bid' + x]].max(axis=1)
    d['crossed'] = raw_cross
    ny = d.index.tz_localize('UTC').tz_convert('America/New_York')
    wd, hr = ny.dayofweek, ny.hour
    shut = ((wd == 4) & (hr >= 17)) | (wd == 5) | ((wd == 6) & (hr < 17))
    d = d[~shut]
    d.to_pickle(CA / f'{pair}.pkl')
    print(pair, 'rows', len(d), 'crossed %.2f%%' % (100 * d.crossed.mean()))


class Px:
    def __init__(self, pair):
        d = pd.read_pickle(CA / f'{pair}.pkl')
        self.d = d
        self.idx = d.index
        mid_h, mid_l = (d.BidHigh + d.AskHigh) / 2, (d.BidLow + d.AskLow) / 2
        day = d.index.normalize()
        g = pd.DataFrame({'h': mid_h.groupby(day).max(), 'l': mid_l.groupby(day).min(), 'n': mid_h.groupby(day).size()})
        g = g[(g.n >= 720) & (g.index.dayofweek < 5)]
        self.rng = g.h - g.l

    def bar(self, ts):
        i = self.idx.searchsorted(ts, 'left')
        if i >= len(self.idx) or (self.idx[i] - ts) > pd.Timedelta(minutes=5):
            return None
        return i

    def atr(self, entry_date, need=20):
        r = self.rng[(self.rng.index < entry_date) & (self.rng.index >= entry_date - pd.Timedelta(days=45))]
        return (float(r.iloc[-20:].mean()), len(r)) if len(r) >= need else (None, len(r))


def load_calendar():
    e = pd.read_csv(HERE / 'events.csv')
    e['ts'] = pd.to_datetime(e.ts_utc, errors='coerce')
    timed = e[e.ts.notna()]
    busy = set(timed.ts.dt.normalize()) | set(pd.to_datetime(e[e.ts.isna()].date_local))
    stress = [(r.ts, r.ts + pd.Timedelta(minutes=35 if r.type == 'BOJ' else 5)) for r in timed.itertuples()]
    f = timed[(timed.type == 'FOMC') & (timed.unscheduled == 0) & ~timed.confidence.isin(['date_only', 'unverified'])]
    return sorted(f.ts), busy, stress


def stressed(ts, stress):
    return any(a <= ts <= b for a, b in stress)


def one(px, T, stress, need=20):
    """long one pair. returns (L1, L2, L3, stopdist, how, nstress, crossed) or a skip reason string"""
    t_in, t_out = T - pd.Timedelta(hours=24), T - pd.Timedelta(minutes=15)
    a, _ = px.atr(t_in.normalize(), need)
    if a is None:
        return 'no_atr'
    i, j = px.bar(t_in), px.bar(t_out)
    if i is None or j is None or j <= i:
        return 'no_data'
    d = px.d
    entry = d.AskOpen.values[i]
    stop = entry - a
    lows = d.BidLow.values[i:j]
    hit = np.nonzero(lows <= stop)[0]
    if len(hit):
        k = i + hit[0]
        st = stressed(px.idx[k], stress)
        px_out = min(stop, d.BidOpen.values[k])
        if st:
            px_out = min(px_out, d.BidClose.values[k])
        how = 'stop'
    else:
        k, px_out, how = j, d.BidOpen.values[j], 'time'
    ns = int(stressed(px.idx[i], stress)) + int(stressed(px.idx[k], stress))
    g = (px_out - entry) / 1e-4
    return (g - 0.3 - ns, g - 0.3 - 2 * ns, g - 1.3 - ns, a / 1e-4, how, ns,
            int(d.crossed.values[i]) + int(d.crossed.values[k]), (d.AskOpen.values[i] - d.BidOpen.values[i]) / 1e-4)


def event(P, T, stress, need=20):
    res = {}
    for p in PAIRS:
        r = one(P[p], T, stress, need)
        if isinstance(r, str):
            return r
        res[p] = r
    return res


def placebo_times(T, busy, lo, hi):
    loc = T.tz_localize('UTC').tz_convert('America/New_York').tz_localize(None)
    out = []
    for k in (-28, -21, -14, -7, 7, 14, 21, 28):
        q = (loc + pd.Timedelta(days=k)).tz_localize('America/New_York').tz_convert('UTC').tz_localize(None)
        dd = q.normalize()
        if q - pd.Timedelta(hours=24) < lo or q >= hi or dd in busy or (dd - pd.Timedelta(days=1)) in busy:
            continue
        out.append(q)
    return out


def be(x):
    w, l = x[x > 0], -x[x <= 0]
    return 100 * l.mean() / (w.mean() + l.mean()) if len(w) and len(l) else np.nan


def tt(x):
    x = np.asarray(x, float)
    t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
    return t, stats.t.sf(t, len(x) - 1)


def phase(P, name, events, busy, stress, lo, hi, need=20, quiet=False):
    rows, skips, allpl = [], [], {}
    for T in events:
        r = event(P, T, stress, need)
        if isinstance(r, str):
            skips.append((T.strftime('%Y-%m-%d'), r))
            continue
        pv = []
        for q in placebo_times(T, busy, lo, hi - pd.Timedelta(days=3)):
            z = event(P, q, stress)
            if not isinstance(z, str):
                pv.append(np.mean([z[p][0] for p in PAIRS]))
                allpl[q] = pv[-1]
        row = dict(phase=name, date=T.strftime('%Y-%m-%d'), year=T.year,
                   L1=np.mean([r[p][0] for p in PAIRS]), L2=np.mean([r[p][1] for p in PAIRS]),
                   L3=np.mean([r[p][2] for p in PAIRS]), stop=np.mean([r[p][3] for p in PAIRS]),
                   nstop=sum(r[p][4] == 'stop' for p in PAIRS), stress=sum(r[p][5] for p in PAIRS),
                   crossed=sum(r[p][6] for p in PAIRS), spread=np.mean([r[p][7] for p in PAIRS]),
                   placebo=np.mean(pv) if pv else np.nan, npl=len(pv))
        for p in PAIRS:
            row[p] = r[p][0]
        rows.append(row)
    df = pd.DataFrame(rows)
    if quiet:
        return df, skips
    x = df.L1.values
    print(f'--- {name}: events {len(events)}, traded {len(df)}, skipped {skips}')
    for c in ('L1', 'L2', 'L3'):
        v = df[c].values
        print(f'{c}: win {100 * (v > 0).mean():.1f}% break-even {be(v):.1f}% mean {v.mean():+.2f} median {np.median(v):+.2f}')
    t, p = tt(x)
    ok = df.placebo.notna().values
    diff = x[ok] - df.placebo.values[ok]
    dt, dp = tt(diff)
    print(f't {t:.2f} p {p:.4f}; placebo mean {df.placebo.mean():+.2f} diff {diff.mean():+.2f} t {dt:.2f} p {dp:.4f}')
    u = np.array(list(allpl.values()))
    w = stats.ttest_ind(x, u, equal_var=False, alternative='greater')
    print(f'distinct placebo days {len(u)} mean {u.mean():+.2f} win {100 * (u > 0).mean():.1f}%; Welch t {w.statistic:.2f} p {w.pvalue:.4f}')
    ym = df.groupby('year').L1.agg(['size', 'mean', lambda s: 100 * (s > 0).mean()])
    print('by year:', '; '.join(f'{y}: n{int(r.iloc[0])} {r.iloc[1]:+.2f} win{r.iloc[2]:.0f}%' for y, r in ym.iterrows()))
    print('years positive', int((ym['mean'] > 0).sum()), 'of', len(ym))
    c = np.r_[0, np.cumsum(x)]
    print(f'total {x.sum():.0f} maxDD {(np.maximum.accumulate(c) - c).max():.0f}; worst L2 {df.L2.min():.1f}; mean stop {df.stop.mean():.0f}; '
          f'stop-outs {df.nstop.sum()}; beyond -(stop+10): {int((df.L2 < -(df.stop + 10)).sum())}; stress fills {df.stress.sum()}; crossed fills {df.crossed.sum()}')
    print('per pair:', ', '.join(f'{p} {df[p].mean():+.2f} win {100 * (df[p] > 0).mean():.1f}% BE {be(df[p].values):.1f}% worst {df[p].min():.1f}' for p in PAIRS))
    print(f'sign test p {stats.binomtest(int((x > 0).sum()), len(x), 0.5, alternative="greater").pvalue:.4f} ({int((x > 0).sum())}/{len(x)}); '
          f'without best 3 {np.sort(x)[:-3].mean():+.2f}; wins below 0.05 pip: {int(((x > 0) & (x < 0.05)).sum())}; spread median {df.spread.median():.2f}')
    return df, skips


def run():
    P = {p: Px(p) for p in PAIRS}
    fomc, busy, stress = load_calendar()
    end = min(P[p].idx[-1] for p in PAIRS)
    disc = [T for T in fomc if T < LOCK]
    lock = [T for T in fomc if T >= LOCK]
    d1, _ = phase(P, 'discovery', disc, busy, stress, pd.Timestamp('2015-01-01'), LOCK)
    d2, sk = phase(P, 'locked', lock, busy, stress, LOCK, end)
    pd.concat([d1, d2]).round(4).to_csv(HERE / 'audit_t01_events.csv', index=False)
    # compare with the judge's per-event files
    for name, d in (('discovery', d1), ('locked', d2)):
        j = pd.read_csv(HERE / f'judge_t01_{name}_events.csv')
        m = d.merge(j[['date', 'x1', 'x2', 'x3', 'placebo']], on='date', how='outer', indicator=True)
        both = m[m._merge == 'both']
        print(f'compare {name}: audit {len(d)} judge {len(j)} common {len(both)}; max |L1 diff| {np.abs(both.L1 - both.x1).max():.4f}; '
              f'max |L3 diff| {np.abs(both.L3 - both.x3).max():.4f}; max |placebo diff| {np.abs(both.placebo_x - both.placebo_y).max():.4f}')
    # display only: what the skipped locked events would have shown with a shorter ATR window (NOT the registered rule)
    print('--- display only (not the registered rule): skipped locked events with ATR from >= 10 prior days')
    for T in lock:
        if T.strftime('%Y-%m-%d') in [s[0] for s in sk]:
            r = event(P, T, stress, need=10)
            n_days = P['EURUSD'].atr((T - pd.Timedelta(hours=24)).normalize(), 1)[1]
            print(T.strftime('%Y-%m-%d'), 'ATR days', n_days, r if isinstance(r, str) else 'L1 %+.1f' % np.mean([r[p][0] for p in PAIRS]))
    print('data end', end)


if __name__ == '__main__':
    if sys.argv[1] == 'cache':
        cache(sys.argv[2])
    else:
        run()
