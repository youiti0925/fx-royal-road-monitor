"""実験・観測専用。手順FX3: FX の絵の場面と、絵が見せた答えを 1 回だけ控える(tables/step_fx_pic_scenes.csv)。あれば書き直さない。
場面の選び方は step_fx_pics.py と同じ。答えは描いた時の列(列が直った後に作り直すと意味が無くなる)。FX_09〜11・10_v2 は描いた時の印字のとおり。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]; T = H / "tables"; OUT = T / "step_fx_pic_scenes.csv"
if OUT.exists(): sys.exit("もうある(書き直さない)")
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False).drop_duplicates("id").set_index("id")
M = rd("step_dw7_main.csv.gz"); POOL = M[(M.組_合わせ == "主") & (M.形 == "e2")]
spread = lambda ids, n: [ids[int(k)] for k in np.linspace(0, len(ids) - 1, n + 2)[1:-1]]
R = []
def add(pic, ids, item, src): R.extend((pic, i, item, src.at[i] if hasattr(src, "at") else src) for i in ids)
fa2 = rd("step_fa2_cols.csv.gz"); fs = rd("step_fs_cols.csv.gz"); fd = rd("step_fd_cols.csv.gz"); fg = rd("step_fg_k40.csv.gz"); gb = rd("step_gb_k31.csv.gz")
P = fa2.loc[POOL.index]; nopat = fs.K38_main.reindex(P.index) == "×"
add("FX_01_v2", spread(list(P[(P.K14_main == "○") & (P.K14_足 == "M15")].index), 2) + spread(list(P[(P.K14_main == "×") & nopat].index), 2), "K14", P.K14_main)
yes = spread(list(P[P.K31_main == "○"].index), 6); no = spread(list(P[P.K31_main == "×"].index), 6)
assert set(yes[4:] + no[:2]) == {"X3530", "X5906", "R1417", "X0322"} and set(no[2:]) == {"X1616", "X3111", "X4713", "X6505"}, (yes, no)
add("FX_02", yes[:4], "K31", "○"); add("FX_03", yes[4:], "K31", "○"); add("FX_03", no[:2], "K31", "×"); add("FX_04_v2", no[2:], "K31", "×")
q = fd.loc[POOL.index]; q = q[(q.K24_main == "○") & (q.K24_dec_t != "")]; away = pd.to_numeric(q.K24_away_pips).sort_values()
add("FX_05", list(away.index[:2]) + spread(list(away.index[len(away) // 4:]), 2), "K24", "○")
for k in ("K33", "K34", "K38", "K39"): add("FX_06", ["X1645", "X4713", "X1312", "X4585"], k, fs[k + "_main"])
g = fg.loc[POOL.index]; g = g[g.K40_side == "○"]; dist = g.先からの距離_pips.astype(float).sort_values(kind="stable")
k40 = spread(list(dist[dist == dist.iloc[0]].index), 2) + list(dist.index[-2:]); add("FX_07", k40, "K40", "○"); add("FX_07_v2", k40, "K40", "○")
p = fs.loc[POOL.index]; p = p[p.首の線の場面 == "○"]; used = {"X1645", "X4713", "X1312", "X4585"}
u = spread([i for i in p[(p.K38_main == "○") & (p.K38_根拠 == "場面の型")].index if i not in used], 2); v = spread([i for i in p[p.K38_main == "×"].index if i not in used], 2)
f8 = [u[0], v[0], u[1], v[1]]
for k in ("K33", "K34", "K38", "K39"):                                            # 絵の題のとおり
    for i, x in zip(f8, {"K33": ["○", "×", "○", "×"], "K34": ["×", "×", "○", "対象外"], "K38": ["○", "×", "○", "×"], "K39": ["○", "×", "○", "×"]}[k]): R.append(("FX_08", i, k, x))
for pic, rows in (("FX_09", "X2603 K24 ○,X1735 K24 ×,X3369 K43 ○,X2794 K43 ×"),
                  ("FX_10", "X3634 K24 ○,X3634 K40 ○,X3682 K24 ○,X3682 K40 ○,X2416 K24 ○,X2416 K40 ×,X4964 K24 ×,X4964 K40 ○"),
                  ("FX_11", "X3912 K24 ○,X4346 K24 ○,R1867 K24 ○,R1708 K24 ○,X3273 K24 ○,X3027 K24 ○")):
    for row in rows.split(","):
        i, k, a = row.split(); R.append((pic, i, k, a))
        if pic == "FX_10": R.append(("FX_10_v2", i, k, a))
pd.DataFrame([("docs/research/v7_scenes/step_fx/" + a + ".png", i, k, x) for a, i, k, x in R], columns=["絵", "id", "項目", "見せた答え"]).to_csv(OUT, index=False)
print(len(R), "行")
