"""Build caches: M1, labels, features, dataset. `build.py main` | `build.py shift1` | `build.py shift30`."""
import sys, time, json
import numpy as np
import pandas as pd
import cload as C, feats, labels


def load_all():
    return {p: C.load_m1(p) for p in C.PAIRS}


def build_labels(m1s, slot, out):
    for p in C.PAIRS:
        L = labels.labels(m1s[p], p, slot)
        np.savez(out / f'lab_{p}.npz', **L)


def valid_rows(out, slot):
    """Rows: (slot index, pair index, side), ordered by pair, side, slot."""
    si, pi, sd = [], [], []
    for k, p in enumerate(C.PAIRS):
        L = np.load(out / f'lab_{p}.npz')
        ok = np.isfinite(L['pips'][:, :, :]).all((1, 2))
        ok &= slot >= np.datetime64('2015-07-01', 'm').astype(np.int64)
        r = np.flatnonzero(ok)
        for s in (0, 1):
            si.append(r)
            pi.append(np.full(len(r), k, np.int8))
            sd.append(np.full(len(r), 1 if s == 0 else -1, np.int8))
    return np.concatenate(si), np.concatenate(pi), np.concatenate(sd)


def build_dataset(m1s, slot, out, shift=0, rows=None):
    F = feats.build_all(m1s, slot, shift)
    si, pi, sd = rows if rows else valid_rows(out, slot)
    nm, bl = feats.names(F[C.PAIRS[0]])
    X = np.empty((len(si), len(nm)), np.float32)
    for k, p in enumerate(C.PAIRS):
        for s in (1, -1):
            m = np.flatnonzero((pi == k) & (sd == s))
            X[m] = feats.side_matrix(F[p], s, si[m])
    np.save(out / ('X.npy' if not shift else f'X_shift{shift}.npy'), X)
    json.dump(dict(names=nm, blocks=bl), open(out / 'cols.json', 'w'))
    return X


def build_meta(slot, out):
    si, pi, sd = valid_rows(out, slot)
    n = len(si)
    M = dict(t=slot[si], si=si, pair=pi, side=sd)
    keys3 = ['pips', 'pips_d1', 'exit', 'reason', 'sp_out']
    for k in keys3:
        M[k] = None
    U = np.empty(n)
    sp_in = np.empty(n)
    for k, p in enumerate(C.PAIRS):
        L = np.load(out / f'lab_{p}.npz')
        for s, sv in enumerate((1, -1)):
            m = np.flatnonzero((pi == k) & (sd == sv))
            r = si[m]
            for key in keys3:
                a = L[key][r, s]
                if M[key] is None:
                    M[key] = np.empty((n, 3), a.dtype)
                M[key][m] = a
            U[m] = L['U'][r]
            sp_in[m] = L['sp_in'][r, s]
    M['U'] = U
    M['sp_in'] = sp_in
    assert M['t'].max() < C.LOCK and M['exit'].max() < C.LOCK
    np.savez(out / 'meta.npz', **M)
    return M


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'main'
    t0 = time.time()
    m1s = load_all()
    print('load', time.time() - t0, flush=True)
    slot = C.slot_grid()
    out = C.CACHE
    if what == 'main':
        build_labels(m1s, slot, out)
        print('labels', time.time() - t0, flush=True)
        M = build_meta(slot, out)
        print('rows', len(M['t']), flush=True)
        X = build_dataset(m1s, slot, out)
        print('X', X.shape, time.time() - t0, flush=True)
    else:
        shift = int(what.replace('shift', ''))
        build_dataset(m1s, slot, out, shift)
        print('done', time.time() - t0, flush=True)
