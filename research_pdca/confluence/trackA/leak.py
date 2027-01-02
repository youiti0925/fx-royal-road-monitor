"""Leakage and label tests. Usage: leak.py labels | l12 <part> <nparts> | l8 | l5"""
import sys, json, time, glob
import numpy as np
import pandas as pd
import cload as C, feats, labels
from build import load_all


def flat(F, rows):
    return np.hstack([feats.side_matrix(F[p], s, rows) for p in C.PAIRS for s in (1, -1)])


def l12(part, nparts):
    m1s = load_all()
    slot = C.slot_grid()
    full = feats.build_all(m1s, slot)
    rng = np.random.default_rng(C.SEED)
    lo = np.searchsorted(slot, np.datetime64('2016-06-01', 'm').astype(np.int64))
    cuts = slot[np.sort(rng.choice(np.arange(lo, len(slot) - 10), 40, replace=False))] + rng.integers(0, 30, 40)
    bad = {'truncate': 0, 'scramble': 0}
    worst = {'truncate': 0.0, 'scramble': 0.0}
    nmin = 0
    for n in range(part, 40, nparts):
        cut = int(cuts[n])
        last = np.searchsorted(slot, cut, 'right')
        rows = np.arange(last - 5, last)
        i0 = np.searchsorted(slot, (cut // 1440 - 60) * 1440)
        sub = slot[i0:(last // 33 + 1) * 33]
        a = flat(full, rows)
        for mode in ('truncate', 'scramble'):
            d = {}
            for p in C.PAIRS:
                m = m1s[p]
                k = np.searchsorted(m['t'], cut)
                if mode == 'truncate':
                    d[p] = {c: v[:k] for c, v in m.items()}
                else:
                    r = np.random.default_rng(C.SEED + n)
                    x = {'t': m['t']}
                    nk = len(m['t']) - k
                    base = m['bc'][k - 1] * np.exp(np.cumsum(r.normal(0, 3e-4, nk)))
                    o = base * np.exp(r.normal(0, 2e-4, nk))
                    c = base * np.exp(r.normal(0, 2e-4, nk))
                    h = np.maximum(o, c) * (1 + abs(r.normal(0, 2e-4, nk)))
                    l = np.minimum(o, c) * (1 - abs(r.normal(0, 2e-4, nk)))
                    sp = r.uniform(0, 5, nk) * C.pip(p)
                    for key, v in zip(C.COLS, (o, h, l, c, o + sp, h + sp, l + sp, c + sp)):
                        x[key] = np.r_[m[key][:k], v]
                    d[p] = x
            F = feats.build_all(d, sub)
            b = flat(F, rows - i0)
            same_nan = (np.isnan(a) == np.isnan(b))
            diff = np.abs(np.nan_to_num(a) - np.nan_to_num(b))
            cnt = int((~same_nan).sum() + (diff > 1e-6).sum())
            worst[mode] = max(worst[mode], float(diff.max()))
            if cnt:
                bad[mode] += 1
                nm = feats.names(F[C.PAIRS[0]])[0]
                cols = np.unique(np.where(~same_nan | (diff > 1e-6))[1] % len(nm))
                print('FAIL', mode, n, cut, cnt, [nm[i] for i in cols][:20], flush=True)
        nmin += 1
    print('L1/L2 part', part, 'cuts', nmin, 'failed cuts', bad, 'max abs diff', worst, flush=True)


def py_label(m, t, slot, U, pip, tg, side, TNY):
    """Second implementation in plain Python."""
    i = int(np.searchsorted(t, slot + 1))
    if i >= len(t) or t[i] > slot + 5:
        return None
    entry = m['ao'][i] if side > 0 else m['bo'][i]
    T = min(int(t[i]) + 480, TNY)
    x = 'b' if side > 0 else 'a'
    o, h, l, c = m[x + 'o'], m[x + 'h'], m[x + 'l'], m[x + 'c']
    stop, tgt = entry - side * U, entry + side * tg * U
    while i < len(t) and t[i] < T:
        adverse = l[i] if side > 0 else h[i]
        good = h[i] if side > 0 else l[i]
        if (adverse - stop) * side <= 0:
            gapped = (o[i] - stop) * side < 0
            return side * ((o[i] if gapped else stop) - entry) / pip
        if (good - tgt) * side >= 0:
            return side * (tgt - entry) / pip
        i += 1
    px = o[i] if (i < len(t) and t[i] - T <= 60) else c[i - 1]
    return side * (px - entry) / pip


def check_labels():
    m1s = load_all()
    slot = C.slot_grid()
    M = np.load(C.CACHE / 'meta.npz')
    rng = np.random.default_rng(C.SEED)
    sel = rng.choice(len(M['t']), 2000, replace=False)
    nbad = 0
    U = {p: 0.25 * feats.atr_d1_at(m1s[p], slot) for p in C.PAIRS}
    for r in sel:
        p = C.PAIRS[M['pair'][r]]
        ts = int(M['t'][r])
        si = int(M['si'][r])
        day = pd.Timestamp(np.datetime64(ts, 'm'))
        tny = pd.Timestamp(day.date()).tz_localize('America/New_York') + pd.Timedelta(hours=16, minutes=30)
        tny = int(tny.tz_convert('UTC').tz_localize(None).to_datetime64().astype('datetime64[m]').astype(np.int64))
        for q, tg in enumerate((1.0, 1.5, 0.7)):
            v = py_label(m1s[p], m1s[p]['t'], ts, U[p][si], C.pip(p), tg, int(M['side'][r]), tny)
            if v is None or abs(v - M['pips'][r, q]) > 1e-6:
                nbad += 1
    print('label second implementation: 2000 rows x 3 shapes, mismatches', nbad, flush=True)
    for q, s in enumerate(labels.SHAPES):
        tot, n, totR = 0.0, 0, 0.0
        for p in C.PAIRS:
            L = labels.labels(m1s[p], p, slot, mid=True)
            v = L['pips'][:, :, q]
            ok = np.isfinite(v).all(1)
            tot += v[ok].sum()
            totR += (v[ok] / L['U'][ok, None]).sum()
            n += v[ok].size
        print(f'mid-price gross, both sides, {s}: mean {tot / n:+.4f} pips, {totR / n:+.5f} R over {n} rows', flush=True)


def l8():
    worst = 0
    for f in glob.glob(str(C.CACHE / '**/*'), recursive=True):
        if f.endswith('.parquet'):
            mx = int(pd.read_parquet(f, columns=['t'])['t'].max())
        elif f.endswith('meta.npz'):
            z = np.load(f)
            mx = int(max(z['t'].max(), z['exit'].max()))
        elif f.endswith('.npz') and '/lab_' in f:
            mx = int(np.load(f)['exit'].max())
        else:
            continue
        worst = max(worst, mx)
        print('L8', f.replace(str(C.CACHE) + '/', ''), 'max', np.datetime64(mx, 'm'), 'PASS' if mx < C.LOCK else 'FAIL')
    print('L8 overall', 'PASS' if worst < C.LOCK else 'FAIL', 'max', np.datetime64(worst, 'm'))


if __name__ == '__main__':
    t0 = time.time()
    if sys.argv[1] == 'l12':
        l12(int(sys.argv[2]), int(sys.argv[3]))
    elif sys.argv[1] == 'labels':
        check_labels()
    else:
        l8()
    print('sec', time.time() - t0)
