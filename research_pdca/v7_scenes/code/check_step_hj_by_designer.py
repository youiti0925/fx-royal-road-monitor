"""実験。観測専用 / 売買未使用。AI 本人の別計算: J1・J8・J9。勝ち負けは読まない。入る時刻より前に終わった 1 分足だけ。"""
import glob
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; T = R / "research_pdca/v7_scenes/tables"
L = []
for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
    x = pd.read_csv(f); x["t"] = pd.to_datetime(x.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); L.append(x[(x.t < "2024-02-01") & (x.t >= "2022-02-11")])
m = pd.concat(L).drop_duplicates("t").sort_values("t").reset_index(drop=True)
t = m.t.values; bid = m.BidClose.values; mid = (m.BidClose + m.AskClose).values / 2; sp = (m.AskClose - m.BidClose).values * 100; rng = (m.BidHigh - m.BidLow).values * 100
a = pd.read_csv(T / "step_hj_ways2.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id"); num = lambda s: pd.to_numeric(s, errors="coerce")
out = []
for i, r in a.iterrows():
    n = int(np.searchsorted(t, np.datetime64(r["入る時刻_utc"]), "left")); s = 1 if r["向き"] == "買い" else -1   # 足の名前は始まりの時刻。n-1 まで終わっている
    o = dict(id=i)
    if n > 62:
        dm = np.diff(mid[n-61:n]) * s; z = sp[n-60:n]; up, dn = z[dm > 1e-9], z[dm < -1e-9]; o["J1"] = up.mean() / dn.mean() if len(up) > 4 and len(dn) > 4 else np.nan
        db = np.abs(np.diff(bid[n-61:n])); o["J8"] = db.max() / db.sum() if db.sum() > 0 else np.nan
    if n > 2900 and r.J9 != "分からない":
        c = bid[n-2880:n]; v = []
        for k in ("3", "6", "12"):
            th = float(r[f"J9_θ{k}_pips"]) / 100; up = None; hi = lo = c[0]; e = c[0]
            for p in c[1:]:
                if up is None:
                    hi, lo = max(hi, p), min(lo, p)
                    if p <= hi - th + 1e-9: up, e, st = False, p, p
                    elif p >= lo + th - 1e-9: up, e, st = True, p, p
                elif up:
                    if p > e: e = p
                    elif p <= e - th + 1e-9: up, e, st = False, p, p
                else:
                    if p < e: e = p
                    elif p >= e + th - 1e-9: up, e, st = True, p, p
            v.append(np.nan if up is None else abs(e - st) / th * (1 if up else -1) * s)
        o["J9"] = np.mean(v)
    out.append(o)
q = pd.DataFrame(out).set_index("id")
for c, tol in (("J1", .002), ("J8", .001), ("J9", .01)):
    b = num(a[c]); w = (q[c] - b).abs(); ok = b.notna() & q[c].notna(); print(c, "比べた", int(ok.sum()), "違い", int((w[ok] > tol).sum()), "片方だけ", int((b.notna() ^ q[c].notna()).sum()), list(w[ok][w[ok] > tol].index[:5]), [(q[c][k], a.at[k, c]) for k in w[ok][w[ok] > tol].index[:3]])
