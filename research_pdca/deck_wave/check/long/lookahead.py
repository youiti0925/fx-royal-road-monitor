"""先を見ていないか。判断の時から後の1分足を乱数の動きに替えて、study の long がその時まで同じ行を出すか。4つの時。使い方: python lookahead.py studyの出力/long"""
import sys, os
os.environ.setdefault("OMP_NUM_THREADS", "1"); sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "code")); import data as D, long as LG
G = Path(sys.argv[1]); rng = np.random.default_rng(31415); m = D.read_m1("USDJPY")
for what, l, tag in (("入り", "H4-M15", "06_one"), ("入り", "H1-M5", "06_both"), ("場面", "H4-M15", "06_both"), ("場面", "H1-M5", "06_one")):
    ht, lt = l.split("-"); w, nd = tag.split("_"); g = pd.read_pickle(G / f"USDJPY_{l}_{tag}{'_scenes' if what == '場面' else ''}.pkl"); p = g[(g.time > "2023-01-01")]; p = p[p.group == "A"] if what == "入り" else p; T = pd.Timestamp(p.time.iloc[int(rng.integers(len(p)))])
    z = m[m.t < T + pd.Timedelta("20D")].copy(); f = (z.t >= T).values; n = int(f.sum()); last = z.c.values[~f][-1]; c = last + np.cumsum(rng.normal(0, .06, n)); o = np.r_[last, c[:-1]]
    for a, y in (("o", o), ("c", c), ("h", np.maximum(o, c) + .04 * rng.random(n)), ("l", np.minimum(o, c) - .04 * rng.random(n)), ("ac", c + .01)): z.loc[f, a] = y
    mk = D.Market(m1=z.reset_index(drop=True)); t = LG.find(mk, ht, lt, w, nd)[0] if what == "入り" else LG.find_both(mk, ht, lt, w, nd); k = ["time", "side", "group", "etype"] if what == "入り" else ["b", "kind", "q_h1", "q_l1", "q_h2", "q_l2"]
    cut = lambda d: d[d.time <= str(T)].sort_values(k, kind="stable").reset_index(drop=True); x, y = cut(g), cut(t); bad = []
    if len(x) == len(y):
        for c_ in [c_ for c_ in x if c_ in y]:
            try: pd.testing.assert_series_equal(x[c_], y[c_], check_dtype=False, atol=1e-6, rtol=0)
            except AssertionError: bad.append(c_)
    print(what, l, tag, T, "その時までの行", len(x), len(y), "その時の行がある", str(T) in set(y.time), "列", len(x.columns), "違う列", bad, flush=True)
