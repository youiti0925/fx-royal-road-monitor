"""実験。観測専用 / READY通知不可 / 売買未使用。手順DL2b: DL2 の表を今の主につなぎ直すだけ(K38 の土台=step_ds_cols.K38_main、三角の K42 の実体=step_cx2_trirows4.K42_body)。勝ち負けは読まない。
python -B code/step_dl2b_build.py  -> tables/step_dl2b_k38.csv.gz(id ごと1行)"""
import gzip
import sys
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode = True
TAB = Path(__file__).resolve().parents[1] / "tables"
OK, NG = "○", "×"
rd = lambda f, **k: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False, **k)
D = rd("step_dl2_detail.csv.gz"); DS = rd("step_ds_cols.csv.gz").set_index("id"); CF = rd("step_cx2_trirows4.csv.gz").set_index("id")
IT = rd("step_ck_items.csv.gz").set_index("id")
IT_why = rd("step_bn_items2.csv.gz").set_index("id").K42_why.to_dict()
assert D.id.is_unique and set(D.id) <= set(DS.index) and len(D) == 2888
X = D[["id", "組", "数える組", "向き", "入る時刻_utc", "足_場", "足_上", "K38_三つの型", "K38_三つの型_はっきり"]].copy()
X["K38_main"] = list(DS.K38_main.reindex(X.id))
X["K38_tri3b"] = [OK if OK in (a, b) else NG for a, b in zip(X.K38_main, X["K38_三つの型_はっきり"])]
for k, w in (("K38_trend_場", "K38_trend_場_言葉"), ("K38_trend_上", "K38_trend_上_言葉")):
    X[k] = ["" if t != OK else ("沿う" if (v == "上げ") == (s == "買い") else "逆") if v in ("上げ", "下げ") else "流れなし" for t, v, s in zip(X.K38_tri3b, D[w], X["向き"])]
    X[k + "_言葉"] = list(D[w])
b, main, why = [], [], []
for r in D.to_dict("records"):
    i, g = r["id"], r["組"]
    if g == "線": b.append(""); main.append(""); why.append(""); continue
    m = CF.K42[i] if g == "三角_確かめ後" else IT.K42[i]
    v = float(CF.K42_body[i]) if g == "三角_確かめ後" else None
    if v is None:                                     # 今の106行は抜けた足=入る足の1本。DL2 の値(入る向きと逆の色の足は数えないので 0)
        t = IT_why.get(i, "")
        v = float(r["K42_実体_ATR"]) if "入る向きと同じ" in t else 0.0
    b.append(f"{v:.3f}"); main.append(m)
    why.append("" if (m == OK) == (v >= 1 - 1e-9) else "合わない")
X["K42_実体_ATR_b"], X["K42_主"], X["K42_合わない理由"] = b, main, why
WHY = {"BL0420": "逆向きのひげ 2.49ATR が実体 1.65ATR より長いので主は×(missing_items/items.py confirm)"}
X["K42_合わない理由"] = [WHY.get(i, w) for i, w in zip(X.id, X["K42_合わない理由"])]
head = "# 実験。観測専用 / 売買未使用。手順DL2b。DL2 の表のつなぎ直し。勝ち負けは無い。K38_trend は型の向き=入る向き(私の仮定)。K42_実体_ATR_b は入る向きと同じ色の足の一番大きい実体。\n"
(TAB / "step_dl2b_k38.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
only = X[(X.K38_main != OK) & (X["K38_三つの型_はっきり"] == OK)]
print("はっきり○", int((X["K38_三つの型_はっきり"] == OK).sum()), "うち K38_main ×", len(only), "主", int((only.数える組 == "主").sum()), only.組.value_counts().to_dict())
print(list(zip(only.id, only.数える組)))
Z = X[X.数える組 == "主"]
for n, z in (("全行", X), ("数える組=主(落ちた行も)", Z)):
    print(n, len(z), "K38_main○", int((z.K38_main == OK).sum()), "tri3b○", int((z.K38_tri3b == OK).sum()), {k: z[k].value_counts().drop("", errors="ignore").to_dict() for k in ("K38_trend_場", "K38_trend_上")})
T = X[X.組 != "線"]
print("三角", len(T), "合わない", [(r.id, r.K42_主, r.K42_実体_ATR_b, r.K42_合わない理由) for r in T.itertuples() if r.K42_合わない理由])
