"""big_wave/code をそのまま動かして、38回目の表(15分足 22・5分足 44)を点の位置つきで作り直す。"""
import sys
import lib42 as Z
from lib42 import F, Q, pd, np
tf = sys.argv[1]
Z.B.use_pair("USDJPY")
j = Q.load(entry=None if tf == "M5" else tf)
pd.to_pickle(j.rows, Z.SCR / f"rows_base_{tf}.pkl")
d = j.choose(**(Q.OLD if tf == "M15" else {}))
d.to_pickle(Z.SCR / f"r38_{tf}.pkl")
print(tf, len(d), len(Q.scenes(d)))
