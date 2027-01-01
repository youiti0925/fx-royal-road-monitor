"""実験。観測専用 / READY通知不可 / 売買未使用。AI(設計者)の別計算: 首の線の場面の型(K33 K34 K38、FIX 307 の D70)。係の部品を使わず、場面の線の表と足から数え直す。勝ち負けは読まない。
型の点 = scene_lines の a_t・b_t(山山/谷谷)と間の一番低い/高い所。K34: 二つの山・底だけ。高さの差 0.5ATR 以内・間 1.5ATR 以上。python -B check_step_fs_by_designer.py"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
H = Path(__file__).resolve().parents[1]; T = H / "tables"
sp = importlib.util.spec_from_file_location("ba", H / "code/step_ba_table.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
d = (A.A if hasattr(A, "A") else A).load()[2]
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False)
B, F = rd("step_dw7_main.csv.gz").set_index("id"), rd("step_fs_cols.csv.gz").set_index("id")
it = pd.concat([rd(f"items45_{p}.csv.gz") for p in ("halfyear", "2y_extra")]).drop_duplicates("id").set_index("id")
sl = pd.concat([rd(f"scene_lines_{p}.csv") for p in ("halfyear", "2y_extra")]); sl = sl[sl.type.isin(["2", "3"])].drop_duplicates(["after_back_t", "side", "line_id"]).set_index(["after_back_t", "side", "line_id"])
out = []
for i in F.index[F["首の線の場面"] == "○"]:
    if i not in it.index: out.append((i, "", "", "", "項目の表に無い")); continue
    x = it.loc[i]; q = sl.loc[(x.time_utc, x.side, x.rep_line_id)]; tf = x.tf; sg = 1 if "山" in q["name"] or q["name"].startswith("三尊") else -1
    o, h, l, c = (np.asarray(v, float) for v in d.arr[tf]); end = np.asarray(d.end[tf], "datetime64[ns]"); at = lambda t: int(np.searchsorted(end, np.datetime64(t[:16], "ns")))
    a, b = at(q["a_t"]), at(q["b_t"]); X, Y = (h, l) if sg > 0 else (l, h); Te = np.datetime64(B.at[i, "入る時刻_utc"][:16], "ns"); ns = int(np.searchsorted(end, np.datetime64(x.time_utc[:16], "ns"), "right")); n = int(np.searchsorted(end, Te, "right"))
    atr = float(d.X["atr"][tf][ns - 1]); diff = abs(X[a] - X[b]) / atr; top = max(sg * X[a], sg * X[b]); mid = min(sg * Y[a + 1:b]); depth = (min(sg * X[a], sg * X[b]) - mid) / atr
    brokeout = bool((sg * c[b + 1:n]).max() > top + 1e-9) if n > b + 1 else False
    k34 = "対象外" if "三尊" in q["name"] else "○" if diff <= .5 + 1e-9 and depth >= 1.5 - 1e-9 else "×"
    side = "同じ" if (sg > 0) == (B.at[i, "向き"] == "売り") else "逆"
    out.append((i, k34, f"{diff:.2f}/{depth:.2f}", "崩れた" if brokeout else "", side))
X = pd.DataFrame(out, columns=["id", "k34", "差/間", "崩れ", "向き"]).set_index("id").join(F[["K33_main", "K34_main", "K38_main", "K38_根拠", "K34_理由", "K38_理由"]]); M = B["組_合わせ"].reindex(X.index) == "主"
print("首の場面", len(X), "主", int(M.sum()), "向き", X["向き"].value_counts().to_dict()); D = X[(X.k34 != X.K34_main) & (X.k34 != "")]; print("K34 違い", len(D)); print(D[["k34", "K34_main", "差/間", "K34_理由"]].head(12).to_string())
bad = X[(X["崩れ"] == "崩れた") & X["K38_根拠"].str.startswith("場面の型")]; print("崩れたのに場面の型で ○:", len(bad), bad.index[:5].tolist())
