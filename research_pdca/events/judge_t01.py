#!/usr/bin/env python3
"""judge_t01.py - self-contained T01 (pre-FOMC, long EURUSD+GBPUSD+AUDUSD) runner, written by the judge.

Independent of engine.py / run.py (imports neither). It is the FROZEN code for the locked test:
the same file runs both phases, and the locked phase refuses to start unless
  (a) the flag --confirm-open-locked is given, and
  (b) PREREG.md in this folder contains the sha256 of this very file.

usage:
  python3 judge_t01.py cache PAIR [discovery|locked]   build one cached pair (about a minute)
  python3 judge_t01.py run discovery                   2015-2020
  python3 judge_t01.py run locked --confirm-open-locked    2021 onward, ONE run, Confirm phase only
"""
import sys
import hashlib
from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path('/home/user/fx-royal-road-monitor')
HERE = ROOT / 'research_pdca/events'
CACHE = HERE / 'cache_judge'
PAIRS = ['EURUSD', 'GBPUSD', 'AUDUSD']       # all long = short USD
PRIMARY = 'EURUSD'
PIP = 0.0001
NY = ZoneInfo('America/New_York')
UTC = timezone.utc
EVENTS_SHA = '63e6ea10729855a59d4cbf7d4008a4ca828b69ac29fcb0f6b6cfb3b2f5146c83'
SEED = 20261223
LOCK_MIN = int(pd.Timestamp('2021-01-01').value // 60_000_000_000)   # epoch minute
WARMUP_MIN = int(pd.Timestamp('2020-11-01').value // 60_000_000_000)  # ATR warm-up for the locked phase (no trade before LOCK)
START_MIN = int(pd.Timestamp('2015-01-01').value // 60_000_000_000)
RAW = ['BidOpen', 'BidHigh', 'BidLow', 'BidClose', 'AskOpen', 'AskHigh', 'AskLow', 'AskClose']
# rule parameters (DESIGN.md T01)
ENTRY_BEFORE = 1440      # minutes before T
EXIT_BEFORE = 15
STOP_ATR = 1.0
BAR_TOL = 5              # a fill needs a bar within 5 minutes
SLIP_RT = 0.3            # pips round trip, every trade
L3_EXTRA = 1.0
SWAP_ALLOWANCE = 1.5     # pips per event, report only (not measured)
DISCOVERY_MEAN_L1 = 12.65
BH_P_MAX = 0.10 / 15     # rank-1 Benjamini-Hochberg threshold over the 15 designed tests


def mins(ts):
    return int(pd.Timestamp(ts).value // 60_000_000_000)


def to_dt(m):
    return datetime.fromtimestamp(int(m) * 60, UTC)


# ------------------------------------------------------------------ lock
def guard(phase, argv):
    assert phase in ('discovery', 'locked')
    if phase == 'discovery':
        return
    if '--confirm-open-locked' not in argv:
        raise SystemExit('LOCKED: 2021 onward stays closed (flag missing)')
    pre = HERE / 'PREREG.md'
    me = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if not pre.exists() or me not in pre.read_text():
        raise SystemExit('LOCKED: PREREG.md does not carry the sha256 of this file (%s)' % me)
    done = HERE / 'judge_t01_locked.txt'
    if 'run' in argv and done.exists():
        raise SystemExit('LOCKED: the one locked run was already made (%s exists)' % done.name)


def files(pair, phase):
    old, new = ROOT / 'data/ohlc/fxcm_m1_old', ROOT / 'data/ohlc/fxcm_m1'
    if phase == 'discovery':
        return [old / f'{pair}_m1_{y}.csv.gz' for y in range(2015, 2021)]
    return [old / f'{pair}_m1_2020.csv.gz', old / f'{pair}_m1_2021.csv.gz'] + \
           [new / f'{pair}_m1_{y}.csv.gz' for y in range(2022, 2027)]


def build_cache(pair, phase, argv):
    guard(phase, argv)
    assert pair in PAIRS
    fr = []
    for f in files(pair, phase):
        if phase == 'discovery':
            assert int(f.name[-11:-7]) <= 2020 and 'fxcm_m1_old' in str(f)
        df = pd.read_csv(f)
        df['m'] = pd.to_datetime(df['DateTime'], format='%m/%d/%Y %H:%M:%S.%f').values.astype('datetime64[m]').astype(np.int64)
        df = df[['m'] + RAW]
        if phase == 'discovery':
            assert df.m.max() < LOCK_MIN, 'lock'
        else:
            df = df[df.m >= WARMUP_MIN]
        fr.append(df)
    d = pd.concat(fr, ignore_index=True).sort_values('m', kind='stable').drop_duplicates('m', keep='first')
    d = d[np.isfinite(d[RAW].to_numpy()).all(1)]
    crossed = ((d.AskOpen < d.BidOpen) | (d.AskHigh < d.BidHigh) | (d.AskLow < d.BidLow) | (d.AskClose < d.BidClose)).to_numpy()
    for b, a in zip(RAW[:4], RAW[4:]):
        d[a] = np.maximum(d[a], d[b])
    ok = np.ones(len(d), bool)
    for s in ('Bid', 'Ask'):
        o, h, l, c = (d[s + x].to_numpy() for x in ('Open', 'High', 'Low', 'Close'))
        ok &= (h >= np.maximum(o, c) - 1e-9) & (l <= np.minimum(o, c) + 1e-9) & (l > 0)
    d, crossed = d[ok], crossed[ok]
    loc = pd.DatetimeIndex(d.m.to_numpy().astype('datetime64[m]')).tz_localize('UTC').tz_convert('America/New_York')
    wd, hr = loc.dayofweek.to_numpy(), loc.hour.to_numpy()
    closed = ((wd == 4) & (hr >= 17)) | (wd == 5) | ((wd == 6) & (hr < 17))
    d, crossed = d[~closed], crossed[~closed]
    if phase == 'discovery':
        assert d.m.max() < LOCK_MIN, 'lock'
    CACHE.mkdir(exist_ok=True)
    np.savez(CACHE / f'{phase}_{pair}.npz', t=d.m.to_numpy(np.int64), v=d[RAW].to_numpy(np.float64), crossed=crossed)
    print(pair, phase, 'rows', len(d), 'crossed %.2f%%' % (100 * crossed.mean()), 'dropped inconsistent', int((~ok).sum()),
          'weekend', int(closed.sum()), flush=True)


class Bars:
    def __init__(self, pair, phase):
        z = np.load(CACHE / f'{phase}_{pair}.npz')
        self.t, v, self.crossed = z['t'], z['v'], z['crossed']
        if phase == 'discovery':
            assert self.t.max() < LOCK_MIN, 'lock'
        self.bo, self.bh, self.bl, self.bc, self.ao, self.ah, self.al, self.ac = (v[:, k] for k in range(8))
        day = self.t // 1440
        g = pd.DataFrame(dict(day=day, hi=(self.bh + self.ah) / 2, lo=(self.bl + self.al) / 2)).groupby('day')
        tab = pd.DataFrame(dict(n=g.size(), rng=g.hi.max() - g.lo.min()))
        tab = tab[(tab.n >= 720) & (((tab.index.to_numpy() + 3) % 7) < 5)]     # full UTC weekdays only
        self.dday, self.drng = tab.index.to_numpy(), tab.rng.to_numpy()

    def first(self, m):
        """index of the first bar at or after minute m, or None if it is more than BAR_TOL minutes away"""
        i = int(np.searchsorted(self.t, m, 'left'))
        if i >= len(self.t) or self.t[i] - m > BAR_TOL:
            return None
        return i

    def atr20(self, day):
        """mean daily mid range of the last 20 full UTC weekdays strictly before `day`, within 45 days"""
        k = (self.dday < day) & (self.dday >= day - 45)
        r = self.drng[k]
        return float(r[-20:].mean()) if len(r) >= 20 else None


# ------------------------------------------------------------------ calendar
class Calendar:
    def __init__(self):
        assert hashlib.sha256((HERE / 'events.csv').read_bytes()).hexdigest() == EVENTS_SHA, 'events.csv changed'
        e = pd.read_csv(HERE / 'events.csv')
        timed = e[e.ts_utc.notna() & (e.ts_utc.astype(str).str.strip() != '')].copy()
        timed['m'] = [mins(x) for x in timed.ts_utc]
        self.busy = set(int(x) // 1440 for x in timed.m) | \
            set(int(pd.Timestamp(x).value // 86_400_000_000_000) for x in e[~e.index.isin(timed.index)].date_local)
        self.stress = sorted((int(r.m), int(r.m) + (35 if r.type == 'BOJ' else 5)) for r in timed.itertuples())
        f = timed[(timed.type == 'FOMC') & (timed.unscheduled == 0) & (~timed.confidence.isin(['date_only', 'unverified']))]
        self.fomc = sorted(int(x) for x in f.m)
        for T in self.fomc:   # every used FOMC time is 14:00 New York
            assert to_dt(T).astimezone(NY).strftime('%H:%M') == '14:00', to_dt(T)

    def in_stress(self, m):
        return any(a <= m <= b for a, b in self.stress)

    def placebo_times(self, T, lo, hi):
        """same New York weekday and clock time, 1-4 weeks either side, no calendar row that UTC date or the one before"""
        loc = to_dt(T).astimezone(NY)
        out = []
        for k in (-28, -21, -14, -7, 7, 14, 21, 28):
            x = loc.replace(tzinfo=None) + timedelta(days=k)
            P = int(datetime(x.year, x.month, x.day, x.hour, x.minute, tzinfo=NY).timestamp()) // 60
            d = P // 1440
            if P - ENTRY_BEFORE < lo or P >= hi or d in self.busy or (d - 1) in self.busy:
                continue
            out.append(P)
        return out


# ------------------------------------------------------------------ one trade
def trade(b, cal, side, T, atr, delay=0, target=False):
    """side +1 long / -1 short. Returns dict or None (no bar)."""
    i = b.first(T - ENTRY_BEFORE + delay)
    j = b.first(T - EXIT_BEFORE)
    if i is None or j is None or j <= i:
        return None
    price = b.ao[i] if side > 0 else b.bo[i]
    dist = STOP_ATR * atr
    stop = price - side * dist
    tgt = price + side * dist / 2
    how, k, px = 'time', j, (b.bo[j] if side > 0 else b.ao[j])
    for q in range(i, j):
        s_hit = b.bl[q] <= stop if side > 0 else b.ah[q] >= stop
        t_hit = target and (b.bh[q] >= tgt if side > 0 else b.al[q] <= tgt)
        if s_hit:                               # stop wins the same minute
            st = cal.in_stress(int(b.t[q]))
            if side > 0:
                px = min(stop, b.bo[q], b.bc[q]) if st else min(stop, b.bo[q])
            else:
                px = max(stop, b.ao[q], b.ac[q]) if st else max(stop, b.ao[q])
            how, k = 'stop', q
            break
        if t_hit:
            how, k, px = 'target', q, tgt
            break
    nstress = int(cal.in_stress(int(b.t[i]))) + int(cal.in_stress(int(b.t[k])))
    gross = side * (px - price) / PIP
    return dict(gross=gross, stress=nstress, how=how, spread=(b.ao[i] - b.bo[i]) / PIP, stopdist=dist / PIP,
                t_in=int(b.t[i]), t_out=int(b.t[k]), crossed=int(b.crossed[i]) + int(b.crossed[k]),
                L1=gross - SLIP_RT - 1.0 * nstress, L2=gross - SLIP_RT - 2.0 * nstress,
                L3=gross - SLIP_RT - 1.0 * nstress - L3_EXTRA)


def basket(data, cal, T, side=1, delay=0, target=False):
    """One event (or placebo day). None if any pair cannot trade."""
    day = (T - ENTRY_BEFORE) // 1440          # ATR uses only UTC days completed before the entry date
    out = {}
    for p in PAIRS:
        a = data[p].atr20(day)
        if a is None:
            return 'no_atr'
        tr = trade(data[p], cal, side, T, a, delay, target)
        if tr is None:
            return 'no_data'
        out[p] = tr
    return out


def ev_mean(res, key):
    return float(np.mean([res[p][key] for p in PAIRS]))


# ------------------------------------------------------------------ statistics
def tstat(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return np.nan, np.nan
    t = x.mean() / (x.std(ddof=1) / np.sqrt(n))
    return float(t), float(stats.t.sf(t, n - 1))


def wl(x):
    x = np.asarray(x, float)
    w, l = x[x > 0], -x[x <= 0]
    mw, ml = (w.mean() if len(w) else 0.0), (l.mean() if len(l) else 0.0)
    be = 100 * ml / (mw + ml) if mw + ml > 0 else np.nan
    return 'win %.1f%% (break-even %.1f%%) mean %+.2f median %+.2f' % (100 * len(w) / len(x), be, x.mean(), np.median(x))


def maxdd(x):
    c = np.r_[0, np.cumsum(x)]
    return float((np.maximum.accumulate(c) - c).max())


def run(phase, argv):
    guard(phase, argv)
    cal = Calendar()
    data = {p: Bars(p, phase) for p in PAIRS}
    end = min(int(b.t[-1]) for b in data.values())
    lo, hi = (START_MIN, LOCK_MIN) if phase == 'discovery' else (LOCK_MIN, end)
    events = [T for T in cal.fomc if (T < LOCK_MIN if phase == 'discovery' else T >= LOCK_MIN)]
    rows, skip, pl_all = [], {}, {}
    for T in events:
        if phase == 'locked':
            assert T - ENTRY_BEFORE >= LOCK_MIN
        r = basket(data, cal, T)
        if isinstance(r, str):
            skip[r] = skip.get(r, 0) + 1
            continue
        short = basket(data, cal, T, side=-1)
        late = basket(data, cal, T, delay=5)
        v70 = basket(data, cal, T, target=True)
        assert not isinstance(short, str) and not isinstance(v70, str)
        pv = []
        for P in cal.placebo_times(T, lo, hi - 3 * 1440):
            q = basket(data, cal, P)
            if not isinstance(q, str):
                pv.append(ev_mean(q, 'L1'))
                pl_all[P] = pv[-1]
        rows.append(dict(
            date=to_dt(T).strftime('%Y-%m-%d'), year=to_dt(T).year, T=T,
            t_in=min(r[p]['t_in'] for p in PAIRS), t_end=T - EXIT_BEFORE,
            x1=ev_mean(r, 'L1'), x2=ev_mean(r, 'L2'), x3=ev_mean(r, 'L3'),
            v1=ev_mean(v70, 'L1'), short1=ev_mean(short, 'L1'),
            late1=np.nan if isinstance(late, str) else ev_mean(late, 'L1'),
            prim=r[PRIMARY]['L1'], placebo=np.mean(pv) if pv else np.nan, n_placebo=len(pv),
            stopdist=ev_mean(r, 'stopdist'), spread=ev_mean(r, 'spread'), nstop=sum(r[p]['how'] == 'stop' for p in PAIRS),
            stress=sum(r[p]['stress'] for p in PAIRS), crossed=sum(r[p]['crossed'] for p in PAIRS),
            worst_pair2=min(r[p]['L2'] for p in PAIRS), **{p: r[p]['L1'] for p in PAIRS}))
    df = pd.DataFrame(rows).sort_values('T').reset_index(drop=True)
    n = len(df)
    # one event = one cluster: check that no two windows overlap or share a UTC entry date
    assert (df.t_in.values[1:] > df.t_end.values[:-1]).all() and df.t_in.floordiv(1440).is_unique
    x = df.x1.values
    t, p = tstat(x)
    ok = df.placebo.notna().values
    diff = x[ok] - df.placebo.values[ok]
    dt_, dp = tstat(diff)
    rng = np.random.default_rng(SEED)
    pick = rng.integers(0, 2, (2000, n)).astype(bool)
    sim = np.where(pick, df.x1.values, df.short1.values).mean(1)
    p_coin = float((sim >= x.mean() - 1e-12).mean())
    years = sorted(df.year.unique())
    ym = {y: df.x1[df.year == y].mean() for y in years}
    ysum = {y: df.x1[df.year == y].sum() for y in years}
    best = max(ysum, key=ysum.get)
    wo_year = df.x1[df.year != best].mean()
    wo3 = np.sort(x)[:-3].mean()
    viol = int((df.x2 < -(df.stopdist + 10)).sum())
    dd, tot = maxdd(x), x.sum()
    late_mean = df.late1.mean()
    L = []
    A = L.append
    A('T01 %s phase. code sha256 %s' % (phase, hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    A('data end %s. FOMC events in phase %d, traded %d, skipped %s' % (to_dt(end), len(events), n, skip))
    A('L1  ' + wl(df.x1))
    A('L2  ' + wl(df.x2))
    A('L3  ' + wl(df.x3))
    A('V70 ' + wl(df.v1) + '   (display only, never gated)')
    A('L3 minus %.1f pips swap allowance (not measured, report only): mean %+.2f' % (SWAP_ALLOWANCE, df.x3.mean() - SWAP_ALLOWANCE))
    A('t %.2f (one-sided p %.4f); placebo mean %+.2f, placebo difference %+.2f, t %.2f, p %.4f (n %d, %d events without placebo)'
      % (t, p, df.placebo[ok].mean(), diff.mean(), dt_, dp, ok.sum(), (~ok).sum()))
    A('coin flip p %.4f (mean of flips %+.2f)' % (p_coin, sim.mean()))
    A('primary EURUSD L1 %+.2f; per pair L1: %s' % (df.prim.mean(), ', '.join('%s %+.2f' % (q, df[q].mean()) for q in PAIRS)))
    A('entry +5 min L1 %+.2f (n %d)' % (late_mean, df.late1.notna().sum()))
    A('by year (n, win, mean L1): ' + '; '.join('%d: %d %.0f%% %+.1f' % (y, (df.year == y).sum(), 100 * (df.x1[df.year == y] > 0).mean(), ym[y]) for y in years))
    A('years positive %d of %d; without best year (%d) %+.2f; without best 3 events %+.2f' % (sum(v > 0 for v in ym.values()), len(years), best, wo_year, wo3))
    A('worst event L2 %.1f; worst pair trade L2 %.1f; mean stop %.0f pips; pair stop-outs %d; events beyond -(stop+10): %d'
      % (df.x2.min(), df.worst_pair2.min(), df.stopdist.mean(), df.nstop.sum(), viol))
    A('max drawdown L1 %.0f, total L1 %.0f' % (dd, tot))
    A('entry spread pips median %.2f mean %.2f max %.2f; fills in a stress window %d; fills on a bar with crossed raw quotes %d'
      % (df.spread.median(), df.spread.mean(), df.spread.max(), df.stress.sum(), df.crossed.sum()))
    # descriptive robustness, not part of any gate
    u = np.array(list(pl_all.values()))
    wt = stats.ttest_ind(x, u, equal_var=False, alternative='greater')
    w = np.clip(x, np.percentile(x, 5), np.percentile(x, 95))
    A('descriptive: sign test p %.4f (%d wins of %d); 5%%-winsorised mean %+.2f t %.2f; events vs %d distinct placebo days (mean %+.2f): Welch t %.2f p %.4f'
      % (stats.binomtest(int((x > 0).sum()), n, 0.5, alternative='greater').pvalue, (x > 0).sum(), n, w.mean(), tstat(w)[0],
         len(u), u.mean(), wt.statistic, wt.pvalue))
    A('')
    if phase == 'discovery':
        c = [('1 events >= 40 (and clusters >= 30)', n >= 40),
             ('2 mean > 0 at L1, L2, L3 and on EURUSD alone', x.mean() > 0 and df.x2.mean() > 0 and df.x3.mean() > 0 and df.prim.mean() > 0),
             ('3 max(placebo-difference p, coin p) <= 0.10/15 and placebo-difference t >= 2.0', max(dp, p_coin) <= BH_P_MAX and dt_ >= 2.0),
             ('4 positive in >= 4 of 6 years, without best year > 0, without best 3 events > 0', sum(v > 0 for v in ym.values()) >= 4 and wo_year > 0 and wo3 > 0),
             ('5 placebo difference > 0 with t >= 1.65, coin p <= 0.05', diff.mean() > 0 and dt_ >= 1.65 and p_coin <= 0.05),
             ('6 no event worse than -(stop+10) at L2, drawdown <= total', viol == 0 and dd <= tot),
             ('7 entry 5 min later still > 0', late_mean > 0)]
    else:
        need = max(1.0, DISCOVERY_MEAN_L1 / 3)
        ypos = sum(ym.get(y, -1) > 0 for y in range(2021, 2027))
        c = [('1 traded events >= 40', n >= 40),
             ('2 mean > 0 at L1, L2 and L3', x.mean() > 0 and df.x2.mean() > 0 and df.x3.mean() > 0),
             ('3 mean L1 >= %.2f pips' % need, x.mean() >= need),
             ('4 placebo-difference one-sided p <= 0.05 (Holm, one carried rule)', dp <= 0.05),
             ('5 placebo difference > 0 with t >= 1.65', diff.mean() > 0 and dt_ >= 1.65),
             ('6 mean L1 positive in >= 4 of the 6 calendar years 2021-2026', ypos >= 4),
             ('7 no event worse than -(stop+10) at L2, drawdown <= total', viol == 0 and dd <= tot)]
    for name, good in c:
        A('%-4s %s' % ('ok' if good else 'FAIL', name))
    verdict = 'PASS' if all(g for _, g in c) else 'FAIL'
    if phase == 'locked' and n < 40:
        verdict = 'INSUFFICIENT'
    A('VERDICT %s: %s' % (phase, verdict))
    win = 100 * (x > 0).mean()
    A('"70%% win rate" label allowed in this phase: %s' % ('no (win %.1f%% < 70)' % win if win < 70 else 'check win minus break-even >= 5 points'))
    txt = '\n'.join(L)
    print(txt)
    (HERE / f'judge_t01_{phase}.txt').write_text(txt + '\n')
    df.round(3).to_csv(HERE / f'judge_t01_{phase}_events.csv', index=False)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['cache']:
        build_cache(a[1], a[2] if len(a) > 2 and not a[2].startswith('--') else 'discovery', a)
    elif a[:1] == ['run'] and len(a) > 1:
        run(a[1], a)
    else:
        raise SystemExit(__doc__)
