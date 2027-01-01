"""実験。観測専用 / 売買未使用。AI(設計)の照らし: 文だけから作り直した三角(step_fz7_blind_tri)と、控え(step_fz5_tri_dump)・数える表(step_dw7_main の c_cf)を、足と線の点の番号で結んで比べる。勝ち負けは読まない。"""
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
T = Path(__file__).resolve().parents[1] / "tables"
rd = lambda f: pd.read_csv(T / f, dtype=str, keep_default_na=False, comment="#")
b, D, M = rd("step_fz7_blind_tri.csv.gz"), rd("step_fz5_tri_dump.csv.gz"), rd("step_dw7_main.csv.gz").set_index("id")
kb = list(zip(b["足"], b["上1番"], b["上2番"], b["下1番"], b["下2番"])); kd = list(zip(D["三角の足"], D["上1_番号"], D["上2_番号"], D["下1_番号"], D["下2_番号"]))
B, DD = dict(zip(kb, b.index)), dict(zip(kd, D.id)); only = [b.loc[B[k], "見つけた時刻"] for k in set(kb) - set(kd)]; lack = [DD[k] for k in set(kd) - set(kb)]
t = lambda s: s[:16].replace("T", " ")
ft = [i for k, i in DD.items() if k in B and t(b.loc[B[k], "見つけた時刻"]) != t(D.loc[D.id == i, "見つけた時刻_utc"].iloc[0])]
print("同じ三角", len(set(kb) & set(kd)), "文だけ", only, "控えだけ", lack, "見つけた時刻が違う", len(ft))
bad, n, seen = [], 0, set()
for k, i in DD.items():
    j = i + "_cf"
    if k not in B or j not in M.index: continue
    r, m = b.loc[B[k]], M.loc[j]; n += 1; seen.add(r.name)
    if r["向き"] != m["向き"] or t(r["入る時刻_utc"]) != t(m["入る時刻_utc"]) or any(abs(float(r[a]) - float(m[a])) > 1e-6 for a in ("入る値段", "損切り", "利確")) or r["二倍以上"] != m["2倍以上"]: bad.append(j)
miss = [b.loc[x, "id"] for x in b.index[b["二倍以上"] == "○"] if x not in seen]
print("数える表の三角", n, "/", int((M["形"] == "c_cf").sum()), "違い", bad, "文の 2 倍以上で表に無い", miss)
sys.exit(1 if lack or ft or bad or miss or len(only) > 1 else 0)
