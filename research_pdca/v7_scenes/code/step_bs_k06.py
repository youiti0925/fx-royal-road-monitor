"""実験。観測専用 / READY通知不可 / 売買未使用。手順BS(2): 買いで直近24時間の下げが3×H4 ATR 以上なら、上げの大きさに関係なく×。それ以外は今の K06_now のまま。
下げ・上げの倍率は step_br_check(作り手の決まりを再現し、K06_now と違い0)の br_fall_atr / br_rise_atr。止める条件ではない。"""
import gzip
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
r = lambda p: pd.read_csv(TAB / p, comment="#", dtype=str, keep_default_na=False)
X = r("step_br_check.csv.gz")[["id", "time_utc", "side", "cur_K06", "br_fall_atr", "br_rise_atr", "br_K06_fall_after_rise"]]
cur = r("step_bf2_table.csv.gz")[["id", "K06_now"]]
X = X.merge(cur, on="id", validate="one_to_one"); assert len(X) == 9585 and (X.cur_K06 == X.K06_now).all()
hit = (X.side == "買い") & (pd.to_numeric(X.br_fall_atr) >= 3)
X["K06_fix"] = X.K06_now.where(~hit, "×")
# K06 の主の列
X["K06_fix_after_rise_only"] = X.K06_now.where(X.br_K06_fall_after_rise != "1", "×")          # 上げの後に下げた行だけ×にする読み
X = X.drop(columns="cur_K06")
(TAB / "step_bs_k06.csv.gz").write_bytes(gzip.compress(("# 実験。観測専用 / READY通知不可 / 売買未使用。手順BS(2)。K06_fix=買いで下げ>=3×ATR なら×、他は K06_now。\n" + X.to_csv(index=False)).encode(), mtime=0))
d = X[X.K06_fix != X.K06_now]
print("変わった行", len(d), d[["K06_now", "K06_fix"]].value_counts().to_dict(), "うち BR の fall_after_rise", int((d.br_K06_fall_after_rise == "1").sum()), d.br_K06_fall_after_rise.value_counts().to_dict())
print("K06_fix", X.K06_fix.value_counts().to_dict(), "買いで下げ3倍以上", int(hit.sum()), "BRの列", X.br_K06_fall_after_rise.value_counts().to_dict())
print(d[["id", "side", "br_fall_atr", "br_rise_atr"]].to_string(index=False))
