"""先を見ていないかの試験。判断の時から後の1分足を乱数の動きに替えて、study の行がその時まで同じに出るか。3つの方法で2つずつ。"""
import sys, os
os.environ.setdefault("OMP_NUM_THREADS", "1"); sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "code")); import data as D, slant as SL, tri_slant as TS, both as B
G = Path(sys.argv[1]); rng = np.random.default_rng(577); m = D.read_m1("USDJPY")
for what, ladder in (("slant", "H4-M15"), ("slant", "M15-M5"), ("tri", "H4-M15"), ("tri", "M15-M5"), ("both", "H4-M15"), ("both", "H1-M5")):
    ht, lt = ladder.split("-"); g = pd.read_pickle(G / ("slant" if what == "slant" else what) / (f"USDJPY_{ladder}_ltf.pkl" if what == "slant" else f"USDJPY_{ladder}_base.pkl"))
    if what == "slant": pool = g[(g.period == 60) & (g.reading == "first") & (g.group == "A")]
    elif what == "tri": pool = g[(g.group == "A") & (g.first_plain == 1)]
    else: pool = g[g.kind.isin(B.TRIANGLES)]
    pool = pool[pool.time > "2023-01-01"]; T = pd.Timestamp(pool.time.iloc[int(rng.integers(len(pool)))]); z = m[(m.t < T + pd.Timedelta("20D"))].copy(); f = (z.t >= T).values; n = int(f.sum()); last = z.c.values[~f][-1]; c = last + np.cumsum(rng.normal(0, .06, n)); o = np.r_[last, c[:-1]]
    for a, y in (("o", o), ("c", c), ("h", np.maximum(o, c) + .04 * rng.random(n)), ("l", np.minimum(o, c) - .04 * rng.random(n)), ("ac", c + .01)): z.loc[f, a] = y
    mk = D.Market(m1=z.reset_index(drop=True)); L = mk.bars(lt); e = int(np.searchsorted(L.end, np.datetime64(T))); lo = max(0, e - 1500)
    t = SL.job(None, mk, ht, lt, "ltf", first_bar=lo, last_bar=min(e + 40, len(L.c)), save=False)[0] if what == "slant" else (TS if what == "tri" else B).find(mk, ht, lt, first_bar=lo, last_bar=min(e + 40, len(L.c)))
    lo_t = str(pd.Timestamp(L.end[lo + 200])); cut = lambda d: d[(d.time <= str(T)) & (d.time > lo_t)].reset_index(drop=True)
    x, y = cut(g), cut(t); bad = []
    if len(x) == len(y):
        for c in [c for c in g.columns if c in y]:
            try: pd.testing.assert_series_equal(x[c], y[c], check_dtype=False, atol=1e-6, rtol=0)
            except AssertionError: bad.append(c)
    print(what, ladder, T, "行", len(x), len(y), "その時の行がある", str(T) in set(y.time), "列", len(g.columns), "違う列", bad, "作り直しに無い列", [c for c in g.columns if c not in y], flush=True)
