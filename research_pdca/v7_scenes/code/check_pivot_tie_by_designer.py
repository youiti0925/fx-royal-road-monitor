"""実験。観測専用 / READY通知不可 / 売買未使用。AI(設計者)の確かめ: 同じ値段の足が並ぶ山谷を read.pivots が落とす(左は「より高い」、右は「以上」なので、1 本目の左 5 本にもっと高い足があると 2 本とも山でなくなる)。
落ちた山谷を並べ、数える場面の入る値段と利確の間(手前の壁になりうる所)に、抜かれずに残っている物が何行あるかを数える。勝ち負けは読まない。python -B check_pivot_tie_by_designer.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
H = Path(__file__).resolve().parents[1]; T = H / "tables"; sys.path.insert(0, str(H / "code"))
sp = importlib.util.spec_from_file_location("ba", H / "code/step_ba_table.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
d = (A.A if hasattr(A, "A") else A).load()[2]
import read
B = pd.read_csv(T / "step_dw7_main.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id"); B = B[B["組_合わせ"].isin(["主", "重ね"])]
M = []
for tf in ("H1", "H4"):
    w = read.WING[tf]; end = np.asarray(d.end[tf], "datetime64[ns]"); c = np.asarray(d.arr[tf][3], float); P = read.pivots(d, tf)
    for s, (sg, x) in enumerate(((1, d.arr[tf][1]), (-1, d.arr[tf][2]))):
        v = sg * np.asarray(x, float); S = set(P[s])
        for j in range(w, len(v) - w):
            if v[j] >= v[j - w:j].max() and v[j] >= v[j + 1:j + w + 1].max() and v[j - w:j].max() == v[j] and j not in S and not any(q in S and v[q] == v[j] for q in range(j - w, j + w + 1)): M.append((tf, sg, j, end[j + w], sg * v[j]))
print("落ちた山谷", len(M), [(m[0], m[1], str(m[3])[:13], m[4]) for m in M])
hit = []
for i, r in B.iterrows():
    sg = 1 if r["向き"] == "買い" else -1; Te = np.datetime64(r["入る時刻_utc"][:16], "ns"); E, tp, sl = float(r["入る値段"]), float(r["利確"]), float(r["損切り"]) if "損切り" in r else np.nan
    for tf, s, j, ok, p in M:
        if s != sg or ok > Te or not (0 < sg * (p - E) and sg * (tp - p) > .0005): continue
        c = np.asarray(d.arr[tf][3], float); k = int(np.searchsorted(np.asarray(d.end[tf], "datetime64[ns]"), Te, "right"))
        if (sg * (c[j + 1:k] - p)).max() > .01 + 1e-9: continue
        hit.append((i, r["組_合わせ"], tf, p, E, tp, round(sg * (p - E) * 100, 1)))
X = pd.DataFrame(hit, columns=["id", "組", "足", "落ちた山谷", "入る", "利確", "手前の幅_pips"]); print(len(X), X["組"].value_counts().to_dict()); print(X.to_string())
