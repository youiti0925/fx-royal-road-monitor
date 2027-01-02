"""候補の行を作って一時フォルダに置く。  python gen39.py <ext|noext> <S1|S6|S4|S2|S3>
ext = round36 のまま(始まりを 500/1000/2000 本へ広げる)。noext = 250本のまま。"""
import sys, time
sys.dont_write_bytecode = True
import pandas as pd
import lib39
L = lib39.L

kind, name = sys.argv[1], sys.argv[2]
if kind == "noext":
    L.EXT = ()
T0 = time.time()
# データの最初の数日は4時間足が4本に足りず「急な値動き」を見られないので、候補にしない(15分足の波の段だけで起きた)
FROM = "2022-01-07"
_br, _rt = L.Q.breaks, L.retests
L.Q.breaks = lambda Ld: [r for r in _br(Ld) if r["time"] >= FROM]
L.retests = lambda Ld, brk, *a: [r for r in _rt(Ld, brk, *a) if r["time"] >= FROM]
K = L.Book([name], "whole")
o = L.make(K.lad[name], L.Ctx(K))
lib39.SCR.mkdir(parents=True, exist_ok=True)
pd.to_pickle(o, lib39.SCR / f"rows_{kind}_{name}.pkl")
print(kind, name, {k: len(v) for k, v in o.items()}, round(time.time() - T0))
