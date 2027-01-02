"""実験。観測専用 / READY通知不可 / 売買未使用。手順BX: 違いの分け(ア=作り直しの落ち / イ=今の表の間違い / ウ=どちらも言える / 未確認)と、直した列。勝ち負けは計算しない。"""
import gzip
from pathlib import Path
import numpy as np
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
r = lambda p: pd.read_csv(TAB / p, comment="#", dtype=str, keep_default_na=False)
Z = r("step_bx_check.csv.gz"); X = r("step_bm_items.csv.gz")
M = Z.merge(X.drop(columns=["time_utc", "side", "tf"]), on="id", validate="one_to_one"); assert len(M) == 9585
OK, NG, UNK = "○", "×", "分からない"
O = M[["id"]].copy()
# 直した列
against = M["bx_8_ファンダ"] == "合わない"
# K13 の主の列
O["K13_fix"] = np.where(M.K13 == UNK, M.bx_K13, M.K13)                          # 崩れた形も分類に数える K13
O["K47_funda_K01"] = M["bx_8_ファンダ"]                                          # K47 のファンダは K01 の4項目の多い方
O["K48_fix"] = np.where(against, NG, M.K48)                                       # K01 で逆が多ければ割れている
O["K49_line2"] = M.bx_K49_L2                                                     # 比べる列(ウ): 線の軸は別の線が同じ帯にある時だけ
# 分け
d = {k: M[k] != M["bx_K49_L1" if k == "K49" else f"bx_{k}"] for k in ("K09", "K13", "K47", "K48", "K49", "K50")}
O["K09_class"] = np.where(~d["K09"], "", np.where(M.bx_K09_tolH4 == M.K09, "ウ", "未確認"))
O["K13_class"] = np.where(d["K13"], "イ", "")
O["K47_class"] = ""
candle_against = (M["K47_ローソク足"] == NG)
O["K48_class"] = np.where(~d["K48"], "", np.where((M.K48 != NG) & against, "イ", np.where((M.K48 == NG) & (M.bx_K48 == OK) & candle_against, "ア", "ウ")))
O["K49_class"] = np.where(d["K49"], "ウ", "")
q5a = (M["K50_5 転換・反転の足が出た"] == NG) & (M.bx_q5 == OK) & candle_against
O["K50_class"] = np.where(~d["K50"], "", np.where((M.K50 == NG) & q5a, "ア", "ウ"))
(TAB / "step_bx_fix.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BX の直した列と違いの分け。止める条件ではない。\n" + O.to_csv(index=False)).encode(), mtime=0))
for k in d: print(k, O[f"{k}_class"].value_counts().drop("", errors="ignore").to_dict())
print("K13_fix", O.K13_fix.value_counts().to_dict(), "| K48_fix", O.K48_fix.value_counts().to_dict(), "○→×", int(((M.K48 == OK) & against).sum()), "分からない→×", int(((M.K48 == UNK) & against).sum()), "| K49_line2", O.K49_line2.value_counts().to_dict())
print("K13 分からないの行の中身", M[M.K13 == UNK].K13_raw.str.contains("分からない|決まらない").value_counts().to_dict(), M[M.K13 == UNK].K13_raw.head(3).tolist())
