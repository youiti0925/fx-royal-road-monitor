"""All tables and gates from saved predictions/trades. Usage: report.py synth | l3 | main"""
import sys, json, glob, datetime, subprocess
from pathlib import Path
import numpy as np
import pandas as pd
import cload as C
import wf

HERE = C.HERE
OUT = HERE / 'out'
LEDGER = HERE / 'LEDGER.md'
SHAPES = ['S10', 'S15', 'S07']
MODELS = ['LOG', 'GBM']
COSTS = [0.3, 0.8, 1.5]
SHA = subprocess.run(['git', '-C', str(C.ROOT), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()


def f(x, d=2, sign=True):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return '-'
    return f'{x:+.{d}f}' if sign else f'{x:.{d}f}'


def ledger(rows):
    new = not LEDGER.exists()
    with open(LEDGER, 'a') as fh:
        if new:
            fh.write('# Track A ledger (append only). Data: development only, before 2024-01-01.\n\n'
                     '2022-23 and parts of 2024-26 were seen in earlier studies of other rules; gotobi is known on all of 2015-23.\n\n'
                     '| id | time_utc | script | sha | cell | purpose | n | win | be | net03 | net08 | net15 | t | seen_before | note |\n'
                     '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n'
                     '| E0 | design | - | - | - | diagnostic | - | - | - | - | - | - | - | n | copied from DESIGN section 7: design-time '
                     'quality check parsed 2023 files whole (locked rows 2024-01-01..05 read into memory, stopped by assert before output); '
                     'second script read timestamps only |\n')
        n0 = sum(1 for l in open(LEDGER) if l.startswith('| A'))
        for i, r in enumerate(rows):
            now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M')
            fh.write('| A{:03d} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |\n'.format(
                n0 + i + 1, now, r.get('script', 'wf.py+report.py'), SHA, r['cell'], r['purpose'], r.get('n', '-'),
                f(r.get('win'), 1, False), f(r.get('be'), 1, False), f(r.get('net03')), f(r.get('net08')), f(r.get('net15')),
                f(r.get('t')), r.get('seen', 'n'), r.get('note', '')))


class Run:
    def __init__(self, D, tag, cache=C.CACHE):
        self.D = D
        self.tag = tag
        z = np.load(Path(cache) / 'pred' / f'{tag}.npz')
        self.z = {k: z[k] for k in z.files}
        self.j = json.load(open(Path(cache) / 'pred' / f'{tag}.json'))
        self.q = wf.SHAPE_Q[self.j['shape']]

    def traded(self):
        return self.z['traded']


def stats(D, ids, q, c=0.3, col='pips'):
    M = D.M
    if len(ids) == 0:
        return dict(n=0, win=None, be=None, pips=None, R=None, t=None, tR=None, tp=None, dd=None, ddR=None,
                    worst=None, worstR=None, tot=0.0, totR=0.0, days=0)
    x = M[col][ids, q] - c
    ok = np.isfinite(x)
    ids, x = ids[ok], x[ok]
    R = x / M['U'][ids]
    w, l = x[x > 0], -x[x <= 0]
    aw, al = (w.mean() if len(w) else 0), (l.mean() if len(l) else 0)
    order = np.lexsort((D.t[ids], M['exit'][ids, q]))
    def dd(v):
        cum = np.r_[0, np.cumsum(v[order])]
        return float((np.maximum.accumulate(cum) - cum).max())
    tp, tR = wf.both_t(x, D.t[ids]), wf.both_t(R, D.t[ids])
    return dict(n=len(x), win=100 * len(w) / len(x), be=100 * al / (aw + al) if aw + al else None,
                pips=float(x.mean()), R=float(R.mean()), tp=float(tp), tR=float(tR), t=float(np.minimum(tp, tR)),
                dd=dd(x), ddR=dd(R), worst=float(x.min()), worstR=float(R.min()), tot=float(x.sum()),
                totR=float(R.sum()), days=len(np.unique(D.t[ids] // 1440)))


def auc(p, y):
    o = np.argsort(p, kind='stable')
    r = pd.Series(p).rank().to_numpy()
    n1 = y.sum()
    n0 = len(y) - n1
    return float((r[y > 0].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else np.nan


def within_auc(D, rows, p, y):
    g = ((D.M['pair'][rows].astype(np.int64) * 2 + (D.M['side'][rows] > 0)) * 100 + (D.t[rows] % 1440) // 30)
    df = pd.DataFrame(dict(g=g, p=p, y=y))
    df['r'] = df.groupby('g')['p'].rank()
    a = df.groupby('g').agg(n=('y', 'size'), n1=('y', 'sum'))
    s = df[df.y > 0].groupby('g')['r'].sum().reindex(a.index).fillna(0)
    n1, n0 = a.n1, a.n - a.n1
    return float((s - n1 * (n1 + 1) / 2).sum() / (n1 * n0).sum())


def base_mean(D, ids, q, c=0.3):
    """Mean net (R, pips) of all candidate rows of the same pair, slot, year, both sides; per traded row."""
    M = D.M
    key = (D.year * 1000 + M['pair']) * 100 + (D.t % 1440) // 30
    x = M['pips'][:, q] - c
    u, inv = np.unique(key, return_inverse=True)
    n = np.bincount(inv)
    mR = np.bincount(inv, weights=x / M['U']) / n
    mp = np.bincount(inv, weights=x) / n
    return mR[inv[ids]], mp[inv[ids]]


def forced(D, run, real):
    """Shuffled-label model traded at the same top fraction, in the same years, as the real cell."""
    out = []
    rows, edge = run.z['rows'], run.z['edge']
    M = D.M
    for Y, fo in real.j['folds'].items():
        if fo['chosen_q'] is None:
            continue
        cut = run.j['folds'][Y]['cuts'][wf.QS.index(fo['chosen_q'])]
        m = np.flatnonzero(D.year[rows] == int(Y))
        k = wf.simulate(rows[m], edge[m], cut, D.t, M['pair'], M['side'], M['exit'][rows[m], run.q])
        out.append(rows[m][k])
    return np.concatenate(out) if out else np.zeros(0, np.int64)


def brow(name, s):
    return (f'{name:<10} {s["n"]:>6} {f(s["win"], 1, False):>5} {f(s["be"], 1, False):>5} '
            f'{f(s["pips"]):>7} {f(s["R"], 3):>7} {f(s["t"]):>6}')


HDR = f'{"":<10} {"n":>6} {"win%":>5} {"BE%":>5} {"pips":>7} {"R":>7} {"t":>6}'


def week_ci(D, ids, q, B=2000):
    """95% interval of win% and mean net pips (c=0.3) by resampling weeks."""
    wk = C.week_of_day(D.t[ids] // 1440)
    x = D.M['pips'][ids, q] - 0.3
    u, inv = np.unique(wk, return_inverse=True)
    n = np.bincount(inv).astype(float)
    s = np.bincount(inv, weights=x)
    w = np.bincount(inv, weights=(x > 0) * 1.0)
    rng = np.random.default_rng(C.SEED)
    d = rng.integers(0, len(u), (B, len(u)))
    N = n[d].sum(1)
    return np.percentile(100 * w[d].sum(1) / N, [2.5, 97.5]), np.percentile(s[d].sum(1) / N, [2.5, 97.5])


def buckets(D, rows, p, q, title, lines):
    lines.append(title)
    lines.append(f'{"p bucket":<8} {"rows":>7} {"days":>5} {"pred%":>5} {"win%":>5} {"BE%":>5} {"net.3":>6} {"net.8":>6}  '
                 f'{"win95%":<13} {"net.3 95%":<15}')
    edges = [0, .45, .5, .55, .6, .65, .7, 1.01]
    labs = ['<45', '45-50', '50-55', '55-60', '60-65', '65-70', '70+']
    for lo, hi, lab in zip(edges[:-1], edges[1:], labs):
        m = (p >= lo) & (p < hi)
        ids = rows[m]
        days = len(np.unique(D.t[ids] // 1440))
        if len(ids) < 100 or days < 50:
            lines.append(f'{lab:<8} {len(ids):>7} {days:>5}  too few')
            continue
        s, s8 = stats(D, ids, q), stats(D, ids, q, 0.8)
        cw, cn = week_ci(D, ids, q)
        lines.append(f'{lab:<8} {len(ids):>7} {days:>5} {100 * p[m].mean():>5.1f} {s["win"]:>5.1f} {s["be"]:>5.1f} '
                     f'{s["pips"]:>+6.2f} {s8["pips"]:>+6.2f}  [{cw[0]:.1f},{cw[1]:.1f}]   [{cn[0]:+.2f},{cn[1]:+.2f}]')


def cell_report(D, real, time_, shufs, leak_ok):
    q = real.q
    M = D.M
    cell = f'{real.j["model"]} {real.j["shape"]}'
    ids = real.traded()
    L = [f'\n================ {cell} ================']
    ny = sum(fo['chosen_q'] is not None for fo in real.j['folds'].values())
    L.append(f'years traded {ny}/6; chosen top fraction by year: ' +
             ', '.join(f'{Y}:{fo["chosen_q"]}' for Y, fo in real.j['folds'].items()) +
             '; hyperparameter: ' + ', '.join(f'{fo["hp"]}' for fo in real.j['folds'].values()))
    L.append('inner (past-only) selection, mean R at 0.8 per top fraction: ' + ' | '.join(
        f'{Y}: ' + ' '.join(f'{s["q"]}:{f(s["mean_R08"], 3)}(n{min(s["n"])})' for s in fo['stats'])
        for Y, fo in real.j['folds'].items()))
    rows, p = real.z['rows'], real.z['p'].astype(float)
    y = (M['pips'][rows, q] - 0.3 > 0) * 1.0
    L.append(f'AUC {auc(p, y):.4f}; within pair x slot x side AUC {within_auc(D, rows, p, y):.4f}; log loss by year (model / constant): ' +
             ', '.join(f'{Y} {fo["test_logloss"]:.4f}/{fo["test_logloss_const"]:.4f}' for Y, fo in real.j['folds'].items()))
    L.append('-- costs (traded rows)\n' + HDR + '   per-month  maxDD_pips  maxDD_R  worst_pips worst_R  total_pips')
    S = {}
    for c in COSTS:
        s = S[c] = stats(D, ids, q, c)
        L.append(brow(f'cost {c}', s) + (f'   {s["n"] / 72:>8.1f} {s["dd"]:>11.0f} {s["ddR"]:>8.1f} {s["worst"]:>11.1f} {s["worstR"]:>7.2f} {s["tot"]:>11.0f}' if s['n'] else ''))
    year = D.year
    L.append('-- by year (0.3)\n' + HDR + '  per-month  pips@0.8  pips@1.5')
    ypos = 0
    for Y in range(2018, 2024):
        k = ids[year[ids] == Y]
        s = stats(D, k, q)
        ypos += s['tot'] > 0
        L.append(brow(str(Y), s) + f'  {s["n"] / 12:>9.1f} {f(stats(D, k, q, 0.8)["pips"]):>9} {f(stats(D, k, q, 1.5)["pips"]):>9}')
    L.append('-- by pair (0.3)\n' + HDR + '  total_pips')
    pt = []
    for i, pn in enumerate(C.PAIRS):
        s = stats(D, ids[M['pair'][ids] == i], q)
        pt.append(s['tot'])
        L.append(brow(pn, s) + f'  {s["tot"]:>9.0f}')
    L.append('-- by side (0.3)\n' + HDR)
    for sv, nm in ((1, 'long'), (-1, 'short')):
        L.append(brow(nm, stats(D, ids[M['side'][ids] == sv], q)))
    L.append('-- by UTC hour of decision (0.3)\n' + HDR)
    hr = (D.t % 1440) // 60
    for h in range(17):
        k = ids[hr[ids] == h]
        if len(k):
            L.append(brow(f'{h:02d}h', stats(D, k, q)))
    if len(ids):
        L.append('exit reasons: ' + ', '.join(f'{n} {100 * np.mean(M["reason"][ids, q] == i):.1f}%' for i, n in enumerate(['stop', 'target', 'time', 'gap'])))
        L.append(f'median entry spread {np.median(M["sp_in"][ids]):.2f} pips; median U {np.median(M["U"][ids]):.1f} pips')
    buckets(D, rows, p, q, '-- confidence buckets, ALL test rows 2018-23 (descriptive only)', L)
    if len(ids):
        buckets(D, ids, p[np.searchsorted(rows, ids, sorter=None)] if np.all(np.diff(rows) > 0) else
                pd.Series(p, index=rows).loc[ids].to_numpy(), q, '-- confidence buckets, TRADED rows', L)
    t5 = real.z['top5']
    L.append('-- top 5% by edge, traded in every year whether or not the year was selected (0.3 / 0.8)\n' + HDR)
    L.append(brow('top5 .3', stats(D, t5, q)))
    L.append(brow('top5 .8', stats(D, t5, q, 0.8)))
    for Y in range(2018, 2024):
        L.append(brow(f'  {Y}', stats(D, t5[year[t5] == Y], q)))

    # ----- controls
    L.append('-- controls (0.3)\n' + HDR)
    L.append(brow('cell', S[0.3]))
    L.append(brow('TIME', stats(D, time_.traded(), q)) + '   years traded ' +
             str(sum(fo['chosen_q'] is not None for fo in time_.j['folds'].values())))
    L.append(brow('TIME top5', stats(D, time_.z['top5'], q)))
    days = np.unique(D.t[rows] // 1440)

    def daily(k):
        v = np.zeros(len(days))
        np.add.at(v, np.searchsorted(days, D.t[k] // 1440), (M['pips'][k, q] - 0.3) / M['U'][k])
        return v
    diff = daily(ids) - daily(time_.traded())
    wk = C.week_of_day(days)
    tt = [wf.cl_t(diff, days), wf.cl_t(diff, wk)]
    tdiff = float(min(tt, key=abs)) if np.all(np.isfinite(tt)) else np.nan
    bR, bp = base_mean(D, ids, q) if len(ids) else (np.zeros(0), np.zeros(0))
    L.append(f'daily net R difference cell - TIME: mean {diff.mean():+.4f}/day, t {f(tdiff)}')
    L.append(f'BASE (same pair, slot, year, both sides): mean R {f(float(bR.mean()) if len(ids) else None, 3)}, pips {f(float(bp.mean()) if len(ids) else None)}')
    sh = None
    if shufs:
        lit = [stats(D, r.traded(), q) for r in shufs]
        frc_ids = [forced(D, r, real) for r in shufs]
        frc = [stats(D, k, q) for k in frc_ids]
        lit_ok = [s for s in lit if s['n']]
        frc_R = [s['R'] for s in frc if s['n']]
        L.append(f'SHUF x{len(shufs)} literal pipeline: {len(lit_ok)} runs traded at all; mean R of those ' +
                 (f'min {min(s["R"] for s in lit_ok):+.3f} max {max(s["R"] for s in lit_ok):+.3f}, n {min(s["n"] for s in lit_ok)}-{max(s["n"] for s in lit_ok)}' if lit_ok else '-'))
        dR = [float(s['R'] - base_mean(D, k, q)[0].mean()) for s, k in zip(frc, frc_ids) if s['n']]
        if frc_R:
            L.append(f'SHUF forced to the cell\'s years and top fractions: n {min(s["n"] for s in frc)}-{max(s["n"] for s in frc)}, '
                     f'mean R min {min(frc_R):+.3f} median {np.median(frc_R):+.3f} max {max(frc_R):+.3f}; '
                     f'win% {np.mean([s["win"] for s in frc]):.1f}, BE% {np.mean([s["be"] for s in frc]):.1f}')
        t5s = [stats(D, r.z['top5'], q)['R'] for r in shufs]
        L.append(f'SHUF top5 (all years): mean R min {min(t5s):+.3f} median {np.median(t5s):+.3f} max {max(t5s):+.3f}; '
                 f'cell top5 R {f(stats(D, t5, q)["R"], 3)}, beats {sum(stats(D, t5, q)["R"] > v for v in t5s)}/{len(t5s)}')
        aucs = [within_auc(D, r.z['rows'], r.z['p'].astype(float), y) for r in shufs]
        L.append(f'L4: within pair x slot x side AUC, mean over {len(shufs)} = {np.mean(aucs):.4f} (range {min(aucs):.4f}-{max(aucs):.4f})')
        if len(dR) > 1:
            se = np.std(dR, ddof=1) / np.sqrt(len(dR))
            L.append(f'L4: forced SHUF mean R minus BASE = {np.mean(dR):+.4f}, SE across runs {se:.4f} ({np.mean(dR) / se:+.1f} SE)')
        sh = dict(frc=frc_R, auc=float(np.mean(aucs)), lit=[s['R'] for s in lit_ok], dR=dR)

    if not shufs:
        L.append('SHUF: not run for this cell (design: S10, plus any cell that passes the other gates)')

    # ----- gates
    s3, s8 = S[0.3], S[0.8]
    g = {}
    n = s3['n']
    g['A1'] = bool(n and s8['pips'] > 0 and s8['R'] > 0)
    g['A2'] = bool(n and s3['t'] >= 3.0)
    g['A3'] = bool(ypos >= 5)
    g['A4'] = bool(n >= 600 and s3['days'] >= 300)
    g['A5'] = bool(n and s3['win'] - s3['be'] >= 3)
    a6_shuf = bool(n and sh and len(sh['frc']) == len(shufs) and s3['R'] > max(sh['frc']))
    g['A6'] = bool(n and tdiff >= 2 and s3['pips'] > bp.mean() and a6_shuf)
    g['A7'] = bool(n and sum(v > 0 for v in pt) >= 4 and sum(pt) > 0 and max(pt) <= 0.5 * sum(pt))
    a8 = {}
    if n:
        x = M['pips'][ids, q] - 0.3
        R = x / M['U'][ids]
        d = D.t[ids] // 1440
        for unit, v in (('pips', x), ('R', R)):
            ds = pd.Series(v).groupby(d).sum()
            keep = ~np.isin(d, ds.nlargest(5).index)
            a8[f'no5best_{unit}'] = float(v[keep].mean()) if keep.any() else np.nan
        mod = D.t[ids] % 1440 + 1
        got = np.isin(d, C.gotobi_days()) & (mod >= 30) & (mod < 180) & np.isin(M['pair'][ids], [0, 4, 5, 6])
        a8['nogotobi_pips'] = float(x[~got].mean())
        a8['nogotobi_R'] = float(R[~got].mean())
        sd = stats(D, ids, q, 0.3, 'pips_d1')
        a8['late_pips'], a8['late_R'] = sd['pips'], sd['R']
        L.append('A8 detail: ' + ', '.join(f'{k} {v:+.3f}' for k, v in a8.items()) + f'; gotobi-window trades removed {int(got.sum())}')
    g['A8'] = bool(n and all(v > 0 for v in a8.values()))
    g['A9'] = bool(leak_ok)
    if not shufs and all(v for k, v in g.items() if k != 'A6') and tdiff >= 2 and s3['pips'] > bp.mean():
        L.append('!!! all other gates pass: SHUF x20 is required for this cell before A6 can be judged')
    L.append(f'years positive {ypos}/6; pairs positive {sum(v > 0 for v in pt)}/7; days traded {s3["days"]}')
    L.append('GATES ' + ' '.join(f'{k}:{"pass" if v else "FAIL"}' for k, v in g.items()) + f'  -> {"ALL PASS" if all(g.values()) else "FAILS"}')
    owner = bool(n >= 200 and s3['win'] >= 70 and s3['win'] - s3['be'] >= 5 and s8['pips'] > 0)
    L.append(f'owner target (win>=70, BE+5, net>0 at 0.8, n>=200): {"met" if owner else "NOT met"}')
    row = dict(cell=cell, purpose='primary', n=n, win=s3['win'], be=s3['be'], net03=s3['pips'], net08=s8['pips'],
               net15=S[1.5]['pips'], t=s3['t'], note='gates failed: ' + ' '.join(k for k, v in g.items() if not v))
    return L, g, row


def led(D, r, purpose, note=''):
    s = [stats(D, r.traded(), r.q, c) for c in COSTS]
    return dict(cell=f'{r.j["model"]} {r.j["shape"]} {r.j["control"]}', purpose=purpose, n=s[0]['n'], win=s[0]['win'], be=s[0]['be'],
                net03=s[0]['pips'], net08=s[1]['pips'], net15=s[2]['pips'], t=s[0]['t'], note=note)


def synth():
    L, rows = [], []
    res = {}
    for name in ['plant0'] + [f'rw{i}' for i in range(10)]:
        cache = C.CACHE / name
        if not (cache / 'pred' / 'GBM_S10_real.json').exists():
            continue
        D = wf.Data.__new__(wf.Data)
        M = np.load(cache / 'meta.npz')
        D.M = {k: M[k] for k in M.files}
        D.t = D.M['t']
        D.year = C.year_of_min(D.t)
        for m in MODELS:
            r = Run(D, f'{m}_S10_real', cache)
            s, s8 = stats(D, r.traded(), 0), stats(D, r.traded(), 0, 0.8)
            t5 = stats(D, r.z['top5'], 0)
            rows_, p = r.z['rows'], r.z['p'].astype(float)
            a = auc(p, (D.M['pips'][rows_, 0] - 0.3 > 0) * 1.0)
            ny = sum(fo['chosen_q'] is not None for fo in r.j['folds'].values())
            L.append(f'{name:<7} {m}: years traded {ny}/6 n {s["n"]} win {f(s["win"], 1, False)} BE {f(s["be"], 1, False)} '
                     f'net.3 {f(s["pips"])} net.8 {f(s8["pips"])} t {f(s["t"])} | top5 n {t5["n"]} R {f(t5["R"], 3)} t {f(t5["t"])} | AUC {a:.4f}')
            res[(name, m)] = (s, t5, a)
            lr = led(D, r, 'leak test L7' if name.startswith('plant') else 'leak test L6', 'synthetic data ' + name)
            rows.append(lr)
    for m in MODELS:
        rw = [res[(f'rw{i}', m)] for i in range(10) if (f'rw{i}', m) in res]
        ok = sum((s['n'] == 0) or not (s['t'] >= 2) for s, _, _ in rw)
        ok5 = sum(not (t5['t'] >= 2) for _, t5, _ in rw)
        L.append(f'L6 {m}: t<2 (or no trade) in {ok}/{len(rw)} runs; forced top-5% t<2 in {ok5}/{len(rw)} -> {"PASS" if ok >= 9 and len(rw) == 10 else "FAIL"}')
        if ('plant0', m) in res:
            s = res[('plant0', m)][0]
            L.append(f'L7 {m}: planted edge t = {f(s["t"])} on n {s["n"]} -> {"PASS" if s["n"] and s["t"] > 3 else "FAIL"}')
    print('\n'.join(L))
    (OUT / 'synth.txt').write_text('\n'.join(L) + '\n')
    ledger(rows)


def l3():
    D = wf.Data(C.CACHE)
    L, rows = [], []
    for m in MODELS:
        for sh in SHAPES:
            a = []
            for x in ('real', 'shift1', 'shift30'):
                tag = f'{m}_{sh}_{x}'
                r = Run(D, tag)
                p, ids = r.z['p'].astype(float), r.z['rows']
                y = (D.M['pips'][ids, r.q] - 0.3 > 0) * 1.0
                a.append((auc(p, y), within_auc(D, ids, p, y)))
            keep = (a[1][0] - .5) / (a[0][0] - .5) if a[0][0] > .5 else np.nan
            verdict = 'PASS (AUC not above 0.51, rule not triggered)' if a[0][0] <= 0.51 else ('PASS' if keep >= .5 else 'FAIL')
            L.append(f'L3 {m} {sh}: AUC real {a[0][0]:.4f} / 1 bar older {a[1][0]:.4f} / 1 slot older {a[2][0]:.4f}; '
                     f'within-group {a[0][1]:.4f} / {a[1][1]:.4f} / {a[2][1]:.4f}; kept {keep:.2f} -> {verdict}')
            rows.append(dict(cell=f'{m} {sh}', purpose='leak test L3', note=f'AUC only: {a[0][0]:.4f}/{a[1][0]:.4f}/{a[2][0]:.4f}'))
    print('\n'.join(L))
    (OUT / 'l3.txt').write_text('\n'.join(L) + '\n')
    ledger(rows)


def main(leak_ok):
    D = wf.Data(C.CACHE)
    L = ['TRACK A development walk-forward, test years 2018-2023. No row dated 2024 or later.',
         '2022-23 and parts of 2024-26 were seen in earlier studies of other rules; gotobi is known on all of 2015-23.']
    rows, summary = [], []
    for m in MODELS:
        for sh in SHAPES:
            real = Run(D, f'{m}_{sh}_real')
            tm = Run(D, f'{m}_{sh}_time')
            shufs = [Run(D, Path(p).stem) for p in sorted(glob.glob(str(C.CACHE / 'pred' / f'{m}_{sh}_shuf*.json')))]
            lines, g, row = cell_report(D, real, tm, shufs, leak_ok)
            L += lines
            rows.append(row)
            rows.append(led(D, tm, 'control'))
            rows += [led(D, r, 'control') for r in shufs]
            s3 = stats(D, real.traded(), real.q)
            s8 = stats(D, real.traded(), real.q, 0.8)
            s15 = stats(D, real.traded(), real.q, 1.5)
            summary.append(f'{m} {sh:<4} {s3["n"]:>6} {s3["n"] / 72:>6.1f} {f(s3["win"], 1, False):>5} {f(s3["be"], 1, False):>5} '
                           f'{f(s3["pips"]):>7} {f(s8["pips"]):>7} {f(s15["pips"]):>7} {f(s3["R"], 3):>7} {f(s3["t"]):>6} '
                           f'{f(s3["dd"], 0, False):>6} {f(s3["worst"], 0):>6}  fail:{",".join(k for k, v in g.items() if not v)}')
    L.insert(2, '\nSUMMARY\ncell      n  /month win%   BE%  net.3   net.8   net1.5   R.3     t  maxDD  worst\n' + '\n'.join(summary))
    (OUT / 'report.txt').write_text('\n'.join(L) + '\n')
    ledger(rows)
    print('\n'.join(L))


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'synth':
        synth()
    elif what == 'l3':
        l3()
    else:
        main(sys.argv[2] == 'leakpass')
