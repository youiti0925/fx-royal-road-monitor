"""L6 random walk and L7 planted edge. Usage: synth.py rw SEED | plant SEED K | calib K
rw: every M1 mid return gets a random sign (same sign for all pairs at the same minute), real spread.
plant: on top, at each decision time the sign of the last 8 h return sets a drift of K*U per minute
until the next decision time."""
import sys, time
from pathlib import Path
import numpy as np
from numba import njit
import cload as C, feats, labels, build


def random_walk(m1s, seed):
    rng = np.random.default_rng([C.SEED, seed])
    lo = min(m['t'][0] for m in m1s.values())
    hi = max(m['t'][-1] for m in m1s.values())
    sign = rng.integers(0, 2, hi - lo + 1).astype(np.int8) * 2 - 1
    out = {}
    for p, d in m1s.items():
        s = sign[d['t'] - lo].astype(float)
        M = {f: np.log((d['b' + f] + d['a' + f]) / 2) for f in 'ohlc'}
        sp = {f: d['a' + f] - d['b' + f] for f in 'ohlc'}
        dc = np.diff(M['c'], prepend=M['c'][0])
        c = M['c'][0] + np.cumsum(s * dc)
        o = c - s * (M['c'] - M['o'])
        up, dn = M['h'] - M['o'], M['o'] - M['l']
        h = np.maximum(o + np.where(s > 0, up, dn), np.maximum(o, c))
        l = np.minimum(o - np.where(s > 0, dn, up), np.minimum(o, c))
        mid = dict(o=np.exp(o), h=np.exp(h), l=np.exp(l), c=np.exp(c))
        hs = dict(o=sp['o'], c=sp['c'], h=np.where(s > 0, sp['h'], sp['l']), l=np.where(s > 0, sp['l'], sp['h']))
        x = {'t': d['t']}
        for side, k in (('b', -0.5), ('a', 0.5)):
            y = {f: mid[f] + k * hs[f] for f in 'ohlc'}
            y['h'] = np.maximum(y['h'], np.maximum(y['o'], y['c']))
            y['l'] = np.minimum(y['l'], np.minimum(y['o'], y['c']))
            for f in 'ohlc':
                x[side + f] = y[f]
        out[p] = x
    return out


@njit(cache=False)
def _drift(t, mc, U, k):
    n = len(t)
    off = np.zeros(n)
    cur = 0.0
    state = 0.0
    lastslot = -1
    j8 = 0
    for i in range(n):
        slot = t[i] // 30
        mod = t[i] % 1440
        if slot != lastslot:
            lastslot = slot
            ts = slot * 30
            while j8 + 1 < i and t[j8 + 1] <= ts - 481:
                j8 += 1
            if i > 0 and mod < 990 and t[j8] <= ts - 481:
                state = np.sign((mc[i - 1] + off[i - 1]) - (mc[j8] + off[j8]))
            elif mod >= 1260:
                state = 0.0
        if mod < 1260 and U[i] > 0:
            cur += state * k * U[i]
        off[i] = cur
    return off


def plant(m1s, k):
    out = {}
    for p, d in m1s.items():
        U = 0.25 * feats.atr_d1_at(d, d['t'])
        off = _drift(d['t'], (d['bc'] + d['ac']) / 2, np.nan_to_num(U), k)
        x = {c: d[c] + off for c in C.COLS}
        x['t'] = d['t']
        assert x['bl'].min() > 0
        out[p] = x
    return out


def build_cache(m1s, name):
    out = C.CACHE / name
    out.mkdir(parents=True, exist_ok=True)
    slot = C.slot_grid()
    build.build_labels(m1s, slot, out)
    build.build_meta(slot, out)
    build.build_dataset(m1s, slot, out)
    return out


def aligned_R(out):
    M = np.load(out / 'meta.npz')
    X = np.load(out / 'X.npy', mmap_mode='r')
    import json
    names = json.load(open(out / 'cols.json'))['names']
    s = np.asarray(X[:, names.index('ret_8h')])
    R = (M['pips'][:, 0] + 0.0) / M['U']
    return float(R[s > 0].mean()), float(R[s < 0].mean())


if __name__ == '__main__':
    t0 = time.time()
    m1s = build.load_all()
    what, seed = sys.argv[1], int(sys.argv[2])
    if what == 'calib':
        d = random_walk({'USDJPY': m1s['USDJPY']}, 0)['USDJPY']
        slot = C.slot_grid()
        for k in [float(a) for a in sys.argv[3:]]:
            m = plant({'USDJPY': d}, k)['USDJPY']
            a = np.searchsorted(m['t'], slot - 1, 'right') - 1
            b = np.searchsorted(m['t'], slot - 481, 'right') - 1
            st = np.sign(m['bc'][np.maximum(a, 0)] - m['bc'][np.maximum(b, 0)])
            L = labels.labels(m, 'USDJPY', slot, mid=True)
            v = L['pips'][:, :, 0] / L['U'][:, None]
            ok = np.isfinite(v).all(1) & (st != 0)
            al = np.where(st > 0, v[:, 0], v[:, 1])[ok]
            print(f'k={k}: aligned-side gross mean {al.mean():+.4f} R over {ok.sum()} slots', flush=True)
    else:
        d = random_walk(m1s, seed)
        name = f'rw{seed}'
        if what == 'plant':
            d = plant(d, float(sys.argv[3]))
            name = f'plant{seed}'
        out = build_cache(d, name)
        print(name, 'built', aligned_R(out), time.time() - t0, flush=True)
