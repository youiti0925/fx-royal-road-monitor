"""実験。観測専用 / 売買未使用。GB2 が軸Bに使った型(step_fs6_cols)と、新しい型(step_fs11_cols)で違う行を数える。表は書かない。勝ち負けは読まない。
python3 -B code/step_axis_pat_diff.py"""
from pathlib import Path
import pandas as pd

T = Path(__file__).resolve().parents[1] / "tables"
GB2_SOURCE = "step_fs6_cols"          # code/step_gb2.py の S6。GB2 が元を替えたらここも替える
rd = lambda n: pd.read_csv(T / f"{n}.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
old, new, G = rd(GB2_SOURCE), rd("step_fs11_cols"), rd("step_gb2_cols")
old, new = old.reindex(G.index), new.reindex(G.index)
main = G["組"] == "主"
for c in ("K33_main", "軸_型の近さ", "軸_型の値段", "軸_型_距離pips"):
    d = old[c] != new[c]; print(c, "違う行", int(d.sum()), "うち主", int((d & main).sum()))
pat = lambda x: (x["K33_main"] == "○") & (x["軸_型の近さ"] == "○")
a, b = pat(old), pat(new)
print("軸B(型)が違う行", int((a != b).sum()), "うち主", int(((a != b) & main).sum()))
n = lambda p: (G["ax_fib_新"] == "○").astype(int) + p.astype(int) + (G["ax_flip_新"] == "○").astype(int)
for k, need in (("K29", 3), ("K30", 2)):
    d = (n(a) >= need) != (n(b) >= need); print(k, "が変わる行", int(d.sum()), "うち主", int((d & main).sum()), list(G.index[d])[:5])
