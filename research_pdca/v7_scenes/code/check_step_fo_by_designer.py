"""実験。観測専用 / READY通知不可 / 売買未使用。AI(設計者)の別計算: 三角の K27 の材料 2 つ(直前 10 本が前の 10 本より切り上げ/切り下げ・値幅が縮んだ)と、抜けた辺の値段・向こう側の山谷の数。
係の部品を使わず足から数える。勝ち負けは読まない。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
H = Path(__file__).resolve().parents[1]; T = H / "tables"
sp = importlib.util.spec_from_file_location("ba", H / "code/step_ba_table.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
d = (A.A if hasattr(A, "A") else A).load()[2]
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
F = rd("step_fo_cols.csv.gz"); F = F[F["形"] != "e2"]; out = []
for i, r in F.iterrows():
    sg = 1 if r["向き"] == "買い" else -1; tf = r["K27_足"]; end = np.asarray(d.end[tf], "datetime64[ns]"); o, h, l, c = (np.asarray(x, float) for x in d.arr[tf])
    b = int(np.searchsorted(end, np.datetime64(r["K27_抜けた足"], "ns"), "left"))      # 抜けた足(その時刻に閉じた、または中にある足)
    n, p = slice(b - 10, b), slice(b - 20, b - 10)
    gap = (l[n].min() - l[p].min()) * 100 if sg > 0 else (h[p].max() - h[n].max()) * 100; q = (h[n].max() - l[n].min()) / (h[p].max() - l[p].min())
    al = all(r[k] == "○" for k in ("K27_step10", "K27_値幅が縮んだ", "K27_線の向こうに注文", "K27_上の足と同じ向き"))
    px = c[b] if str(end[b])[:16] == r["K27_抜けた足"] else np.nan
    out.append((i, abs(gap - float(r["K27_step10_差pips"])) < .11, abs(q - float(r["K27_値幅の比"])) < .002, (r["K27_step10"] == "○") == (gap > 1e-6), (r["K27_値幅が縮んだ"] == "○") == (q < 1), (r["K27_main"] == "○") == al,
                (r["K27_線の向こうに注文"] == "○") == (float(r["K27_注文の山谷の数"] or 0) > 0), np.isnan(px) or sg * (px - float(r["K27_抜けた辺の値段"])) > 0, round(gap, 1), round(q, 3)))
X = pd.DataFrame(out, columns=["id", "差", "比", "差○×", "比○×", "4つの掛け合わせ", "注文の数と○×", "抜けた足の終値が辺の外", "私の差", "私の比"]).set_index("id")
print("行", len(X), "違い", {k: int((~X[k]).sum()) for k in X.columns[:7]})
B = X[~X[list(X.columns[:7])].all(axis=1)]; print(B.join(F[["形", "組", "K27_足", "K27_抜けた足", "K27_step10_差pips", "K27_値幅の比", "K27_抜けた辺の値段"]]).head(20).to_string())
