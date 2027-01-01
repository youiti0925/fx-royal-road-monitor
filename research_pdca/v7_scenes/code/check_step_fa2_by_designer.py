"""実験。観測専用 / 売買未使用。AI 本人の別計算: FA2 の K14_main(値段・○×)、K25_main(どちらか × なら ×)、K40_side(線が入る向きの支え側か)。勝ち負けは読まない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE / "code"))
import numpy as np, pandas as pd
import step_ba_table as A
T = HERE / "tables"
rd = lambda f: pd.read_csv(T / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
B = rd("step_dw7_main.csv.gz"); a = rd("step_fa2_cols.csv.gz")
ids = B.index[B["組_合わせ"].isin(["主", "重ね"]) & B.形.isin(["e2", "c_cf"])]
d = A.load()[2]
tcol = next(c for c in B.columns if c.startswith("入る時刻"))
PIV = {}
def piv(tf, sg):
    if (tf, sg) not in PIV:
        h = d.arr[tf][1] if sg > 0 else -d.arr[tf][2]; x = np.asarray(h, float)
        PIV[tf, sg] = np.array([i for i in range(2, len(x) - 2) if x[i] >= max(x[i-2], x[i-1]) and x[i] >= max(x[i+1], x[i+2])])
    return PIV[tf, sg]
M1 = {"M5": 5, "M15": 15}
def order(j, tf, sg):
    e = d.end[tf][j]; a0, z = d.n_at("M1", e - np.timedelta64(M1[tf], "m")), d.n_at("M1", e)
    if z - a0 < 2: return 0
    h, l = d.arr["M1"][1][a0:z], d.arr["M1"][2][a0:z]
    hi, lo = (h.argmax(), l.argmin()) if sg > 0 else (l.argmin(), h.argmax())
    return int(np.sign(lo - hi))  # +1: 高値の後に安値
def k14(t, tf, sg):
    n = d.n_at(tf, t); _, h, l, c = d.arr[tf]
    H, L, C = (h, l, c) if sg > 0 else (-l, -h, -c)
    P = piv(tf, sg); P = P[(P + 2 <= n - 1) & (P >= n - 500)]
    if not len(P): return None
    if C[n-1] > H[P[-1]] + 1e-9 and n - 1 - P[-1] >= 2: p, q = P[-1], n - 1
    else:
        k = [i for i in range(1, len(P)) if H[P[i]] > H[P[i-1]] + 1e-9 and P[i] - P[i-1] >= 2]
        if not k: return None
        p, q = P[k[-1]-1], P[k[-1]]
    best = (L[p+1:q].min(), p + 1 + int(L[p+1:q].argmin()))
    if order(p, tf, sg) > 0 and L[p] <= best[0]: best = (L[p], p)
    if order(q, tf, sg) < 0 and L[q] < best[0]: best = (L[q], q)
    return round(sg * best[0], 3), "×" if (C[best[1]+1:n] < best[0] - 1e-9).any() else "○", round(float((best[0] - C[best[1]+1:n].min()) * 100), 1) if best[1] + 1 < n else None
bad = []; wid = []
for i in ids:
    r = k14(np.datetime64(B.at[i, tcol], "ns"), a.at[i, "K14_足"], 1 if B.at[i, "向き"] == "買い" else -1)
    if r is None: bad.append((i, "読めない", a.at[i, "K14_main"])); continue
    if r[1] != a.at[i, "K14_main"] or abs(r[0] - float(a.at[i, "K14_main_値段"] or 0)) > .0006: bad.append((i, r, a.at[i, "K14_main"], a.at[i, "K14_main_値段"]))
    w = a.at[i, "K14_抜けた幅pips"]
    if r[2] is None or abs(r[2] - float(w)) > .11: wid.append((i, r[2], w, r[1]))
print("K14 見た", len(ids), "違い", len(bad), bad[:6]); print("幅(場面の足の終値で測ると違う)", len(wid), wid[:4])
fa = rd("step_fa_cols.csv.gz"); print("K25 の列", [c for c in fa if "K25" in c])
g = rd("step_fg_k40.csv.gz"); f = lambda s: pd.to_numeric(s, errors="coerce")
o = g.loc[ids]; o = o[o.K40_side == "○"]; s = np.where(o.向き == "買い", 1, -1); z = (f(o["入る時の5分足の終値"]) - f(o["線の値段"])) * s * 100
print("K40 ○", len(o), "線が反対側に 3 pips 超", int((z < -3.05).sum()), "線の値段が空", int(z.isna().sum()), o.loc[z.isna(), ["帯の名前", "帯_下", "帯_上"]].head(3).values.tolist())
lo, hi = f(o["帯_下"]), f(o["帯_上"]); px = f(o["入る時の5分足の終値"]); zz = np.where(s > 0, (px - lo) * 100, (hi - px) * 100)
print("帯の外側の端より反対側", int((zz < -0.05).sum()), o.index[zz < -0.05][:5].tolist())
