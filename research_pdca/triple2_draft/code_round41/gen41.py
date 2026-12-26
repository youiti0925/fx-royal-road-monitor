"""候補の行を作る(決まりはまだ掛けない)。  python gen41.py <組> <base|die_off|kwave3|look_ext|leg>"""
import sys, time
sys.dont_write_bytecode = True
import pandas as pd
import lib41 as G

name, walk = sys.argv[1], sys.argv[2]
T0 = time.time()
K = G.book(name, walk)
o, waves = G.generate(K, name, walk)
(G.SCR / "rows").mkdir(parents=True, exist_ok=True)
pd.to_pickle(dict(rows=o, waves=waves), G.SCR / "rows" / f"gen_{name}_{walk}.pkl")
print(name, walk, {k: len(v) for k, v in o.items()}, len(waves), round(time.time() - T0), flush=True)
