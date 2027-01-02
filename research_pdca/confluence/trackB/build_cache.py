import sys, os, numpy as np, tb
for p in sys.argv[1:]:
    d = tb.build_pair(p)
    os.makedirs(tb.CACHE, exist_ok=True)
    np.savez(os.path.join(tb.CACHE, p + '.npz'), **d)
    print(p, len(d['t']), np.datetime64(int(d['t'].min()), 'm'), np.datetime64(int(d['t'].max()), 'm'))
