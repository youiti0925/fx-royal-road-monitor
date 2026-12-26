"""Walk-forward. Usage: wf.py MODEL SHAPE CONTROL [--cache DIR] [--xfile X_shift1.npy] [--tag T]
CONTROL: real | time | shufNN"""
import sys, json, time, argparse
from pathlib import Path
import numpy as np
from numba import njit
import cload as C

SHAPE_Q = {'S10': 0, 'S15': 1, 'S07': 2}
TG = [1.0, 1.5, 0.7]
QS = [0.10, 0.05, 0.02, 0.01, 0.005]
CGRID = [0.0003, 0.003, 0.03]
TREES = [100, 300]
MINIT = lambda s: int(np.datetime64(s, 'm').astype(np.int64))
# currency ids USD0 EUR1 GBP2 AUD3 JPY4
BASE_C = np.array([0, 1, 2, 3, 1, 2, 3])
QUOTE_C = np.array([4, 0, 0, 0, 4, 4, 4])


def purge_cutoff(year):
    d = np.busday_offset(np.datetime64(f'{year}-01-01'), -5, roll='forward')
    return int(d.astype('datetime64[m]').astype(np.int64))


def latest_exit(t):
    return t + 5 + 480 + 60


@njit(cache=False)
def _sim(t, pair, side, ex, base_c, quote_c, keep):
    open_until = np.full(7, -1)
    open_side = np.zeros(7)
    for i in range(len(t)):
        now = t[i]
        p = pair[i]
        if open_until[p] >= now:
            continue
        n = 0
        cnt_b = 0
        cnt_q = 0
        db = side[i]
        dq = -side[i]
        for k in range(7):
            if open_until[k] >= now:
                n += 1
                s = open_side[k]
                if base_c[k] == base_c[p] and s == db:
                    cnt_b += 1
                if quote_c[k] == base_c[p] and -s == db:
                    cnt_b += 1
                if base_c[k] == quote_c[p] and s == dq:
                    cnt_q += 1
                if quote_c[k] == quote_c[p] and -s == dq:
                    cnt_q += 1
        if n >= 3 or cnt_b >= 2 or cnt_q >= 2:
            continue
        open_until[p] = ex[i]
        open_side[p] = side[i]
        keep[i] = True


def simulate(rows, edge, cut, t, pair, side, ex):
    """rows: global row ids; edge/ex aligned to rows. Returns positions in `rows` that are traded."""
    cand = np.flatnonzero(edge >= cut)
    if len(cand) == 0:
        return cand
    g = rows[cand]
    order = np.lexsort((-edge[cand], t[g]))
    cand, g = cand[order], g[order]
    keep = np.zeros(len(cand), bool)
    _sim(t[g], pair[g].astype(np.int64), side[g].astype(np.float64), ex[cand], BASE_C, QUOTE_C, keep)
    return cand[keep]


def cl_t(x, cl):
    n = len(x)
    if n < 2:
        return np.nan
    _, inv = np.unique(cl, return_inverse=True)
    G = inv.max() + 1
    if G < 2:
        return np.nan
    e = np.bincount(inv, weights=x - x.mean())
    se = np.sqrt(G / (G - 1) * np.sum(e ** 2)) / n
    return x.mean() / se if se > 0 else np.nan


def both_t(x, t):
    d = t // 1440
    a, b = cl_t(x, d), cl_t(x, C.week_of_day(d))
    if np.isnan(a) or np.isnan(b):
        return np.nan
    return a if abs(a) < abs(b) else b


def overlap_weights(t, ex, pair, side):
    w = np.empty(len(t))
    key = pair.astype(np.int64) * 2 + (side > 0)
    for k in np.unique(key):
        m = np.flatnonzero(key == k)
        s = t[m] + 1
        e = ex[m]
        started = np.searchsorted(np.sort(s), e, 'right')
        ended = np.searchsorted(np.sort(e), s, 'left')
        w[m] = 1.0 / np.maximum(started - ended, 1)
    return w


def wlogloss(p, y, w):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return float(-np.sum(w * (y * np.log(p) + (1 - y) * np.log(1 - p))) / w.sum())


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def sig(z):
    return 1 / (1 + np.exp(-z))


def platt(z, y, w):
    A = np.c_[z, np.ones_like(z)]
    b = np.array([1.0, 0.0])
    for _ in range(50):
        p = sig(A @ b)
        g = A.T @ (w * (p - y))
        H = (A * (w * p * (1 - p))[:, None]).T @ A + 1e-9 * np.eye(2)
        step = np.linalg.solve(H, g)
        b -= step
        if np.abs(step).max() < 1e-8:
            break
    return b


# ---------- logistic ----------
class Prep:
    CAT = {'slot': (33, 0), 'weekday': (5, 0), 'pair': (7, 0)}

    def __init__(self, X, rows, names, blocks):
        self.num = [i for i, n in enumerate(names) if n not in self.CAT]
        self.cat = [(i, self.CAT[n][0]) for i, n in enumerate(names) if n in self.CAT]
        self.blocks = []
        for b in dict.fromkeys(blocks):
            ix = [k for k, i in enumerate(self.num) if blocks[i] == b]
            if ix:
                self.blocks.append(ix)
        nn = len(self.num)
        self.lo, self.hi, self.mu, self.sd = (np.zeros(nn, np.float32) for _ in range(4))
        sub = rows[::max(1, len(rows) // 200000)]
        S = np.asarray(X[sub])
        for k, i in enumerate(self.num):
            v = S[:, i]
            v = v[np.isfinite(v)]
            if len(v) == 0:
                self.sd[k] = 1
                continue
            lo, hi = np.quantile(v, [0.005, 0.995])
            v = np.clip(v, lo, hi)
            self.lo[k], self.hi[k], self.mu[k] = lo, hi, v.mean()
            self.sd[k] = v.std() if v.std() > 1e-6 else 1

    def __call__(self, X, rows):
        A = np.asarray(X[rows])
        nn = len(self.num)
        nc = sum(c for _, c in self.cat)
        Z = np.zeros((len(rows), 1 + nn + len(self.blocks) + nc), np.float32)
        Z[:, 0] = 1
        V = A[:, self.num]
        miss = np.isnan(V)
        V = (np.clip(V, self.lo, self.hi) - self.mu) / self.sd
        V[miss] = 0
        Z[:, 1:1 + nn] = V
        for j, ix in enumerate(self.blocks):
            Z[:, 1 + nn + j] = miss[:, ix].any(1)
        off = 1 + nn + len(self.blocks)
        for i, c in self.cat:
            v = np.clip(A[:, i].astype(int), 0, c - 1)
            Z[np.arange(len(rows)), off + v] = 1
            off += c
        return Z


def fit_log(Z, y, w, Cval, b0=None, chunk=50000):
    d = Z.shape[1]
    b = np.zeros(d) if b0 is None else b0.copy()
    pen = np.full(d, 1.0 / Cval)
    pen[0] = 0
    for it in range(30):
        g = pen * b
        H = np.diag(pen + 1e-8)
        bf = b.astype(np.float32)
        for s in range(0, len(y), chunk):
            z = Z[s:s + chunk]
            p = sig((z @ bf).astype(np.float64))
            ww = w[s:s + chunk]
            g += z.T @ (ww * (p - y[s:s + chunk])).astype(np.float32)
            zz = z * np.sqrt(ww * p * (1 - p)).astype(np.float32)[:, None]
            H += zz.T @ zz
        step = np.linalg.solve(H, g)
        m = np.abs(step).max()
        if m > 2:
            step *= 2 / m
        b -= step
        if m < 1e-3:
            break
    return b


def predict_log(prep, X, rows, b, chunk=100000):
    bf = b.astype(np.float32)
    return np.concatenate([sig((prep(X, rows[s:s + chunk]) @ bf).astype(np.float64))
                           for s in range(0, len(rows), chunk)])


def fit_gbm(X, cols, rows, y, w):
    import lightgbm as lgb
    A = np.asarray(X[rows])[:, cols]
    ds = lgb.Dataset(A, y, weight=w, free_raw_data=True)
    par = dict(objective='binary', learning_rate=0.03, num_leaves=15, min_data_in_leaf=2000,
               feature_fraction=0.5, bagging_fraction=0.5, bagging_freq=1, lambda_l2=50.0,
               deterministic=True, force_row_wise=True, seed=C.SEED, num_threads=1, verbosity=-1)
    return lgb.train(par, ds, num_boost_round=max(TREES))


class Data:
    def __init__(self, cache, xfile='X.npy'):
        self.cache = Path(cache)
        M = np.load(self.cache / 'meta.npz')
        self.M = {k: M[k] for k in M.files}
        assert self.M['t'].max() < C.LOCK and self.M['exit'].max() < C.LOCK
        self.X = np.load(self.cache / xfile, mmap_mode='r')
        j = json.load(open(self.cache / 'cols.json'))
        self.names, self.blocks = j['names'], j['blocks']
        self.t = self.M['t']
        self.year = C.year_of_min(self.t)


def shuffled_source(D, seed):
    """Row -> source row: whole weeks permuted within each calendar year (same weekday, slot, pair,
    side). -1 where the source does not exist."""
    t = D.t
    day = t // 1440
    week = C.week_of_day(day)
    rest = ((day + 3) % 7) * 100000 + (t % 1440) * 10 + D.M['pair'].astype(np.int64)
    rest = rest * 2 + (D.M['side'] > 0)
    code = week * 10 ** 7 + rest
    order = np.argsort(code)
    sc = code[order]
    rng = np.random.default_rng([C.SEED, seed])
    newweek = week.copy()
    for y in np.unique(D.year):
        m = np.flatnonzero(D.year == y)
        u, inv = np.unique(week[m], return_inverse=True)
        newweek[m] = rng.permutation(u)[inv]
    want = newweek * 10 ** 7 + rest
    k = np.minimum(np.searchsorted(sc, want), len(sc) - 1)
    return np.where(sc[k] == want, order[k], -1)


def run(model, shape, control, cache=C.CACHE, xfile='X.npy', tag=None, log=True):
    t0 = time.time()
    q = SHAPE_Q[shape]
    D = Data(cache, xfile)
    M, t = D.M, D.t
    pair, side = M['pair'], M['side']
    U = M['U']
    n = len(t)
    pips = M['pips'][:, q]
    ex_true = M['exit'][:, q]
    valid = np.ones(n, bool)
    # outcomes used for fitting, selection and threshold
    f_pips, f_ex, f_U = pips, ex_true, U
    if control.startswith('shuf'):
        src = shuffled_source(D, int(control[4:]))
        valid = src >= 0
        s = np.where(valid, src, 0)
        f_pips, f_U = pips[s], U[s]
        f_ex = ex_true[s] + (C.week_of_day(t // 1440) - C.week_of_day(t[s] // 1440)) * 7 * 1440
    y = (f_pips - 0.3 > 0).astype(np.float64)
    R08 = (f_pips - 0.8) / f_U
    cols = list(range(len(D.names)))
    if control == 'time':
        cols = [i for i, b in enumerate(D.blocks) if b == 'clock']
    names = [D.names[i] for i in cols]
    blocks = [D.blocks[i] for i in cols]

    class XV:  # column view
        def __getitem__(_, rows):
            return np.asarray(D.X[rows])[:, cols] if len(cols) < len(D.names) else np.asarray(D.X[rows])
    X = XV()
    hps = CGRID if model == 'LOG' else TREES
    preds, rows_of, audit = {}, {}, {}
    for K in range(2016, 2024):
        start = MINIT(f'{K}-01-01')
        cutoff = purge_cutoff(K)
        tr = np.flatnonzero(valid & (latest_exit(t) < cutoff))
        te = np.flatnonzero(D.year == K)
        assert latest_exit(t[tr]).max() < cutoff < start and f_ex[tr].max() < start and t[tr].max() < cutoff
        audit[K] = dict(train_rows=len(tr), train_max_latest_exit=str(np.datetime64(int(latest_exit(t[tr]).max()), 'm')),
                        train_max_actual_exit=str(np.datetime64(int(f_ex[tr].max()), 'm')),
                        purge_cutoff=str(np.datetime64(cutoff, 'm')), test_start=f'{K}-01-01')
        w = overlap_weights(t[tr], f_ex[tr], pair[tr], side[tr])
        if model == 'LOG':
            prep = Prep(X, tr, names, blocks)
            Z = prep(X, tr)
            b = None
            out = []
            for Cv in CGRID:
                b = fit_log(Z, y[tr], w, Cv, b)
                out.append(predict_log(prep, X, te, b))
            del Z
        else:
            import lightgbm as lgb
            bst = fit_gbm(D.X, cols, tr, y[tr], w)
            A = X[te]
            out = [bst.predict(A, num_iteration=k, num_threads=1) for k in TREES]
            del A
        preds[K] = np.array(out)
        rows_of[K] = te
        print(f'  {model} {shape} {control} K={K} train {len(tr)} {time.time() - t0:.0f}s', flush=True)

    folds = {}
    test_rows, test_p, test_edge, traded, top5 = [], [], [], [], []
    for Y in range(2018, 2024):
        inner = np.concatenate([rows_of[Y - 2], rows_of[Y - 1]])
        Pin = np.concatenate([preds[Y - 2], preds[Y - 1]], 1)
        ok = valid[inner]
        inner, Pin = inner[ok], Pin[:, ok]
        w = overlap_weights(t[inner], f_ex[inner], pair[inner], side[inner])
        ll = [wlogloss(Pin[h], y[inner], w) for h in range(len(hps))]
        h = int(np.argmin(ll))
        ab = platt(logit(Pin[h]), y[inner], w)
        p_in = sig(ab[0] * logit(Pin[h]) + ab[1])
        edge_in = p_in - (1 + 0.8 / U[inner]) / (1 + TG[q])
        iy = D.year[inner]
        cuts, stats = [], []
        for frac in QS:
            cut = float(np.quantile(edge_in, 1 - frac))
            x, tt, per = [], [], []
            for yy in (Y - 2, Y - 1):
                m = np.flatnonzero(iy == yy)
                k = m[simulate(inner[m], edge_in[m], cut, t, pair, side, f_ex[inner[m]])]
                per.append(len(k))
                x.append(R08[inner[k]])
                tt.append(t[inner[k]])
            x, tt = np.concatenate(x), np.concatenate(tt)
            cuts.append(cut)
            stats.append(dict(q=frac, cut=cut, n=per, mean_R08=float(x.mean()) if len(x) else None,
                              t_day=float(cl_t(x, tt // 1440))))
        elig = [s for s in stats if min(s['n']) >= 100 and s['mean_R08'] > 0]
        chosen = max(elig, key=lambda s: s['t_day']) if elig else None
        te = rows_of[Y]
        p = sig(ab[0] * logit(preds[Y][h]) + ab[1])
        edge = p - (1 + 0.8 / U[te]) / (1 + TG[q])
        if chosen:
            k = simulate(te, edge, chosen['cut'], t, pair, side, ex_true[te])
            traded.append(te[k])
        k5 = simulate(te, edge, cuts[1], t, pair, side, ex_true[te])
        top5.append(te[k5])
        test_rows.append(te)
        test_p.append(p)
        test_edge.append(edge)
        yy = (pips[te] - 0.3 > 0).astype(float)
        base_rate = float(y[inner].mean())
        folds[Y] = dict(hp=hps[h], logloss_inner=ll, platt=ab.tolist(), cuts=cuts, stats=stats,
                        chosen_q=chosen['q'] if chosen else None, chosen_cut=chosen['cut'] if chosen else None,
                        test_logloss=wlogloss(p, yy, np.ones(len(te))),
                        test_logloss_const=wlogloss(np.full(len(te), base_rate), yy, np.ones(len(te))),
                        fit_last_data=audit[Y]['train_max_actual_exit'],
                        calib_last_data=str(np.datetime64(int(f_ex[inner].max()), 'm')),
                        test_start=f'{Y}-01-01', **{'purge_' + k_: v for k_, v in audit[Y].items()})
        assert f_ex[inner].max() < MINIT(f'{Y}-01-01')
        print(f'  fold {Y} hp={hps[h]} q={folds[Y]["chosen_q"]} {time.time() - t0:.0f}s', flush=True)
    tag = tag or f'{model}_{shape}_{control}'
    out = Path(cache) / 'pred'
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / f'{tag}.npz', rows=np.concatenate(test_rows), p=np.concatenate(test_p).astype(np.float32),
             edge=np.concatenate(test_edge).astype(np.float64),
             traded=np.concatenate(traded) if traded else np.zeros(0, np.int64), top5=np.concatenate(top5))
    json.dump(dict(model=model, shape=shape, control=control, xfile=xfile, folds=folds,
                   inner_audit=audit, seconds=time.time() - t0), open(out / f'{tag}.json', 'w'))
    print(f'done {tag} {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('shape')
    ap.add_argument('control')
    ap.add_argument('--cache', default=str(C.CACHE))
    ap.add_argument('--xfile', default='X.npy')
    ap.add_argument('--tag')
    a = ap.parse_args()
    run(a.model, a.shape, a.control, a.cache, a.xfile, a.tag)
