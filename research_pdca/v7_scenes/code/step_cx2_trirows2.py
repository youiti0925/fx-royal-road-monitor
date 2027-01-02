"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。
三角の確かめ後 89 行の直し版 -> tables/step_cx2_trirows2.csv.gz(step_cx2_trirows.csv.gz は書き換えない)。
(1) 今の抜けが始まった足を K28 の外へ出た足(前の足の終値が線の中・その足の終値が線の外)にそろえ、K42 の主と K47〜K50・K09 を作り直した物に差し替える(比べる列 K42_brk_t)。
(2) K52・K54・K57 は step_dw5b_tri(BD)。K36_turn は step_ea_k36 を別の列。(3) 組は step_dw5_main の 組_合わせ(古い列は「古い」)。
python -B code/step_cx2_trirows2.py(先に step_cx2_trirows.py の s7 cf・s6 cf)"""
import gzip
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


O = _load("tr2o", "step_cx2_trirows_out.py"); T, pd, rd = O.T, O.pd, O.rd
X = rd("step_cx2_trirows.csv.gz"); N = O.merged("cf").set_index("id").reindex(X["元のid"]); o7 = T.load("s7", "cf"); s2 = T.load("s2", "cf")
base = list(X["元のid"])
for k in ("K42", "K09", "K47", "K48", "K49", "K50"): X[k] = list(N[k])
X["brk_t"] = [o7[i]["brk_t"] for i in base]; X["今の抜けの始まり"] = [o7[i]["out_t"] for i in base]
X["K42_brk_t"] = [o7[i]["K42_brk_t"] for i in base]; X["K42_body"] = [o7[i]["K42_body"] for i in base]
X = X.drop(columns=["K42_out"])                                   # 前の K42_out は元の抜けの時刻までの答え(入る時刻まででない)
B = rd("step_dw5b_tri.csv.gz").set_index("id").reindex(X.id)
for k in ("K52", "K54", "K57"): X[k] = list(B[k]); X[f"{k}_why"] = list(B[f"{k}_理由"])
X["K36_turn"] = list(rd("step_ea_k36.csv.gz").set_index("id").K36_turn.reindex(X.id))
M = rd("step_dw5_main.csv.gz").set_index("id").reindex(X.id)
X["組_dw5"] = list(M.組_合わせ); X["利確_dw5"] = list(M.利確); X["倍率_dw5"] = list(M.倍率); X["数える組"] = "古い"; X["held_main"] = "古い"
SEL = "選んだ時の条件: "
X["K22_why"] = SEL + "三角の線で入る行(線の行の式 step_ck_build.py:168 = 斜めの線か三角と同じ組なら○)"
X["K25_why"] = SEL + "型(三角)の線を抜けた後で入る"
X["K28_why"] = [SEL + "0.3ATR 外で閉じて次の足も同じ向き。" + s2[i]["K28_why"] for i in base]
X["K33_why"] = [SEL + "首の型が無い行は K28 ○ で○になる(K33_step=" + o7[i]["K33_step"] + ")" for i in base]
X["K38_why"] = SEL + "型の名前が付いた三角だけを場面にしている"
bad = [k for k in X.columns if X[k].isna().any()]
assert len(X) == 89 and not bad, bad
head = "# 実験。観測専用 / READY通知不可 / 売買未使用。三角の確かめ後 89 行(直し版)。作り方 code/step_cx2_trirows2.py。勝ち負けは計算していない。数える組・held_main は古い(組は 組_dw5)。K36 は K36_kept、K36_turn は別の列(K47〜K50 は K36_kept のまま)。\n"
(TAB / "step_cx2_trirows2.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
old = rd("step_cx2_trirows.csv.gz").set_index("id"); Y = X.set_index("id")
for k in ("K42", "K09", "K47", "K48", "K49", "K50", "K52", "K54", "K57"):
    ch = [i for i in Y.index if Y.at[i, k] != old.at[i, k]]
    print(k, "変わる行", len(ch), ch if k == "K42" else "", Y[k].value_counts().to_dict())
print("K42 と K42_brk_t が違う", [(i, Y.at[i, "K42"], Y.at[i, "K42_brk_t"]) for i in Y.index if Y.at[i, "K42"] != Y.at[i, "K42_brk_t"]])
print("2つの足が違う", int((Y.brk_t.str[:16] != Y.今の抜けの始まり).sum()), "組", Y.組_dw5.value_counts().to_dict())
