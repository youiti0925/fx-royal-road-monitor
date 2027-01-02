"""Post-run checks: position limits of traded rows (plain Python) and the literal SHUF distribution."""
import numpy as np, glob, json
from pathlib import Path
import wf, cload as C, report as R
D = wf.Data(C.CACHE); M = D.M
for m in ('LOG', 'GBM'):
    for sh in R.SHAPES:
        r = R.Run(D, f'{m}_{sh}_real'); ids = r.traded(); q = r.q
        if not len(ids): continue
        o = ids[np.lexsort((D.t[ids],))]
        openpos = []; bad = 0
        for i in o:
            t = D.t[i]; p = C.PAIRS[M['pair'][i]]; s = M['side'][i]
            openpos = [x for x in openpos if x[2] >= t]
            cur = {p[:3]: s, p[3:]: -s}
            bad += any(x[0] == p for x in openpos) or len(openpos) >= 3
            bad += any(sum(1 for x in openpos if x[3].get(c) == v) >= 2 for c, v in cur.items())
            openpos.append((p, s, M['exit'][i, q], cur))
        print(m, sh, 'trades', len(ids), 'position-limit violations', bad, 'decision dates', np.datetime64(int(D.t[ids].min()), 'm'), np.datetime64(int(D.t[ids].max()), 'm'))
    r = R.Run(D, f'{m}_S10_real'); cell = R.stats(D, r.traded(), 0)
    lit = [R.stats(D, R.Run(D, Path(f).stem).traded(), 0) for f in sorted(glob.glob(str(C.CACHE / 'pred' / f'{m}_S10_shuf*.json')))]
    big = [s for s in lit if s['n'] >= 600]
    print(m, 'S10 literal SHUF: cell R %.3f n %d; of %d runs, %d traded, %d have mean R >= cell; runs with n>=600: %d, of which >= cell: %d' % (
        cell['R'], cell['n'], len(lit), sum(s['n'] > 0 for s in lit), sum(s['n'] > 0 and s['R'] >= cell['R'] for s in lit), len(big), sum(s['R'] >= cell['R'] for s in big)))
    print('  runs (n, R, t):', [(s['n'], round(s['R'], 3), round(s['t'], 2)) for s in lit if s['n']])
# importance, descriptive
