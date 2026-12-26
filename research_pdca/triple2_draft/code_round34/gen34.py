"""候補の行と、その足で決まる中身を作ってキャッシュに置く。  python gen34.py <段>"""
import sys, time
sys.dont_write_bytecode = True
import pandas as pd
import s34 as Q

name = sys.argv[1]
T0 = time.time()
K = Q.Book([name])
o = Q.make(K, Q.Ctx(K), name)
Q.SCR.mkdir(parents=True, exist_ok=True)
pd.to_pickle(o, Q.SCR / f"rows_{name}.pkl")
print(name, {k: len(o[k]) for k in ("brk", "nxt", "ret", "dead")}, o["n_break_events"], o["n_retest_events"], round(time.time() - T0))
