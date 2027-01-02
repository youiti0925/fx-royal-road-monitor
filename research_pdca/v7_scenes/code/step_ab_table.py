"""実験。観測専用 / READY通知不可 / 売買未使用。手順AB(D51の続き): k23_n_ok_v4 の列を足す。K23 の答えは変えない。止める条件は足さない。勝ち負けは計算しない。
python -B step_ab_table.py   (手順AAの表を読むだけ。値段データは読まない)"""
import gzip
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
T = Path(__file__).resolve().parents[1] / "tables"
HEAD = ("# 実験。観測専用 / READY通知不可 / 売買未使用。手順AB の列(記録だけ。K23 の答えの列は変えていない。止める条件は足していない。勝ち負けは計算していない)。数え方は全部 AI の仮の決め方。\n"
        "# k23_n_ok_v4 = k23_c1・k23_c2_c24・k23_c3・k23_c4_since(抜けはまとめない)の○の数。ほかの列の説明は step_aa の表の頭。\n")
counts = []
for name in ("halfyear", "2y_extra", "131"):
    ext = "csv" if name == "131" else "csv.gz"
    R = pd.read_csv(T / f"step_aa_{name}.{ext}", comment="#", dtype=str, keep_default_na=False); assert R.time_utc.max() < "2024-02-01"
    q = R.k23_tf != ""
    v4 = sum((R[c] == "○").astype(int) for c in ("k23_c1", "k23_c2_c24", "k23_c3", "k23_c4_since"))
    R["k23_n_ok_v4"] = v4.astype(str).where(q, "")
    text = ("# この131行は「直す前のプログラムが見つけた時刻」。K23 の線は一番近い山谷(場面の線ではない)。\n" if name == "131" else "") + HEAD + R.to_csv(index=False)
    if name == "131": (T / "step_ab_131.csv").write_text(text)
    else: (T / f"step_ab_{name}.csv.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
    for col, label in (("k23_n_ok_now", "今"), ("k23_n_ok_v3", "v3"), ("k23_n_ok_v4", "v4")):
        v = R[q][col].astype(int).value_counts().to_dict(); counts.append(dict(source=name, col=label, **{str(k): v.get(k, 0) for k in range(5)}, rows=int(q.sum())))
C = pd.DataFrame(counts); C.to_csv(T / "step_ab_counts.csv", index=False); print(C.to_string(index=False))
