"""行に決まりの印を付ける。  python feat41.py <組> <版> <何番目> <全部で>
base 以外の版は、base で計算済みの行は計算しない(leg は作り方が違うので全部計算する)。"""
import sys, time
sys.dont_write_bytecode = True
import pandas as pd
import lib41 as G
L = G.L

name, walk, part, parts = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
T0 = time.time()
G.setup(walk)
o = pd.read_pickle(G.SCR / "rows" / f"gen_{name}_{walk}.pkl")["rows"]
have = set()
if walk not in ("base", "leg"):
    for f in (G.SCR / "rows").glob(f"feat_{name}_base_*.pkl"):
        have |= set(pd.read_pickle(f))
todo = {}
for v in o.values():
    for r in v:
        k = G.fkey(r)
        if k not in have:
            todo[k] = r
keys = sorted(todo, key=lambda k: todo[k]["time"])
n = len(keys)
keys = keys[n * part // parts: n * (part + 1) // parts]     # 時刻順にまとめると、線の計算を使い回せる
P, bars = L.Z.load()
from types import SimpleNamespace
K = SimpleNamespace(P=P, bars=bars, lad={})
# Ctx は足と線だけを使う。段の配列は features に要る
K.lad[name] = L.Q.Lite(P, bars, name) if walk == "leg" else L.Whole(P, bars, name)
C = L.Ctx(K)
out = {k: G.features(C, todo[k]) for k in keys}
pd.to_pickle(out, G.SCR / "rows" / f"feat_{name}_{walk}_{part}.pkl")
print(name, walk, part, len(out), "of", n, round(time.time() - T0), flush=True)
