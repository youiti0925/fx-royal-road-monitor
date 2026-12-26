import numpy as np, sys, feats, cload as C
from build import load_all
# sensitivity of L1: a deliberate 30-minute look-ahead must be caught by truncation
m1s = load_all(); slot = C.slot_grid()
full = feats.build_all(m1s, slot, -30)
rng = np.random.default_rng(C.SEED); caught = 0
lo = np.searchsorted(slot, np.datetime64('2016-06-01','m').astype(np.int64))
cuts = slot[np.sort(rng.choice(np.arange(lo, len(slot)-10), 10, replace=False))] + rng.integers(0,30,10)
for cut in cuts:
    last = np.searchsorted(slot, cut, 'right'); rows = np.arange(last-5, last)
    i0 = np.searchsorted(slot, (cut//1440-60)*1440); sub = slot[i0:(last//33+1)*33]
    d = {p: {c: v[:np.searchsorted(m['t'], cut)] for c, v in m.items()} for p, m in m1s.items()}
    F = feats.build_all(d, sub, -30)
    a = np.vstack([feats.side_matrix(full[p], 1, rows) for p in C.PAIRS])
    b = np.vstack([feats.side_matrix(F[p], 1, rows-i0) for p in C.PAIRS])
    caught += bool((np.isnan(a) != np.isnan(b)).any() or (np.abs(np.nan_to_num(a)-np.nan_to_num(b)) > 1e-6).any())
print(f'sensitivity: deliberate 30-minute look-ahead caught at {caught} of 10 cuts')
