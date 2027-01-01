"""実験。観測専用 / 売買未使用。AI(設計)の表: K50 の問い 1 の材料(場面の足の流れ・形)を、K15 の理由の文(step_wd_words)から全行取り出す。
K15 の答え = 流れと形が両方とも入る向き、と 1 行も違わない事と、step_fb_cols の 流れ_場面の足 と同じ事を確かめてから書く。勝ち負けは読まない。"""
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
T = Path(__file__).resolve().parents[1] / "tables"
rd = lambda f: pd.read_csv(T / f, dtype=str, keep_default_na=False, comment="#")
M = rd("step_dw7_main.csv.gz").set_index("id"); W = rd("step_wd_words.csv.gz"); w = W[W["項目"] == "K15"].set_index("id").reindex(M.index)
x = w["理由_言葉"].str.extract(r"(買い|売り)で(\S+?)は流れ(.+?)・形(.+?)→(.)"); x.columns = ["向き", "場面の足", "場面の足の流れ", "場面の足の形", "答え"]
assert len(x) == 2892 and not x.isna().any().any() and (x["向き"] == M["向き"]).all()
s = x["向き"].map({"買い": "上", "売り": "下"}); k = ((x["場面の足の流れ"] == s) & (x["場面の足の形"] == s)).map({True: "○", False: "×"})
assert (k == w["答え"]).all() and (k == x["答え"]).all(), "K15 の答えと合わない"
F = rd("step_fb_cols.csv.gz").set_index("id"); c = F["流れ_場面の足"]; j = x.index.intersection(c.index)      # この列は名前が「流れ」だが中身は形(崩れた=レンジ)
diff = [i for i in j if c[i] != x.at[i, "場面の足の形"].replace("崩れた", "レンジ")]; print("step_fb_cols の形と照らした", len(j), "違い", len(diff), diff[:6], c.value_counts().to_dict())
x["問1"] = ((x["場面の足の流れ"] == x["場面の足の形"]) & x["場面の足の流れ"].isin(["上", "下"])).map({True: "○", False: "×"}); x["K15"] = k
print(pd.crosstab([M["形"], x["問1"]], x["K15"]).to_string())
if "--write" in sys.argv: x.drop(columns="答え").reset_index().to_csv(T / "step_q1_flow.csv.gz", index=False, compression=dict(method="gzip", mtime=0)); print("書いた")
