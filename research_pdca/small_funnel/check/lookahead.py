"""2つ目の首の読みが先を見ていないか。判断の時より後の1分足を作り物に替え、作った側の m1scan.module("afterR") で作り直し、その時までの行を全部の列で比べる。
使い方: python lookahead.py 作った側の置き場 番号(0〜3)"""
import os, sys, time
sys.dont_write_bytecode = True; os.environ["SF_CACHE"] = sys.argv[1]
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import numpy as np, pandas as pd, m1scan as M
from base import D, CACHE
n = int(sys.argv[2]); lad = (("M15", "M1"), ("M5", "M1"))[n % 2]; full = pd.read_pickle(CACHE / "m1.pkl"); b = pd.read_pickle(CACHE / f"m1d_{lad[0]}_afterR.pkl"); a = pd.read_pickle(CACHE / f"m1d_{lad[0]}_now.pkl")
g = lambda d: d[(d.rr_top >= 2) & (d.pull_over == 0) & (d.news == 0) & (d.fall == 0) & (d.band == 0) & (d.method == "reversal")]; q = g(b); q = q[~q.time.isin(g(a).time) & (q.etype == ("break", "return")[n // 2])]
rng = np.random.default_rng(8800 + n); x = q.iloc[int(rng.integers(len(q)))]; T = pd.Timestamp(x.time); t0 = time.time(); z = full[full.t < T + pd.Timedelta("15D")].copy(); k = (z.t >= T).values; c0 = z.c.values[~k][-1]; w = int(k.sum())
c = c0 + np.cumsum(rng.normal(0, .04, w)); o = np.r_[c0, c[:-1]]
for nm, y in (("o", o), ("c", c), ("h", np.maximum(o, c) + rng.random(w) * .03), ("l", np.minimum(o, c) - rng.random(w) * .03), ("ac", c + .01)): z.loc[k, nm] = y
got = M.module("afterR").find(D.Market("USDJPY", m1=z.reset_index(drop=True)), *lad, None, ("reversal", "line_htf")); A = b[b.method.isin(["reversal", "line_htf"]) & (pd.to_datetime(b.time) <= T)].reset_index(drop=True); B = got[pd.to_datetime(got.time) <= T].reset_index(drop=True)
bad = [col for col in A.columns if col in B and not (len(A) == len(B) and (A[col].fillna("x") == B[col].fillna("x")).all() or (len(A) == len(B) and pd.api.types.is_numeric_dtype(A[col]) and np.allclose(A[col].astype(float), B[col].astype(float), equal_nan=True, atol=1e-6)))]
print(lad, x.etype, x.side, x.pattern, T, "その時までの行", len(A), len(B), "違う列", bad, "| 作り物から出た行", len(got) - len(B), round(time.time() - t0), "秒", flush=True)
