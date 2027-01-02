"""AFTER results (not in PLAN): D1/D4 again with random bars limited to spread no wider than the entries' 90th pct.
python -B spread_check.py <scratch dir with frames.pkl>"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import entry2 as run
import v2
import numpy as np, pandas as pd

W = v2.World(); Wk = run.Walker(W)
S = {s: run.Side(W, s) for s in (1, -1)}
F = pd.read_pickle(Path(sys.argv[1]) / "frames.pkl")
rows = []
for name in ("D1", "D4"):
    d = F[name][["s", "u", "time", "year", "inval", "ext", "frame"]].copy()
    cap = np.quantile([S[r.s].buf[r.u] for r in d.itertuples()], .9)
    for X in S.values():
        X.filt = lambda n, X=X, old=run.Side.filt: old(X, n) & (X.buf <= cap + 1e-12)
    _, res = run.evaluate(W, S, Wk, name, d, np.random.default_rng(3))
    for y in (1, 2):
        m = (d.year == y).values
        for rd in ("own", "20", "40"):
            real = res[rd][0][m]; rand = res[rd][1][m]
            w = 100 * (real > 0).mean(); rw = 100 * (rand > 0).mean(0)
            rows.append(dict(cand=name, year=y, reading=rd, win=round(w, 1), rand=round(rw.mean(), 1),
                             p=round(float((rw >= w - 1e-9).mean()), 3), spread_cap_pips=round((cap / .01) - 1, 2)))
pd.DataFrame(rows).to_csv(run.HERE / "tables/spread_check.csv", index=False)
print(pd.DataFrame(rows).to_string(index=False))
