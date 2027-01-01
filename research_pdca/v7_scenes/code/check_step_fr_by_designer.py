"""実験。観測専用 / READY通知不可 / 売買未使用。AI(設計者)の別計算: K57(利確が大きい線の所か)。係の部品を使わず、足から山谷を数え直す。勝ち負けは読まない。
決まり: 利確の壁の種類に「1時間足の小さい山谷」以外がある → ○。無ければ、利確の前後 3 pips に 1円の節目・日足/週足の確定した山谷(抜かれた物も)・終値で抜かれていない4時間足の山谷があれば ○。見る本数は K10 と同じ(日足 800・週足 200・4時間足 600。それより昔は抜かれていない日足・週足と、利確の先の側の日足)。
山谷は左右 5 本(read の WING)。python -B check_step_fr_by_designer.py"""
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
B, F = rd("step_dw7_main.csv.gz"), rd("step_fr_cols.csv.gz"); W = 5; LAST = dict(W=200, D=800, H4=600)
P = {}
for tf in ("W", "D", "H4"):
    o, h, l, c = (np.asarray(x, float) for x in d.arr[tf]); n = len(h); end = np.asarray(d.end[tf], "datetime64[ns]")
    hi = [j for j in range(W, n - W) if h[j] >= h[j - W:j].max() and h[j] >= h[j + 1:j + W + 1].max()]; lo = [j for j in range(W, n - W) if l[j] <= l[j - W:j].min() and l[j] <= l[j + 1:j + W + 1].min()]
    P[tf] = (end, c, {1: (np.array(hi), h[hi]), -1: (np.array(lo), l[lo])})
out = []
for i, r in B.iterrows():
    sg = 1 if r["向き"] == "買い" else -1; tp = float(r["利確"]); Te = np.datetime64(r["入る時刻_utc"][:16], "ns"); why = []
    if [x for x in r["利確の種類"].split("・") if x and x != "1時間足の小さい山谷"]: out.append((i, "○", "壁")); continue
    if abs(tp - round(tp)) <= .03 + 1e-9: why.append("1円")
    for tf in ("W", "D", "H4"):
        end, c, S = P[tf]; k = int(np.searchsorted(end, Te, "right"))
        for s in (1, -1):
            J, px = S[s]; ok = (J + W < k) & ((J >= k - LAST[tf]) | (tf != 'H4')) & (np.abs(px - tp) <= .03 + 1e-9)
            for j, p in zip(J[ok], px[ok]):
                broken = bool(len(c[j + 1:k]) and ((c[j + 1:k] - p) * s).max() > .01 + 1e-9)
                if not broken or (tf != "H4" and (j >= k - LAST[tf] or (tf == "D" and s == sg))): why.append(f"{tf}{'山' if s > 0 else '谷'}{'抜' if broken else ''}")
    out.append((i, "○" if why else "×", "・".join(why)))
X = pd.DataFrame(out, columns=["id", "mine", "why"]).set_index("id"); D = X.mine != F.K57_main.reindex(X.index)
print(len(X), "違い", int(D.sum())); M = B["組_合わせ"] == "主"; print("主", F.K57_main[M].value_counts().to_dict(), "私", X.mine[M].value_counts().to_dict())
print(X[D].join(F[["K57_main", "K57_近い線の種類", "K57_近い線の抜け", "利確", "利確の種類"]]).head(25).to_string())
