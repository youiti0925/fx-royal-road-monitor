"""実験・観測専用。手順 HA(入った後の印)の P2 の時刻・A4・A5・A6 を、係のコードを読まずに HINT_PLAN 直し 3 だけから計算し直して照らす。勝ち負けは出さない。"""
import glob
from pathlib import Path
import numpy as np, pandas as pd
F = Path(__file__).resolve().parents[1]; R = F.parents[1]; rd = lambda n: pd.read_csv(F / "tables" / n, dtype=str, keep_default_na=False, comment="#")
M = rd("step_dw7_main.csv.gz"); Z = "X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split(); M = M[(M["組_合わせ"] == "主") & ~M["id"].str.replace("_cf", "").isin(Z)].sample(200, random_state=82); A = rd("step_ha_after.csv.gz"); A = A.set_index(["id", "時点の種類"])
o = []
for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
    d = pd.read_csv(f); d["DateTime"] = pd.to_datetime(d["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); o.append(d[(d.DateTime >= "2022-02-11") & (d.DateTime < "2024-02-01")])
m = pd.concat(o).drop_duplicates("DateTime").set_index("DateTime").sort_index(); T = m.index.values; X = {c: m[c].values for c in m}
n = bad = 0; ex = []
for r in M.itertuples():
    g = dict(zip(M.columns, r[1:])); buy = g["向き"] == "買い"; s = 1 if buy else -1; t0 = np.datetime64(g["入る時刻_utc"]); E, S, G = (float(g[c]) for c in ("入る値段", "損切り", "利確")); i0 = np.searchsorted(T, t0); side = "Bid" if buy else "Ask"
    hi, lo, cl = (X[side + c] for c in ("High", "Low", "Close")); best = E; ups = [t0]; p = {"P1": None, "P2": None}; i = i0
    while i < len(T) and (i == i0 or T[i] - T[i - 1] <= np.timedelta64(60, "m")):
        end = (lo[i] <= S or hi[i] >= G) if buy else (hi[i] >= S or lo[i] <= G)
        if end: break
        c1 = T[i] + np.timedelta64(1, "m"); fav = (hi[i] - E) if buy else (E - lo[i])
        if p["P1"] is None and fav >= abs(E - S) / 2 - 1e-9: p["P1"] = (i, c1, list(ups))
        if s * (cl[i] - best) > 1e-9: best = cl[i]; ups.append(c1)
        if p["P1"] and p["P1"][0] == i: p["P1"] = (i, c1, list(ups))
        gaps = np.diff(np.array(ups)).astype("timedelta64[m]").astype(int)
        if p["P2"] is None and len(gaps) >= 3:
            st = int((c1 - ups[-1]) / np.timedelta64(1, "m"))
            if st >= 5 and st >= 3 * np.median(gaps): p["P2"] = (i, c1, list(ups))
        if p["P1"] and p["P2"]: break
        i += 1
    for k, q in p.items():
        w = A.loc[(r.id, k)]; n += 1
        if q is None:
            if w["時点_utc"] != "": bad += 1; ex.append((r.id, k, "私=なし", w["時点_utc"]))
            continue
        i, c1, u = q; mine = str(c1)[:16]
        if w["時点_utc"][:16].replace(" ", "T") != mine: bad += 1; ex.append((r.id, k, mine, w["時点_utc"])); continue
        mins = int((c1 - t0) / np.timedelta64(1, "m")); stall = max(int((b - a) / np.timedelta64(1, "m")) for a, b in zip(u, u[1:] + [c1]))
        if w["A4"] != "分からない" and abs(float(w["A4"]) - stall / mins) > .006: bad += 1; ex.append((r.id, k, "A4", round(stall / mins, 3), w["A4"]))
        b = X["BidClose"]; j0 = int(np.searchsorted(T, c1 - np.timedelta64(30, "m"))) if mins > 30 else i0; path = np.diff(b[j0 - 1:i + 1]); v = s * path.sum() / max(np.abs(path).sum(), 1e-9)
        if w["A5"] != "分からない" and abs(float(w["A5"]) - v) > .006: bad += 1; ex.append((r.id, k, "A5", round(v, 3), w["A5"]))
print("照らした 場面×時点", n, "違い", bad); print(*ex[:12], sep="\n")
