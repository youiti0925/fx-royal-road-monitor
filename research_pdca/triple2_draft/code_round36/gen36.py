"""候補の行を作って一時フォルダに置く。  python gen36.py <whole|leg|w1000> <S1|S6|S4>"""
import sys, time
sys.dont_write_bytecode = True
import pandas as pd
import lib36 as L

kind, name = sys.argv[1], sys.argv[2]
T0 = time.time()
K = L.Book([name], "leg" if kind == "leg" else "whole", look=1000 if kind == "w1000" else L.LOOK)
o = L.make(K.lad[name], L.Ctx(K))
L.SCR.mkdir(parents=True, exist_ok=True)
pd.to_pickle(o, L.SCR / f"rows_{kind}_{name}.pkl")
print(kind, name, {k: len(v) for k, v in o.items()}, round(time.time() - T0))
