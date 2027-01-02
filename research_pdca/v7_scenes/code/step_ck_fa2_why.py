"""実験。観測専用 / 売買未使用。手順CK: step_fa2_cols の K09・K14・K31 の理由を全行に。fa2 の文がある行はその文、無い行は前の理由(答えが同じ時だけ)。勝ち負けは読まない。
python -B step_ck_fa2_why.py   -> tables/step_ck_fa2_why.csv.gz(id, item, 答え, 理由)。理由が作れない行は空(つなぐ側で数える)。"""
import gzip
from pathlib import Path
import pandas as pd
TAB = Path(__file__).resolve().parents[1] / "tables"
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
A = rd("step_fa2_cols.csv.gz"); W = rd("step_fa2_add4.csv.gz")     # 増えた 4 行(BI)
A = A.set_index("id")     # 空の欄と無い行だけ埋める
for r in W.to_dict("records"):
    for c in [c for c in W.columns if c != "id" and c.startswith("K09_main")]:
        if r["id"] not in A.index or c not in A or A.at[r["id"], c] in ("", None): A.loc[r["id"], c] = r[c]
A = A.reset_index().fillna(""); old = rd("step_ck_reasons.csv.gz").set_index(["item", "id"])
T5 = rd("step_cx2_trirows5.csv.gz").set_index("id")
TR = rd("step_cx2_trireasons.csv.gz"); TR = TR.set_index(["id", "項目" if "項目" in TR else "item"])


def before(i, k, a):
    """前の理由(答えが同じ時だけ)。"""
    if i.endswith("_cf"):
        if (i, k) in TR.index and TR.at[(i, k), "答え"] == a: return TR.at[(i, k), "理由"]
        return T5.at[i, f"{k}_why"] if i in T5.index and T5.at[i, k] == a and f"{k}_why" in T5 else ""
    return old.at[(k, i), "numbers"] if (k, i) in old.index and old.at[(k, i), "answer"] == a else ""


out = []
for r in A.to_dict("records"):
    i = r["id"]
    for k in ("K09", "K14", "K31"):
        a = r[k + "_main"]
        if k == "K09":
            why = r["K09_main_理由"]          # BI の文をそのまま(自分で組まない)
        else: why = r[k + "_main_理由"] or before(i, k, a)
        out.append(dict(id=i, item=k, 答え=a, 理由=why))
head = "# 実験。観測専用 / 売買未使用。手順CK。K09・K14・K31 の理由。作り方 code/step_ck_fa2_why.py。勝ち負けは無い。\n"
X = pd.DataFrame(out)
(TAB / "step_ck_fa2_why.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
bad = X[X["答え"].isin(["○", "×"]) & (X["理由"] == "")]
print("行", len(X), "理由の無い○×", bad["item"].value_counts().to_dict(), bad.head(4)[["id", "item"]].values.tolist())
