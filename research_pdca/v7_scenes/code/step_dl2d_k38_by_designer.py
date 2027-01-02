"""実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算しない。型の形 K38 の主の答えを決め直す(設計者)。
K38 = step_ds_cols.K38_main が ○ で、首の型の向きが入る向きと逆でなく、型が崩れて(山を超えた・底を割った)いない時だけ ○。
K39 = 波の認識(step_ds_cols)。型を読んだ行で K38 が ○ でない時は ×(元の 177 行目と同じ決まり)。-> tables/step_dl2d_k38.csv.gz"""
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"; OK, NG, NA = "○", "×", "対象外"
rd = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False, comment="#").set_index("id")
ds, sd, m = rd("step_ds_cols.csv.gz"), rd("step_dl2c_k38side.csv.gz"), rd("step_dw5_main.csv.gz")
assert set(ds.index) == set(sd.index) and (sd.K38_main == ds.K38_main.reindex(sd.index)).all()
ds = ds.reindex(sd.index); good = (ds.K38_main == OK) & ~sd.K38_side.isin(["逆", "崩れた"])
X = pd.DataFrame(dict(K38=good.map({True: OK, False: NG}), K38_side=sd.K38_side, K38_main=ds.K38_main, K38_name=ds.K38_name, K38_kind=ds.K38_kind, K39_pt34=ds.K39_pt34, K39_前=ds.K39))
X["K39"] = [NG if p != NA and k != OK else p for p, k in zip(X.K39_pt34, X.K38)]
X["K38_なぜ"] = ["型の名前が無い" if k == "型なし" else f"{n}は{s}" + ("。入る向きの根拠にしない" if s in ("逆", "崩れた") else "") + ("" if a == OK else "。形の決まりに合わない") for k, n, s, a in zip(X.K38_kind, X.K38_name, X.K38_side, X.K38_main)]
X.to_csv(TAB / "step_dl2d_k38.csv.gz", index_label="id", compression=dict(method="gzip", mtime=0))
M = m.index[m["組_合わせ"] == "主"]; print(len(X), "主 K38", X.K38[M].value_counts().to_dict(), "前", X.K38_main[M].value_counts().to_dict(), "K39 変わる", int((X.K39 != X["K39_前"]).sum()), "K39 の前の式と違い", int((pd.Series([NG if p != NA and k != OK else p for p, k in zip(X.K39_pt34, X.K38_main)], index=X.index) != X["K39_前"]).sum()))
