"""実験。観測専用 / READY通知不可 / 売買未使用。似た波形の絵 24 枚(DE_01〜24)で、先に書いた判断(LOOK_STEP_DE_BY_DESIGNER、コミット e96ac8a)を、入った後の結果と照らす。
絵に出ている場面だけを使う(CASEBOOK_PLAN「並列でやる形」3・4)。全部の場面の合計は出さない。python3 -B step_de_eye_by_designer.py"""
from pathlib import Path
import pandas as pd
T = Path(__file__).resolve().parents[1] / "tables"
L = pd.read_csv(T / "LOOK_STEP_DE_BY_DESIGNER.csv"); L["番号"] = L.picture.str[-6:-4].astype(int)
K = pd.read_csv(T / "step_de_pic_key_after.csv", comment="#"); R = pd.read_csv(T / "step_de_result_after.csv.gz", comment="#").set_index("id")
N = pd.read_csv(T / "step_de_near_after.csv.gz", comment="#"); D = pd.read_csv(T / "step_de_draw.csv", comment="#").set_index("id")
now = K[K.場所 == "今"].set_index("番号").id; L["id"] = L.番号.map(now)
for c in ("a", "b_倍", "c"): L[c] = L.id.map(R[c])
L["期間"] = L.id.map(D.期間); L["当たり"] = (L.どちらへ == "伸びる") == (L.a == "得")
print("今の 24 場面 (a)", L.a.value_counts().to_dict(), "(c)", L.c.value_counts().to_dict())
print("私の判断", pd.crosstab(L.どちらへ, L.a).to_dict("index"), "当たり", int(L.当たり.sum()), "/ 24")
rows = []
for r in K[K.場所 != "今"].itertuples():
    way, rank = r.場所[:-1], int(r.場所[-1]); me = now[r.番号]
    q = N[(N.id == me) & (N.表し方 == way) & (N.相手id == r.id)]; assert len(q) == 1, (r, len(q))
    rows.append(dict(番号=r.番号, 期間=D.期間[me], 表し方=way, 順位=rank, 度合い=float(q.度合い.iloc[0]), 相手=r.id, 相手_a=q.相手_a.iloc[0], 今_a=R.a[me], 目_似ている=int(L.set_index("番号")[{"骨組み": "骨組み_似ている", "勢い": "勢い_似ている", "向き": "向き_似ている", "言葉": "言葉_似ている"}[way]][r.番号])))
P = pd.DataFrame(rows); P["同じ"] = P.相手_a == P.今_a; P.to_csv(T / "step_de_eye_pairs_by_designer.csv", index=False)
for w, g in P.groupby("表し方", sort=False):
    good = g[g.相手_a == "得"]; bad = g[g.相手_a == "損切り"]
    print(w, "目で似ている", int(g.drop_duplicates("番号").目_似ている.sum()), "/ 72 | 相手が得の時 今も得", int((good.今_a == "得").sum()), "/", len(good), "| 相手が損切りの時 今が得", int((bad.今_a == "得").sum()), "/", len(bad), "| 同じ結果", int(g.同じ.sum()), "/", len(g))
g = P[P.表し方 == "骨組み"].copy(); g["刻み"] = (g.度合い // 10 * 10 if g.度合い.max() > 1 else g.度合い * 100 // 10 * 10).astype(int)
print("骨組みの % ごと", {int(k): f"{int(x.同じ.sum())}/{len(x)}" for k, x in g.groupby("刻み")})
m = P.groupby(["番号", "表し方"], sort=False).agg(得=("相手_a", lambda s: (s == "得").sum()), 今=("今_a", "first")).reset_index(); m["多数"] = (m.得 >= 2).map({True: "得", False: "損切り"})
for w, x in m.groupby("表し方", sort=False): print(w, "上位3つの多い方 = 今", int((x.多数 == x.今).sum()), "/", len(x))
print(L[["番号", "id", "どちらへ", "a", "b_倍", "c", "当たり"]].to_string(index=False))
