"""先を見ていないかの試験。判断の時から後の1分足を乱数の動きに替えて、study の列を作り直し、元の列と全部同じかを見る。6つの時。使い方: python lookahead.py studyの列 """
import sys, os
os.environ.setdefault("OMP_NUM_THREADS", "1"); sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np, pandas as pd
ST = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ST / "code")); import data as D, ground as G
rng = np.random.default_rng(90210); m = D.read_m1("USDJPY"); names = None
for key, k in (("大4h", 2), ("大1h", 1), ("小", 1), ("15m1m", 2)):
    g = pd.read_pickle(Path(sys.argv[1]) / f"ground_{key}.pkl"); new = list(g.columns[list(g.columns).index("atr_ltf"):]); old = list(g.columns[:list(g.columns).index("atr_ltf")])
    for q in np.sort(rng.choice(np.arange(len(g) // 5, len(g)), k, replace=False)):
        T = pd.Timestamp(g.time.iloc[q]); rows = g[g.time <= str(T)].tail(8); z = m[m.t < T + pd.Timedelta("30D")].copy(); f = (z.t >= T).values; n = int(f.sum()); last = z.c.values[~f][-1]; c = last + np.cumsum(rng.normal(0, .08, n)); o = np.r_[last, c[:-1]]
        for a, y in (("o", o), ("c", c), ("h", np.maximum(o, c) + .05 * rng.random(n)), ("l", np.minimum(o, c) - .05 * rng.random(n)), ("ac", c + .01)): z.loc[f, a] = y
        t = G.Ground(D.Market(m1=z.reset_index(drop=True))).table(rows[old].reset_index(drop=True), {(r.side, r.time) for r in rows.itertuples() if r.axis_b}).reindex(columns=g.columns); bad = []
        for c in new:
            try: pd.testing.assert_series_equal(t[c].reset_index(drop=True), rows[c].reset_index(drop=True), check_dtype=False, atol=1e-9, rtol=0)
            except AssertionError: bad.append(c)
        print(key, T, "行", len(rows), "列", len(new), "違う列", bad, flush=True)
