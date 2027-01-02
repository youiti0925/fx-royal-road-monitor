"""実験。観測専用 / READY通知不可 / 売買未使用。勝った回と負けた回の違いを並べる(所有者 M559・M606・M681。AI 設計者)。
後から見た並べで、合格・不合格は決めない。入った後 5・15・30 分の位置ごとに、その後の損得(最後の損得 − その時の位置。損切り幅の何個分)を年ごとに出す。
0 より上なら「持つ方が良かった」、下なら「そこで降りる方が良かった」。買値と売値の差は、位置を出る側の値段で測っているので両方に入っている。"""
import sys
from pathlib import Path
V = Path(__file__).resolve().parents[1] / "v7_scenes"; sys.path.insert(0, str(V / "code")); sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import study_gate, conditions_gate  # noqa: E401
study_gate.require(Path(__file__).resolve().parent); conditions_gate.require(V)
import numpy as np, pandas as pd  # noqa: E401

T = pd.read_csv(V / "tables/ROYAL1_TRADES.csv.gz", comment="#", dtype={"組": str}); T = T[T["組"] == "主"].set_index("id")
s = np.where(T["向き"] == "買い", 1, -1); w = (T["入る値段"] - T["損切り"]).abs()
T["R"] = s * (T["出た値段"] - T["入る値段"]) / w; T["pips"] = s * (T["出た値段"] - T["入る値段"]) * 100; T["損切り幅"] = w * 100
t = pd.to_datetime(T["入る時刻"]); T["年"] = np.where(t < pd.Timestamp("2023-02-01"), "前", "後"); T["時"] = ((t.dt.hour + 9) % 24)
T["勝"] = T.R > 0; T["分"] = (pd.to_datetime(T["出た時刻"]) - t).dt.total_seconds() / 60
T["週"] = t.dt.strftime("%G-%V")
M = pd.read_csv(V / "tables/step_rv_m1_real.csv").set_index("name"); D = T.join(M, how="inner"); assert len(D) == 1693
out = []


def line(name, g):
    for y in ("前", "後"):
        x = g[g["年"] == y]
        out.append(dict(見方=name, 年=y, 回=len(x), 勝=int(x["勝"].sum()), 勝率=round(100 * x["勝"].mean(), 1) if len(x) else None, 平均R=round(x.R.mean(), 3) if len(x) else None,
                        その後R=round(x["後R"].mean(), 3) if "後R" in x and len(x) else None, 幅=round(1.96 * x["後R" if "後R" in x else "R"].std() / max(len(x), 1) ** .5, 3) if len(x) > 1 else None))


for n in (5, 15, 30):
    d = D[D[f"{n}分_結果が付いた"] == "×"].copy(); d["後R"] = d.R - d[f"{n}分_位置"]; p = d[f"{n}分_位置"]
    for a, b, k in ((-9, -.5, "半分より逆"), (-.5, 0, "少し逆"), (0, .5, "少し進んだ"), (.5, 1, "半分〜1 個進んだ"), (1, 99, "1 個より進んだ")): line(f"{n}分後 {k}", d[(p > a) & (p <= b)])
    for k in "○×": line(f"{n}分の中で線の元の側へ戻った {k}", d[d[f"{n}分_線の元の側へ戻った"] == k])
    line(f"{n}分で一度も 0.25 個分も逆へ行かない", d[d[f"{n}分_戻した"] <= .25]); line(f"{n}分で 0.25 個分より逆へ行った", d[d[f"{n}分_戻した"] > .25])
for a, b in ((0, 4), (4, 8), (8, 12), (12, 16), (16, 20), (20, 24)): line(f"入る時刻 {a}〜{b} 時", D[(D["時"] >= a) & (D["時"] < b)])
for a, b in ((0, 7), (7, 12), (12, 20), (20, 999)): line(f"損切り幅 {a}〜{b} pips", D[(D["損切り幅"] >= a) & (D["損切り幅"] < b)])
L = pd.read_csv(V / "tables/LOOK_RV_BY_DESIGNER.csv", dtype=str); L = L[L["絵"].str.startswith("RV_")].set_index("id")["分け"]
b = pd.read_csv(V / "BUNRUI_royal1.csv", dtype=str).fillna(""); nm = b.name.str.replace("_cf", "", regex=False); lab = nm.map(L)
assert lab.notna().all() and ((lab == "勝ち") == (b["勝ち負け"] == "勝ち")).all(), "勝ち負けと見た記録が合わない"
for c in ("入る時が悪い", "逃げる所だった", "両方", "価値が無い"): b[c] = np.where(lab == c, "○", "")
b["分からない"] = np.where(lab == "分からない", "○", ""); b["見えた事"] = nm.map(pd.read_csv(V / "tables/LOOK_RV_BY_DESIGNER.csv", dtype=str).set_index("id").iloc[:, 3])
b.to_csv(V / "BUNRUI_royal1.csv", index=False, encoding="utf-8")
O = pd.DataFrame(out); O.to_csv(V / "tables/ROYAL1_RVDIFF.csv", index=False, encoding="utf-8"); print(O.to_string()); print(lab.value_counts())
W, X = D[D["勝"]], D[~D["勝"]]
print("勝った回・負けた回の まん中(分・損切り幅)", W["分"].median(), X["分"].median(), W["損切り幅"].median(), X["損切り幅"].median())
