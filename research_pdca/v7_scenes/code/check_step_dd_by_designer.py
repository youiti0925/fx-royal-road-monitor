"""実験。観測専用 / READY通知不可 / 売買未使用。入った後の値動きの記録(step_dd_motion_after)を、係のコードを使わずに作り直して照らす。
違いの数だけ出す。入った後の中身・勝ち負け・合計は出さない。python -B check_step_dd_by_designer.py"""
import glob
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]; R = H.parents[1]
P = []
for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
    for c in pd.read_csv(f, chunksize=200000):
        t = pd.to_datetime(c["DateTime"], format="%m/%d/%Y %H:%M:%S.%f"); k = (t >= "2022-02-11") & (t < "2024-02-01")
        if k.any(): P.append(c[k].assign(t=t[k]).drop(columns="DateTime"))
M = pd.concat(P).drop_duplicates("t").sort_values("t").set_index("t")
A = pd.read_csv(H / "tables/step_dd_motion_after.csv.gz", comment="#"); A["time_utc"] = pd.to_datetime(A.time_utc)
T = pd.read_csv(H / "tables/step_cy_trades.csv.gz", comment="#", dtype=str).set_index("id")
bad = dict(pl=0, best=0, miss=0, dip=0, body=0, end=0); n = 0
for i, g in A.groupby("id"):
    r = T.loc[i]; s = 1 if r["向き"] == "買い" else -1; p = "Bid" if s > 0 else "Ask"; t0 = pd.Timestamp(r["入る時刻_utc"])
    e, st, tp = (float(r[k]) for k in ("入る値段", "損切り", "利確")); risk = s * (e - st)
    m = M.loc[t0 - pd.Timedelta(days=3): t0 + pd.Timedelta(days=5)]
    hi, lo = (m[p + "High"], m[p + "Low"]) if s > 0 else (-m[p + "Low"], -m[p + "High"]); op, cl = s * m[p + "Open"], s * m[p + "Close"]
    b = pd.DataFrame(dict(o=op.resample("5min").first(), h=hi.resample("5min").max(), l=lo.resample("5min").min(), c=cl.resample("5min").last())).dropna()
    end = b.index + pd.Timedelta("5min"); bh, bl = b.h.values, b.l.values
    pk = [k for k in range(2, len(b) - 2) if bh[k] > max(bh[k-2:k]) and bh[k] >= max(bh[k+1:k+3])]; vl = [k for k in range(2, len(b) - 2) if bl[k] < min(bl[k-2:k]) and bl[k] <= min(bl[k+1:k+3])]
    a = m.loc[t0:]; hit = ((hi.loc[t0:] >= s * tp - 1e-9) | (lo.loc[t0:] <= s * st + 1e-9)).values; stop = int(np.argmax(hit)) if hit.any() else len(a)
    bad["end"] += int(g.time_utc.max() > a.index[min(stop, len(a) - 1)] + pd.Timedelta("1min"))
    c1, h1 = cl.loc[t0:], hi.loc[t0:]
    for q in g.itertuples():
        n += 1; L = q.time_utc - pd.Timedelta("1min")
        if L not in c1.index: bad["pl"] += 1; continue
        bad["pl"] += abs((c1[L] - s * e) / risk - q.pl_R) > .006; bad["best"] += abs(max(0, (h1.loc[:L].max() - s * e) / risk) - q.best_R) > .006
        top, miss = -9e9, 0
        for k in pk:
            if end[k + 2] > q.time_utc: break
            if end[k] <= t0: continue
            if bh[k] > top: top = bh[k]
            else: miss += 1
        bad["miss"] += miss != q.miss_total
        d = [k for k in vl if end[k + 2] <= q.time_utc]; bad["dip"] += abs(s * bl[d[-1]] - q.dip_px) > 6e-4 if d else 0
        cb = [k for k in range(len(b)) if t0 < end[k] <= q.time_utc and b.c.values[k] > b.o.values[k]] if n % 25 == 0 else None
        if cb: bad["body"] += abs((b.c.values[cb[-1]] - b.o.values[cb[-1]]) * 100 - q.in_body_pips) > .06
print("場面", A.id.nunique(), "行", n, "違い", bad)
