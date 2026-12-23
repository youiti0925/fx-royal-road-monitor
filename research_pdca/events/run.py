"""All 15 tests, statistics, gate and report. usage: python run.py [real|synth_plant|synth_null]"""
import sys, hashlib
import numpy as np
import pandas as pd
from scipy import stats
import engine as E


def month_end(d):
    x = pd.Timestamp(E.datestr(d))
    last = x + pd.offsets.BMonthEnd(0)
    return x >= last - pd.offsets.BDay(1) and x <= last


def cluster_ids(start, end, entry):
    order = np.argsort(entry, kind='stable')
    n = len(entry)
    par = list(range(n))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    by_start = np.argsort(start, kind='stable')
    cur_end, cur = None, None
    for i in by_start:
        if cur_end is not None and start[i] <= cur_end:
            par[find(i)] = find(cur)
            cur_end = max(cur_end, end[i])
        else:
            cur, cur_end = i, end[i]
    seen = {}
    for i in order:
        d = entry[i] // E.DAY
        if d in seen:
            par[find(i)] = find(seen[d])
        else:
            seen[d] = i
    return np.array([find(i) for i in range(n)])


def clustered(x, g):
    """mean, t, one-sided p, clusters."""
    x = np.asarray(x, float)
    n = len(x)
    if n == 0:
        return np.nan, np.nan, np.nan, 0
    m = x.mean()
    u, inv = np.unique(g, return_inverse=True)
    G = len(u)
    if G < 2:
        return m, np.nan, np.nan, G
    S = np.bincount(inv, weights=x - m)
    se = np.sqrt(G / (G - 1) * np.sum(S ** 2)) / n
    t = m / se if se > 0 else np.nan
    return m, t, float(stats.t.sf(t, G - 1)), G


def summ(x):
    x = np.asarray(x, float)
    if len(x) == 0:
        return dict(win=np.nan, be=np.nan, mean=np.nan, median=np.nan)
    w, l = x[x > 0], -x[x <= 0]
    mw, ml = (w.mean() if len(w) else 0.0), (l.mean() if len(l) else 0.0)
    return dict(win=100 * len(w) / len(x), be=100 * ml / (mw + ml) if mw + ml > 0 else np.nan,
                mean=x.mean(), median=float(np.median(x)))


def max_dd(x):
    c = np.r_[0, np.cumsum(x)]
    return float((np.maximum.accumulate(c) - c).max())


def fmt_s(s):
    return 'win %.1f%% (BE %.1f%%) mean %+.2f med %+.2f' % (s['win'], s['be'], s['mean'], s['median'])


def run_test(data, cal, test):
    rows, skips = [], {}
    evs = [e for e in cal.events if e['type'] in E.TESTS[test]]
    for ev in evs:
        st, res = E.run_event(data, cal, test, ev)
        if st != 'trade':
            skips[st] = skips.get(st, 0) + 1
            continue
        trs = res['trades']
        t_in = min(t['t_in'] for t in trs)
        t_out = max(t['t_exit_bar'] for t in trs)
        pv, npl = [], 0
        for pe in cal.placebos(ev, test):
            npl += 1
            s2, r2 = E.run_event(data, cal, test, pe, full=False)
            if s2 == 'trade':
                pv.append(E.value(r2['trades'], 1))
        prim = E.primary_of(test, ev['type'])
        ptr = [t for t in trs if t['pair'] == prim]
        r = dict(test=test, type=ev['type'], T=ev['T'], date=E.datestr(ev['T'] // E.DAY),
                 year=E.year_of(ev['T']), t_in=t_in, t_out=t_out, start=min(res['start'], t_in),
                 ntr=len(trs), x1=E.value(trs, 1), x2=E.value(trs, 2), x3=E.value(trs, 3),
                 v1=E.value(res['v70'], 1), v2=E.value(res['v70'], 2),
                 plus=E.value(res['plus'], 1), minus=E.value(res['minus'], 1),
                 late=E.value(res['late'], 1) if res['late'] else np.nan,
                 prim=E.value(ptr, 1) if ptr else np.nan,
                 placebo=np.mean(pv) if pv else np.nan, n_placebo_days=npl, n_placebo_trades=len(pv),
                 stopdist=np.mean([t['stopdist'] for t in trs]),
                 spread=np.mean([t['spread'] for t in trs]),
                 spread_max=max(t['spread'] for t in trs),
                 worst_trade=min(E.net(t, 2) for t in trs),
                 nstop=sum(t['how'] == 'stop' for t in trs),
                 month_end=month_end(ev['T'] // E.DAY))
        r['other'] = any(o['T'] is not None and o['type'] != ev['type'] and r['start'] <= o['T'] <= t_out
                         for o in cal.rows)
        r['sides'] = ' '.join('%s%s' % ('+' if t['side'] > 0 else '-', t['pair']) for t in trs)
        rows.append(r)
    return pd.DataFrame(rows), skips, len(evs)


def analyse(test, df, skips, nev):
    out = dict(test=test, events_available=nev, skips=skips, events=len(df))
    if len(df) == 0:
        out.update(clusters=0, p_test=1.0, insufficient=True)
        return out
    df = df.sort_values('t_in', kind='stable').reset_index(drop=True)
    g = cluster_ids(df.start.values, df.t_out.values, df.t_in.values)
    x = df.x1.values
    m, t, p, G = clustered(x, g)
    ok = df.placebo.notna().values
    diff = df.x1.values[ok] - df.placebo.values[ok]
    dm, dt, dp, dG = clustered(diff, g[ok])
    rng = np.random.default_rng(E.SEED)
    pick = rng.integers(0, 2, (2000, len(df))).astype(bool)
    sim = np.where(pick, df.plus.values, df.minus.values).mean(1)
    p_coin = float((sim >= m - 1e-12).mean())
    gate_t, gate_p = (dt, dp) if test in E.FIXED else (t, p)
    yr = {y: df.x1[df.year == y] for y in range(2015, 2021)}
    ysum = {y: v.sum() for y, v in yr.items() if len(v)}
    best_year = max(ysum, key=ysum.get)
    wo_year = df.x1[df.year != best_year].mean()
    wo3 = np.sort(x)[:-3].mean() if len(x) > 3 else np.nan
    viol = df.x2 + (df.stopdist + 10)
    insufficient = len(df) < 40 or G < 30
    out.update(
        clusters=G, trades=int(df.ntr.sum()), L1=summ(df.x1), L2=summ(df.x2), L3=summ(df.x3),
        V70_L1=summ(df.v1), V70_L2=summ(df.v2), t=t, p_t=p, t_L2=clustered(df.x2.values, g)[1],
        placebo_diff=dm, placebo_t=dt, placebo_p=dp, placebo_n=int(ok.sum()), placebo_dropped=int((~ok).sum()),
        placebo_mean=df.placebo[ok].mean(), p_coin=p_coin, coin_mean=float(sim.mean()),
        p_test=1.0 if insufficient else float(max(gate_p, p_coin)), gate_t=gate_t,
        primary_mean=df.prim.mean(), late_mean=df.late.mean(), late_n=int(df.late.notna().sum()),
        by_year={y: (len(v), 100 * (v > 0).mean() if len(v) else np.nan, v.mean() if len(v) else np.nan,
                     df.x2[df.year == y].mean() if len(v) else np.nan) for y, v in yr.items()},
        years_pos=int(sum(len(v) > 0 and v.mean() > 0 for v in yr.values())),
        best_year=best_year, wo_best_year=wo_year, wo_best3=wo3,
        worst_L1=df.x1.min(), worst_L2=df.x2.min(), worst_trade_L2=df.worst_trade.min(),
        n_bound_viol=int((viol < 0).sum()), stopdist=df.stopdist.mean(),
        maxdd_L1=max_dd(x), total_L1=x.sum(), maxdd_L2=max_dd(df.x2.values), total_L2=df.x2.sum(),
        spread_med=df.spread.median(), spread_mean=df.spread.mean(), spread_max=df.spread_max.max(),
        stops=int(df.nstop.sum()), month_end={k: (int(len(v)), summ(v.x1)) for k, v in df.groupby('month_end')},
        flagged=int(df.other.sum()), unflagged=summ(df.x1[~df.other]),
        per_type={k: (len(v), summ(v.x1), summ(v.x2)) for k, v in df.groupby('type')},
        insufficient=insufficient)
    return out


def bh(pvals, q=0.10):
    p = np.asarray(pvals)
    order = np.argsort(p)
    m = len(p)
    ok = p[order] <= q * np.arange(1, m + 1) / m
    k = np.flatnonzero(ok).max() + 1 if ok.any() else 0
    out = np.zeros(m, bool)
    out[order[:k]] = True
    return out


def gate(o, bh_ok):
    f = []
    if o['insufficient']:
        f.append('1 events/clusters (%d/%d; needs 40/30)' % (o['events'], o['clusters']))
    if o['events'] == 0:
        return f
    if not (o['L1']['mean'] > 0 and o['L2']['mean'] > 0 and o['L3']['mean'] > 0):
        f.append('2 net mean <= 0 at L1/L2/L3 (%+.2f/%+.2f/%+.2f)' % (o['L1']['mean'], o['L2']['mean'], o['L3']['mean']))
    if not o['primary_mean'] > 0:
        f.append('2 primary pair mean L1 %+.2f <= 0' % o['primary_mean'])
    if not bh_ok:
        f.append('3 Benjamini-Hochberg (p_test %.3f)' % o['p_test'])
    if not o['gate_t'] >= 2.0:
        f.append('3 t %.2f < 2.0' % o['gate_t'])
    if o['years_pos'] < 4:
        f.append('4 positive years %d/6' % o['years_pos'])
    if not o['wo_best_year'] > 0:
        f.append('4 without best year %+.2f' % o['wo_best_year'])
    if not o['wo_best3'] > 0:
        f.append('4 without best 3 events %+.2f' % o['wo_best3'])
    if not (o['placebo_diff'] > 0 and o['placebo_t'] >= 1.65):
        f.append('5 placebo diff %+.2f t %.2f' % (o['placebo_diff'], o['placebo_t']))
    if not o['p_coin'] <= 0.05:
        f.append('5 coin p %.3f' % o['p_coin'])
    if o['n_bound_viol'] > 0:
        f.append('6 %d events worse than -(stop+10) at L2 (worst %.1f)' % (o['n_bound_viol'], o['worst_L2']))
    if not o['maxdd_L1'] <= o['total_L1']:
        f.append('6 drawdown %.0f > total %.0f' % (o['maxdd_L1'], o['total_L1']))
    if not o['late_mean'] > 0:
        f.append('7 entry +5m mean %+.2f <= 0' % o['late_mean'])
    return f


# ---------------- T15 ----------------
def run_t15(data, cal):
    p = data['USDJPY']
    rows, skip = [], 0
    for d in sorted(cal.gotobi):
        if d < 16436 or d * E.DAY >= E.LOCK:
            continue
        s = d * E.DAY + 55
        i = p.bar(s)
        if i is None:
            skip += 1
            continue
        tr = E.execute(p, cal, -1, i, p.bo[i], None, d * E.DAY + 175)
        if abs(tr['t_out'] - (d * E.DAY + 175)) > 5:
            skip += 1
            continue
        near = any(s <= e['T'] < s + E.DAY for e in cal.events)
        rows.append(dict(test='T15', date=E.datestr(d), year=E.year_of(s), t_in=tr['t_in'], near=near,
                         x1=E.net(tr, 1), x2=E.net(tr, 2), x3=E.net(tr, 3), spread=tr['spread'],
                         month_end=month_end(d)))
    return pd.DataFrame(rows), skip


def welch(a, b):
    """Difference of means; every day is its own cluster."""
    va = np.sum((a - a.mean()) ** 2) / (len(a) - 1) / len(a)
    vb = np.sum((b - b.mean()) ** 2) / (len(b) - 1) / len(b)
    d = a.mean() - b.mean()
    t = d / np.sqrt(va + vb)
    dof = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    return d, t, float(2 * stats.t.sf(abs(t), dof))


def analyse_t15(df, skip):
    a, b = df[df.near], df[~df.near]
    d, t, p = welch(a.x1.values, b.x1.values)
    d2 = a.x2.mean() - b.x2.mean()
    yr = {}
    for y in range(2015, 2021):
        u, v = a[a.year == y].x1, b[b.year == y].x1
        yr[y] = (len(u), len(v), u.mean() - v.mean() if len(u) and len(v) else np.nan)
    same = sum(np.sign(v[2]) == np.sign(d) for v in yr.values())
    ins = len(a) < 40
    grp = {}
    for name, g in (('event-near', a), ('other', b), ('all', df)):
        g = g.sort_values('t_in')
        grp[name] = dict(n=len(g), L1=summ(g.x1), L2=summ(g.x2), L3=summ(g.x3), worst_L1=g.x1.min(), worst_L2=g.x2.min(),
                         maxdd_L1=max_dd(g.x1.values), total_L1=g.x1.sum(), spread_med=g.spread.median(),
                         spread_mean=g.spread.mean(), spread_max=g.spread.max(),
                         month_end={k: (len(v), summ(v.x1)) for k, v in g.groupby('month_end')},
                         by_year={y: (len(v), 100 * (v.x1 > 0).mean(), v.x1.mean(), v.x2.mean()) for y, v in g.groupby('year')})
    return dict(test='T15', events=len(a), clusters=len(a), trades=len(df), diff=d, diff_L2=d2, t=t, p=p,
                p_test=1.0 if ins else p, insufficient=ins, by_year=yr, years_same=same, groups=grp, skipped=skip)


def gate_t15(o, bh_ok):
    f = []
    if o['insufficient']:
        f.append('1 event-near days %d < 40' % o['events'])
    if not bh_ok:
        f.append('3 Benjamini-Hochberg (p_test %.3f)' % o['p_test'])
    if not abs(o['t']) >= 2.0:
        f.append('3 |t| %.2f < 2.0' % abs(o['t']))
    if o['years_same'] < 4:
        f.append('4 same sign in %d/6 years' % o['years_same'])
    return f


def evaluate(data, cal, log=lambda s: None):
    res, detail = [], []
    for test in E.TESTS:
        df, skips, nev = run_test(data, cal, test)
        res.append(analyse(test, df, skips, nev))
        detail.append(df)
        log(test)
    d15, sk = run_t15(data, cal)
    res.append(analyse_t15(d15, sk))
    detail.append(d15)
    ok = bh([o['p_test'] for o in res])
    for o, k in zip(res, ok):
        o['failed'] = gate(o, k) if o['test'] != 'T15' else gate_t15(o, k)
        if o['insufficient']:
            o['verdict'] = 'INSUFFICIENT'
        else:
            o['verdict'] = 'PASS discovery' if not o['failed'] else 'FAIL'
    return res, pd.concat(detail, ignore_index=True)


def report(res):
    L = []
    for o in res:
        L.append('=' * 100)
        L.append('%s  %s' % (o['test'], o['verdict']))
        if o['test'] == 'T15':
            L.append(' event-near days %d, other days %d, skipped %d' % (o['events'], o['trades'] - o['events'], o['skipped']))
            L.append(' difference (near - other) L1 %+.2f  L2 %+.2f  t %.2f  two-sided p %.3f  same sign %d/6 years'
                     % (o['diff'], o['diff_L2'], o['t'], o['p'], o['years_same']))
            L.append(' difference by year (n near, n other, diff): ' + '; '.join('%d: %d/%d %+.1f' % ((y,) + v) for y, v in o['by_year'].items()))
            for k, g in o['groups'].items():
                L.append(' [%s] n=%d' % (k, g['n']))
                for lv in ('L1', 'L2', 'L3'):
                    L.append('   %s %s' % (lv, fmt_s(g[lv])))
                L.append('   worst L1 %.1f L2 %.1f  maxDD L1 %.0f  total L1 %.0f  entry spread med %.2f mean %.2f max %.1f'
                         % (g['worst_L1'], g['worst_L2'], g['maxdd_L1'], g['total_L1'], g['spread_med'], g['spread_mean'], g['spread_max']))
                L.append('   by year (n, win, L1, L2): ' + '; '.join('%d: %d %.0f%% %+.1f %+.1f' % ((y,) + v) for y, v in g['by_year'].items()))
                L.append('   month-end: ' + '; '.join('%s n=%d %s' % ('yes' if m else 'no', v[0], fmt_s(v[1])) for m, v in g['month_end'].items()))
            L.append(' failed: ' + ('; '.join(o['failed']) or 'none'))
            continue
        L.append(' events available %d, traded events %d, pair trades %d, clusters %d, not traded %s'
                 % (o['events_available'], o['events'], o.get('trades', 0), o['clusters'], o['skips']))
        if o['events'] == 0:
            continue
        for lv in ('L1', 'L2', 'L3', 'V70_L1', 'V70_L2'):
            L.append(' %-6s %s' % (lv, fmt_s(o[lv])))
        L.append(' clustered t L1 %.2f (one-sided p %.3f), L2 t %.2f; gate t %.2f; p_test %.3f' % (o['t'], o['p_t'], o['t_L2'], o['gate_t'], o['p_test']))
        L.append(' placebo: mean %+.2f, difference %+.2f t %.2f (n %d, %d events without placebo trade); coin: mean %+.2f p %.3f'
                 % (o['placebo_mean'], o['placebo_diff'], o['placebo_t'], o['placebo_n'], o['placebo_dropped'], o['coin_mean'], o['p_coin']))
        L.append(' primary pair L1 %+.2f; entry +5m L1 %+.2f (n %d)' % (o['primary_mean'], o['late_mean'], o['late_n']))
        L.append(' years positive %d/6; without best year (%d) %+.2f; without best 3 %+.2f' % (o['years_pos'], o['best_year'], o['wo_best_year'], o['wo_best3']))
        L.append(' by year (n, win, L1, L2): ' + '; '.join('%d: %d %.0f%% %+.1f %+.1f' % ((y,) + v) for y, v in o['by_year'].items()))
        L.append(' worst event L1 %.1f L2 %.1f, worst pair trade L2 %.1f, mean stop %.0f pips, stop-outs %d, events beyond bound %d'
                 % (o['worst_L1'], o['worst_L2'], o['worst_trade_L2'], o['stopdist'], o['stops'], o['n_bound_viol']))
        L.append(' maxDD L1 %.0f / total %.0f; L2 %.0f / total %.0f' % (o['maxdd_L1'], o['total_L1'], o['maxdd_L2'], o['total_L2']))
        L.append(' entry spread pips: median %.2f mean %.2f max %.1f' % (o['spread_med'], o['spread_mean'], o['spread_max']))
        L.append(' month-end: ' + '; '.join('%s n=%d %s' % ('yes' if k else 'no', v[0], fmt_s(v[1])) for k, v in o['month_end'].items()))
        L.append(' other-type event inside window: %d; without them %s' % (o['flagged'], fmt_s(o['unflagged'])))
        for k, v in o['per_type'].items():
            L.append(' type %-4s (descriptive) n=%d L1 %s | L2 %s' % (k, v[0], fmt_s(v[1]), fmt_s(v[2])))
        L.append(' failed: ' + ('; '.join(o['failed']) or 'none'))
    return '\n'.join(L)


def table(res):
    rows = []
    for o in res:
        if o['test'] == 'T15':
            g = o['groups']['event-near']
            rows.append(dict(test='T15', verdict=o['verdict'], events=o['events'], trades=o['events'], clusters=o['clusters'],
                             win_L1=g['L1']['win'], be_L1=g['L1']['be'], mean_L1=g['L1']['mean'], med_L1=g['L1']['median'],
                             win_L2=g['L2']['win'], be_L2=g['L2']['be'], mean_L2=g['L2']['mean'], med_L2=g['L2']['median'],
                             t=o['t'], p_test=o['p_test'], placebo_diff=o['diff'], worst_L2=g['worst_L2'], maxdd_L1=g['maxdd_L1'],
                             total_L1=g['total_L1'], spread_med=g['spread_med'], failed='; '.join(o['failed'])))
            continue
        r = dict(test=o['test'], verdict=o['verdict'], events=o['events'], trades=o.get('trades', 0), clusters=o['clusters'])
        if o['events']:
            for lv in ('L1', 'L2'):
                r.update({'win_' + lv: o[lv]['win'], 'be_' + lv: o[lv]['be'], 'mean_' + lv: o[lv]['mean'], 'med_' + lv: o[lv]['median']})
            r.update(mean_L3=o['L3']['mean'], v70_win=o['V70_L1']['win'], v70_be=o['V70_L1']['be'], v70_mean=o['V70_L1']['mean'],
                     v70_mean_L2=o['V70_L2']['mean'], t=o['t'], p_test=o['p_test'], placebo_diff=o['placebo_diff'], placebo_t=o['placebo_t'],
                     p_coin=o['p_coin'], years_pos=o['years_pos'], worst_L2=o['worst_L2'], maxdd_L1=o['maxdd_L1'],
                     total_L1=o['total_L1'], spread_med=o['spread_med'])
        r['failed'] = '; '.join(o['failed'])
        rows.append(r)
    return pd.DataFrame(rows)


if __name__ == '__main__':
    assert hashlib.sha256((E.HERE / 'events.csv').read_bytes()).hexdigest() == E.CSV_SHA
    cal = E.Cal()
    data = E.load()
    res, detail = evaluate(data, cal, lambda s: print(s, flush=True))
    txt = report(res)
    (E.HERE / 'results_report.txt').write_text(txt + '\n')
    table(res).round(3).to_csv(E.HERE / 'results_table.csv', index=False)
    detail.to_csv(E.HERE / 'results_events.csv', index=False)
