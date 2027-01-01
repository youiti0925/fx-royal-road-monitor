"""実験。観測専用 / 売買未使用。手順CK の確かめ: 二段の軸(step_ck_stage2)に fb2 が読んだ時と同じ K31・K33・K36 を入れると K29_fb2・K30_fb2・axis_n_fb2 と同じか。
次に新しい K31(fa2 の K31_main、無ければ step_fa_cols の K31_new)を入れると何行変わるか。勝ち負けは読まない。  python -B step_ck_axis_check.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
sp = importlib.util.spec_from_file_location("s2", HERE / "code" / "step_ck_stage2.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
A, B, FA, M = rd("step_ea_axes.csv.gz"), rd("step_fb2_cols.csv.gz"), rd("step_fa_cols.csv.gz"), rd("step_dw7_main.csv.gz")
noea = [i for i in M.index if i not in A.index]


def row(i, k31, dist):
    a = A.loc[i] if i in A.index else None          # 軸の表に無い行(増えた4行): 項目は全部 × として入れる(材料が無い)
    return {"K31": k31 if a is not None else "×", "K33": B.at[i, "K33_fb2"], "K36": a.K36 if a is not None else "×",
            "軸_ATRpips": a.atr_h1_pips if a is not None else "0", "軸_型の近さ": B.at[i, "ax_pat_fb2"], "軸_戻り距離pips": dist,
            "軸_役割の線距離pips": a.flip_dist_pips if a is not None else ""}


def run(k31_of, dist_of):
    return {i: (S.k29(r)[0], S.k30(r)[0], S.axis_n(r)[0]) for i in M.index for r in [row(i, k31_of(i), dist_of(i))]}


old = run(lambda i: A.at[i, "K31"] if i in A.index else "×", lambda i: A.at[i, "fib_dist_pips"] if i in A.index else "")
diff = [i for i in M.index if old[i] != (B.at[i, "K29_fb2"], B.at[i, "K30_fb2"], B.at[i, "axis_n_fb2"])]
print("行", len(old), "軸の表に無い行", len(noea), "fb2 と違う", len(diff), diff[:8])
if (TAB / "step_fa2_cols.csv.gz").exists(): K = rd("step_fa2_cols.csv.gz").K31_main; name = "fa2 の K31_main"
else: K = FA.K31_new; name = "fa の K31_new"
new = run(lambda i: K[i], lambda i: FA.at[i, "K31_帯からの距離pips"])
for n, c in enumerate(("K29", "K30", "axis_n")):
    ch = [i for i in M.index if new[i][n] != old[i][n]]
    print(name, c, "変わる行", len(ch), "(主+重ね", sum(M.at[i, "組_合わせ"] in ("主", "重ね") for i in ch), ")")
