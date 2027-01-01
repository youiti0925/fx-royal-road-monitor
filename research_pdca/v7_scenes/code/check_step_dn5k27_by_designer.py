"""実験。観測専用 / READY通知不可 / 売買未使用。K27(抜ける前に力をためる)の新しい列 K27_line3 を、係の関数を使わず作り直して比べる。勝ち負けは読まない。"""
import importlib.util
from pathlib import Path
import numpy as np, pandas as pd
F = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location("a", F / "code/step_ba_table.py"); A = importlib.util.module_from_spec(s); s.loader.exec_module(A); d = A.load()[2]
rd = lambda f: pd.read_csv(F / "tables" / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
t = rd("step_dn5_k27b.csv.gz"); B = rd("step_dw7_main.csv.gz"); bad = dict(箱=[], 幅=[], 合わせ=[]); n = skip = 0
for i, r in t.iterrows():
    tf = r["足"]
    if not r["抜けた足"] or tf not in d.end: skip += 1; continue
    e = d.end[tf]; k = int(np.searchsorted(e, np.datetime64(r["抜けた足"], "ns")))
    if k >= len(e) or e[k] != np.datetime64(r["抜けた足"], "ns") or k < 20: skip += 1; continue
    n += 1; _, h, l, _c = d.arr[tf]; buy = r["向き"] == "買い"; a, b = slice(k - 20, k - 10), slice(k - 10, k)
    st = round(l[b].min() - l[a].min(), 3) if buy else round(h[a].max() - h[b].max(), 3)
    if ("○" if st > 0 else "×") != r["k27_step10"]: bad["箱"].append((i, st, r["差_pips"]))
    q = (h[b].max() - l[b].min()) / (h[a].max() - l[a].min())
    if ("○" if q < 1 else "×") != r["値幅が縮んだ"] or abs(q - float(r["値幅の比"] or 9)) > .01: bad["幅"].append((i, round(q, 3), r["値幅の比"], r["値幅が縮んだ"]))
    w = "○" if all(r[c] == "○" for c in ("k27_step10", "値幅が縮んだ", "線の向こうに注文", "上の足と同じ向き")) else "×"
    if w != r["K27_line3"]: bad["合わせ"].append((i, w, r["K27_line3"]))
print("行", len(t), "照らした", n, "飛ばした", skip, {k: (len(v), v[:4]) for k, v in bad.items()})
m = t[t["組"] == "主"]; print("主", len(m), "今", m["K27_今"].value_counts().to_dict(), "→ line3", m["K27_line3"].value_counts().to_dict(), "形", t["形"].value_counts().to_dict())
miss = B.index[B["組_合わせ"].isin(["主", "重ね"]) & B["形"].isin(["e2", "c_cf"])].difference(t.index); print("数える行で k27b に無い", len(miss), B.loc[miss, "形"].value_counts().to_dict(), list(miss[:6]))
