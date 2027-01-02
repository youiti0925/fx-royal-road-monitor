"""実験。観測専用 / 売買未使用。手順CK: step_fa_cols の K17・K18・K25 の理由を全行に。変わった行は step_fa_cols の文、変わらない行は前の理由(答えが同じ時だけ)。勝ち負けは読まない。
python -B step_ck_fa_why.py   -> tables/step_ck_fa_why.csv.gz(id, item, 答え, 理由)。理由が作れない行は空(つなぐ側で数える)。"""
import gzip
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
A = rd("step_fa_cols.csv.gz"); W = rd("step_fa2_add4.csv.gz")     # 増えた 4 行(BI)
A = A.set_index("id")     # 空の欄と無い行だけ埋める
for r in W.to_dict("records"):
    for c in [c for c in W.columns if c != "id" and not c.startswith("K09_main")]:
        if r["id"] not in A.index or c not in A or A.at[r["id"], c] in ("", None): A.loc[r["id"], c] = r[c]
A = A.reset_index().fillna(""); old = rd("step_ck_reasons.csv.gz").set_index(["item", "id"])
T5 = rd("step_cx2_trirows5.csv.gz").set_index("id"); CX = rd("step_cx2b_cols.csv.gz").set_index("id")
TR = rd("step_cx2_trireasons.csv.gz"); TR = TR.set_index(["id", "項目" if "項目" in TR else "item"])
out = []
for r in A.to_dict("records"):
    i = r["id"]
    for k, w in (("K17", "K17_18_why"), ("K18", "K17_18_why"), ("K25", "K25_why")):
        a = r[k + "_new"]; why = r[w]
        if not why and a == r[k + "_old"] or not why and k == "K25" and not r[k + "_old"]:
            if k == "K25":
                if r["K25_from"] == "三角の表" and i in T5.index: why = T5.at[i, "K25_why"]
                elif r["K25_state"]: why = f"収束の状態={r['K25_state']}(出どころ {r['K25_from']})"
                elif i in CX.index:
                    c = CX.loc[i]
                    why = " ".join(f"{n}={c[n]}" for n in ("K25_why_na", "K25_shape", "K25_tf", "K25_brk_line", "K25_brk_t") if c[n])
            elif i.endswith("_cf"):
                if (i, k) in TR.index and TR.at[(i, k), "答え"] == a: why = TR.at[(i, k), "理由"]
                elif k == "K17" and i in T5.index and T5.at[i, "K17"] == a: why = T5.at[i, "K17_text"]
            elif (k, i) in old.index and old.at[(k, i), "answer"] == a: why = old.at[(k, i), "numbers"]
        out.append(dict(id=i, item=k, 答え=a, 理由=why))
head = "# 実験。観測専用 / 売買未使用。手順CK。K17・K18・K25 の理由。作り方 code/step_ck_fa_why.py。勝ち負けは無い。\n"
X = pd.DataFrame(out)
(TAB / "step_ck_fa_why.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
bad = X[X["答え"].isin(["○", "×"]) & (X["理由"] == "")]
print("行", len(X), "理由の無い○×", bad["item"].value_counts().to_dict(), bad.head(4)[["id", "item"]].values.tolist())
