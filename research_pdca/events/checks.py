"""usage: python checks.py unit | trunc | synth_null | synth_plant"""
import sys
import numpy as np
import engine as E
import run as R


class NoStress:
    def __init__(self, ts=()):
        self.ts = set(ts)

    def stress(self, t):
        return int(t) in self.ts


def bars(rows, spread=0.01):
    """rows = (bid o, h, l, c) per minute on a Tuesday."""
    b = np.array(rows, float)
    v = np.c_[b, b + spread]
    t = np.arange(len(b)) + 16440 * E.DAY + 600
    return E.P('USDJPY', t, v)


def unit():
    ex = 16440 * E.DAY + 604
    flat = (100, 100, 100, 100)
    p = bars([flat, (99.0, 99.1, 98.9, 99.0), flat, flat, flat])  # gap through the stop
    r = E.execute(p, NoStress(), 1, 0, 100.01, 99.5, ex)
    assert r['how'] == 'stop' and r['exit'] == 99.0
    p = bars([flat, (100, 100.5, 99.4, 100), flat, flat, flat])  # stop and target same minute
    r = E.execute(p, NoStress(), 1, 0, 100.01, 99.5, ex, target=100.3)
    assert r['how'] == 'stop' and r['exit'] == 99.5
    r = E.execute(p, NoStress([int(p.t[1])]), 1, 0, 100.01, 99.5, ex)
    assert r['exit'] == 99.5 and r['stress'] == 1
    p = bars([flat, (100, 100.0, 99.0, 99.2), flat, flat, flat])  # inside stress: close is worse
    assert E.execute(p, NoStress([int(p.t[1])]), 1, 0, 100.01, 99.5, ex)['exit'] == 99.2
    p = bars([flat, (101.0, 101.2, 100.9, 101.0), flat, flat, flat])  # short gap
    r = E.execute(p, NoStress(), -1, 0, 100.0, 100.5, ex)
    assert r['how'] == 'stop' and abs(r['exit'] - 101.01) < 1e-9
    p = bars([flat, (100, 100.5, 99.9, 100), flat, flat, (99.8, 100, 99, 99)])
    r = E.execute(p, NoStress(), 1, 0, 100.01, 99.5, ex, target=100.3)
    assert r['how'] == 'target' and r['exit'] == 100.3
    r = E.execute(p, NoStress(), 1, 0, 100.01, 99.5, ex)  # exit bar low is after the exit
    assert r['how'] == 'time' and r['exit'] == 99.8 and abs(r['gross'] + 21) < 1e-6
    assert abs(E.net(r, 1) - (r['gross'] - 0.3)) < 1e-9 and abs(E.net(r, 3) - (r['gross'] - 1.3)) < 1e-9
    g = R.cluster_ids(np.array([0, 5, 100, 3000]), np.array([10, 20, 200, 3100]), np.array([1, 6, 101, 3001]))
    assert g[0] == g[1] and g[0] == g[2] and g[3] != g[0]  # third shares the UTC date
    cal = E.Cal()
    for e in cal.events:
        for p_ in cal.placebos(e, 'T12' if e['type'] == 'BOJ' else 'T10'):
            assert p_['d'] not in cal.busy and p_['d'] - 1 not in cal.busy and p_['T'] < E.LOCK
            assert E.to_local(p_['T'], E.ZONE[e['type']]).strftime('%a %H:%M') == E.to_local(e['T'], E.ZONE[e['type']]).strftime('%a %H:%M')
    assert all(e['T'] % E.DAY > 120 and e['T'] % E.DAY < 480 for e in cal.events if e['type'] == 'BOJ')
    from collections import Counter
    print('used events', Counter(e['type'] for e in cal.events), 'placebo days per event %.1f' % np.mean([len(cal.placebos(e, 'T05')) for e in cal.events]))
    try:
        E.load('locked')
        raise SystemExit('lock broken')
    except AssertionError:
        pass
    print('unit OK')


def cut(data, until, mask_from=None):
    """Data with every bar after minute `until` removed; bar at mask_from keeps only its open."""
    out = {}
    for k, p in data.items():
        n = int(np.searchsorted(p.t, until, 'right'))
        a = int(np.searchsorted(p.t, until - 60 * E.DAY))
        t, v = p.t[a:n], p.v[a:n]
        if mask_from is not None:
            v = v.copy()
            m = t >= mask_from
            v[m, 1:4] = v[m, 0:1]
            v[m, 5:8] = v[m, 4:5]
        out[k] = E.P(k, t, v)
    return out


def trunc():
    cal, data = E.Cal(), E.load()
    n = nd = 0
    for test in E.TESTS:
        evs = [e for e in cal.events if e['type'] in E.TESTS[test]]
        for ev in evs + [p for e in evs[::6] for p in cal.placebos(e, test)[:1]]:
            st, res = E.run_event(data, cal, test, ev)
            if st != 'trade':
                _, ex_entry, ex_exit, _ = E.spec(test, ev) if test != 'T04' else (0, 0, ev['T'] + 60, 0)
                st2, _ = E.run_event(cut(data, ex_exit + 5), cal, test, ev)
                assert st2 == st, (test, ev, st, st2)
                continue
            allt = [t for k in ('trades', 'v70', 'plus', 'minus', 'late') for t in (res[k] or [])]
            end = max(t['t_exit_bar'] for t in allt)
            st2, res2 = E.run_event(cut(data, end), cal, test, ev)
            assert st2 == st and res2 == res, (test, ev)
            n += 1
            # decision: only the open of the entry bar may be used
            if test != 'T04':
                _, pl = E.plan_market(data, test, ev)
                entry = min(int(data[p].t[i]) for p, i in pl['idx'].items())
                last = max(int(data[p].t[i]) for p, i in pl['idx'].items())
                d2 = cut(data, last, mask_from=entry)
                s3, pl3 = E.plan_market(d2, test, ev)
                assert s3 == 'trade' and pl3['side'] == pl['side'] and pl3['r'] == pl['r'] and pl3['atr'] == pl['atr'], (test, ev)
                nd += 1
            else:
                for t in res['trades']:
                    p = data[t['pair']]
                    _, pl = E.plan_breakout(p, ev['T'])
                    _, pl3 = E.plan_breakout(cut(data, int(p.t[pl['i']]))[t['pair']], ev['T'])
                    assert (pl3['side'], pl3['fill'], pl3['stop']) == (pl['side'], pl['fill'], pl['stop'])
                    nd += 1
        print(test, 'ok', flush=True)
    d15, _ = R.run_t15(data, cal)
    for r in d15.iloc[::5].itertuples():
        c15 = cut(data, r.t_in + 125)
        p = c15['USDJPY']
        day = r.t_in // E.DAY
        tr = E.execute(p, cal, -1, p.bar(day * E.DAY + 55), p.bo[p.bar(day * E.DAY + 55)], None, day * E.DAY + 175)
        assert E.net(tr, 1) == r.x1, r.date
    print('T15 ok')
    print('truncation OK: %d event results unchanged, %d decisions unchanged' % (n, nd))


def synth(plant):
    """Random-walk M1 bars on the real calendar; optionally plant T05 (NFP/CPI continuation) and T01 (FOMC drift)."""
    cal = E.Cal()
    rng = np.random.default_rng(7)
    a, b = 16436 * E.DAY, E.LOCK
    t = np.arange(a, b)
    t = t[((t // E.DAY + 3) % 7) < 5]
    n = len(t)
    common = {c: rng.standard_normal(n).astype(np.float32) for c in ('USD', 'JPY')}
    inc = {}
    jump = {}  # USD shocks in daily-range units
    for e in cal.events:
        if e['type'] in ('NFP', 'CPI'):
            jump[e['T']] = rng.choice([-1, 1])
    # ordinary-day shocks at the NFP/CPI clock time, so that placebo days also pass the reaction filter
    for d in range(16436, E.LOCK // E.DAY):
        if E.weekday(d) < 5 and d not in cal.busy and rng.random() < 0.7:
            jump[E.from_local(d, 8, 30, 'America/New_York')] = rng.choice([-1, 1])
    events_t = {e['T'] for e in cal.events if e['type'] in ('NFP', 'CPI')}
    data = {}
    base = dict(USDJPY=110.0, EURUSD=1.15, GBPUSD=1.35, AUDUSD=0.75, EURJPY=126.0, GBPJPY=148.0, AUDJPY=82.0)
    for k, pr in enumerate(E.PAIRS):
        ps = E.pip(pr)
        sig = 2.2 * ps  # per minute; daily range about 1.6*sig*sqrt(1440) = 135 pips
        atr = 130 * ps
        own = rng.standard_normal(n)
        usd = E.USD.get(pr, 0)
        d = sig * (0.7 * own + 0.7 * (usd * common['USD'] if usd else -common['JPY']))
        if plant and usd:
            for T, s in jump.items():
                i, j, l = np.searchsorted(t, [T, T + 30, T + 240])
                d[i] += usd * s * 0.6 * atr                      # the news reaction
                if T in events_t:
                    d[j:l] += usd * s * 0.30 * atr / max(l - j, 1)    # planted continuation
            for e in cal.events:
                if e['type'] == 'FOMC' and pr != 'USDJPY':
                    i, j = np.searchsorted(t, [e['T'] - E.DAY, e['T'] - 15])
                    d[i:j] += 0.45 * atr / max(j - i, 1)
        elif usd:
            for T, s in jump.items():
                d[np.searchsorted(t, T)] += usd * s * 0.6 * atr
        c = base[pr] + np.cumsum(d)
        c = base[pr] * np.exp((c - base[pr]) / base[pr])
        o = np.r_[base[pr], c[:-1]]
        w = np.abs(rng.standard_normal(n)) * sig * 0.5
        h, lo = np.maximum(o, c) + w, np.minimum(o, c) - w
        bid = np.c_[o, h, lo, c]
        data[pr] = E.P(pr, t, np.c_[bid, bid + 1.0 * ps])
    res, _ = R.evaluate(data, cal)
    for o in res:
        if o['test'] == 'T15':
            print('T15 near %d diff %+.2f t %.2f %s' % (o['events'], o['diff'], o['t'], o['verdict']))
            continue
        print(o['test'], o['verdict'], 'n %d G %d mean %+.2f win %.0f be %.0f t %.2f plac %+.2f/%.2f coin %.3f' % (
            o['events'], o['clusters'], o['L1']['mean'], o['L1']['win'], o['L1']['be'], o['t'], o['placebo_diff'], o['placebo_t'], o['p_coin']),
            '| failed:', '; '.join(o['failed']) or 'none')


if __name__ == '__main__':
    {'unit': unit, 'trunc': trunc, 'synth_null': lambda: synth(False), 'synth_plant': lambda: synth(True)}[sys.argv[1]]()
