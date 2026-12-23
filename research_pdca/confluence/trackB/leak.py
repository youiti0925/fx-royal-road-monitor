"""Leakage tests for track B. Prints no real-data performance. usage: leak.py [l12|l67|l8]"""
import sys, numpy as np, tb, synth

def snapshot(res, cut):
    """everything knowable before the local cut time."""
    fills, dec = {}, {}
    for r in tb.RULES:
        for p in tb.PAIRS:
            B = res['books'][r][p]; tl = res['Ps'][p]['tl']
            fills[r, p] = np.array([(i, w, px, m) for i, w, px, m in B.fills if tl[i] < cut], float).reshape(-1, 4)
            # a decision is stamped with the trading day (daily/weekly) or the close time (B8)
            dec[r, p] = np.array([(t, v) for t, v in B.dec if (t if r == 'B8' else (t + 1) * 1440) <= cut], float).reshape(-1, 2)
    comb, R, X, sc, wt = tb.ball(res)
    n = int(((res['cal'] + 1) * 1440 <= cut).sum())
    return fills, dec, comb[:n], R[:, :n], res['cal'][:n]

def same(a, b, cut_data):
    """cut_data: per pair, the local minute stamps that exist before the cut."""
    bad = []
    for k in a[0]:
        for j, nm in ((0, 'fills'), (1, 'decisions')):
            x, y = a[j][k], b[j][k]
            if x.shape != y.shape or not np.allclose(x, y, rtol=0, atol=1e-6, equal_nan=True): bad.append((nm, k, x.shape, y.shape))
    # the truncated calendar can end earlier only by weekdays that have no data at all before the cut
    n = len(b[4])
    extra = a[4][n:]
    if not np.array_equal(a[4][:n], b[4]) or any(int(np.isin(d_tl // 1440, extra).sum()) for d_tl in cut_data): bad.append(('calendar', len(a[4]), n))
    for j, nm in ((2, 'combined'), (3, 'rule returns')):
        x, y = a[j][..., :n], b[j][..., :n]
        if x.shape != y.shape or not np.allclose(x, y, rtol=0, atol=1e-9, equal_nan=True): bad.append((nm,))
    if len(a[4]) != n and np.abs(a[3][:, n:]).max() > 0: print('  note: full build has P&L on trailing no-data weekday(s):', float(np.abs(a[3][:, n:]).max()))
    return bad

def truncate(data, cut):
    return {p: {k: v[:np.searchsorted(d['tl'], cut)] for k, v in d.items()} for p, d in data.items()}   # views, no copy

def before(data, cut):
    return [d['tl'][:np.searchsorted(d['tl'], cut)] for d in data.values()]

def scramble(data, cut, rng):
    out = {}
    for p, d in data.items():
        m = d['tl'] >= cut; x = {k: (v if k in ('t', 'tl') else v.copy()) for k, v in d.items()}; n = int(m.sum())
        mid = d['bo'][~m][-1] * np.exp(np.cumsum(rng.normal(0, 3e-4, n)))
        o = mid; c = mid * np.exp(rng.normal(0, 3e-4, n)); h = np.maximum(o, c) * (1 + 2e-4 * rng.random(n)); l = np.minimum(o, c) * (1 - 2e-4 * rng.random(n))
        sp = tb.pip(p) * (0.2 + 3 * rng.random(n))
        for f, v in zip('ohlc', (o, h, l, c)):
            x['b' + f][m] = v; x['a' + f][m] = v + sp
        out[p] = x
    return out

if __name__ == '__main__':
    what = sys.argv[1]
    data = tb.load_all()
    rng = np.random.default_rng(tb.SEED)
    if what == 'l8':
        for p, d in data.items():
            mx = np.datetime64(int(d['t'].max()), 'm')
            print('L8', p, 'max UTC', mx, 'max trading day', np.datetime64(int(d['tl'].max() // 1440), 'D'), 'PASS' if d['t'].max() < tb.LOCK_MIN else 'FAIL')
    if what == 'l12':
        full = tb.pipeline(data)
        lo, hi = data['USDJPY']['tl'][0] + 400 * 1440, data['USDJPY']['tl'][-1] - 1440
        cuts = np.sort(rng.integers(lo, hi, 40))
        fails = {'L1': 0, 'L2': 0}; nf = nd = 0
        for n, cut in enumerate(cuts):
            a = snapshot(full, cut)
            nf += sum(len(v) for v in a[0].values()); nd += sum(len(v) for v in a[1].values())
            for name, d2 in (('L1', truncate(data, cut)), ('L2', scramble(data, cut, rng))):
                bad = same(a, snapshot(tb.pipeline(d2), cut), before(data, cut))
                if bad:
                    fails[name] += 1; print(name, 'cut', n, np.datetime64(int(cut), 'm'), bad[:4], flush=True)
        for k, v in fails.items(): print(k, f'{v} of 40 cut times differ (7 pairs, 8 rules each)', 'PASS' if v == 0 else 'FAIL')
        print(f'compared in total {nf} fills and {nd} decisions before the cuts')
        # sensitivity: a deliberately leaky build (signal of the NEXT bar) must be caught
        leaky = tb.pipeline(data, lag=-1)
        caught = sum(bool(same(snapshot(leaky, c), snapshot(tb.pipeline(truncate(data, c), lag=-1), c), before(data, c))) for c in cuts[:10])
        print(f'sensitivity: deliberate one-bar look-ahead caught by truncation at {caught} of 10 cuts', 'PASS' if caught >= 8 else 'FAIL')
    if what == 'l67':
        ts = []
        for s in range(10):
            rw = synth.random_walk(data, tb.SEED + s)
            res = tb.pipeline(rw); cal = res['cal']; m = tb.dates(cal) >= np.datetime64('2018-01-01')
            a = tb.nw_t(tb.weekly_sum(tb.ball(res)[0][m], cal[m])); b = tb.nw_t(tb.weekly_sum(tb.ball(res, 0.3, 'nofin')[0][m], cal[m]))
            ts.append((a, b)); print(f'L6 random walk {s}: B-ALL weekly t = {a:+.2f} (without financing {b:+.2f})', flush=True)
        ok = sum(a < 2 for a, b in ts); ok2 = sum(b < 2 for a, b in ts)
        print(f'L6 t<2 in {ok}/10 (no financing {ok2}/10)', 'PASS' if ok >= 9 and ok2 >= 9 else 'FAIL')
        for k in (0.15, 0.05):
            res = tb.pipeline(synth.plant(synth.random_walk(data, tb.SEED), k)); cal = res['cal']; m = tb.dates(cal) >= np.datetime64('2018-01-01')
            comb, R, X, sc, wt = tb.ball(res)
            t = tb.nw_t(tb.weekly_sum(comb[m], cal[m]))
            rt = {r: round(tb.nw_t(tb.weekly_sum(R[i][m], cal[m])), 2) for i, r in enumerate(tb.RULES)}
            print(f'L7 planted drift {k} sigma/day after 63-day state: B-ALL t = {t:+.2f}; rules {rt}', ('PASS' if t > 3 else 'FAIL') if k == 0.15 else '(extra power check, not a gate)', flush=True)
