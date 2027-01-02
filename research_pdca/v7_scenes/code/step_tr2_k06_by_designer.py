"""決め 43(AI、2027-01-01。絵 TR_K06_1 の X4252 で見つけた): 24 本の窓が、足のデータの無い長い穴(始まりから入る時刻まで 120 時間より長い。
週末は約 72 時間、年末年始と 12/25 でも 104 時間まで)をまたぐ場面の K06 は「分からない」。24 時間の動きを測れていないため。
読む: step_tr_k06k01.csv.gz / 書く: step_tr2_k06k01.csv.gz(ほかの列は全部同じ)。勝ち負けは読まない。"""
import gzip, pathlib, pandas as pd
T = pathlib.Path(__file__).resolve().parent.parent / "tables"
src = gzip.decompress((T / "step_tr_k06k01.csv.gz").read_bytes()).decode("utf-8")
head = "".join(l + "\n" for l in src.split("\n") if l.startswith("#"))
d = pd.read_csv(T / "step_tr_k06k01.csv.gz", dtype=str, keep_default_na=False, comment="#")
h = (pd.to_datetime(d["入る時刻_utc"]) - pd.to_datetime(d["K06_窓の始まり"])).dt.total_seconds() / 3600
m = h > 120
old = d.loc[m, ["id", "K06_新"]].values.tolist()
d.loc[m, "K06_新"] = "分からない"  # K06
d.loc[m, "K06_理由"] = [f"取引のある24本の窓の中に、足のデータが無い長い穴がある(窓の始まりから入る時刻まで {x/24:.1f} 日)。24 時間の動きを測れない。穴をまたいだ数字は {w}" for x, w in zip(h[m], d.loc[m, "K06_理由"])]
d.loc[m, "K06_決め"] = "21 43"
(T / "step_tr2_k06k01.csv.gz").write_bytes(gzip.compress((head + "# 決め 43 を足した版(step_tr2_k06_by_designer.py)\n" + d.to_csv(index=False)).encode("utf-8"), mtime=0))
print("替わった行", old, "一番長い普通の窓(時間)", round(h[~m].max(), 1), len(d))
