"""実験。観測専用 / READY通知不可 / 売買未使用。比べる入り方 e0・e1 の損切り(5 分足の直近の山谷の外 1 pip)と、三角の両側の注文の幅を、係のコードを使わずに照らす。
勝ち負けは出さない。python -B check_step_d65_by_designer.py"""
import glob
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parents[1]; R = H.parents[1]; P = []
for f in sorted(glob.glob(str(R / "data/ohlc/fxcm_m1/USDJPY_m1_202[1234]*.csv.gz"))):
    c = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose", "AskOpen"]); t = pd.to_datetime(c.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); k = (t >= "2022-01-01") & (t < "2024-02-01")
    if k.any(): P.append(c[k].assign(t=t[k]).drop(columns="DateTime"))
M = pd.concat(P).drop_duplicates("t").sort_values("t").set_index("t")
b = pd.DataFrame(dict(h=M.BidHigh.resample("5min").max(), l=M.BidLow.resample("5min").min())).dropna(); end = (b.index + pd.Timedelta("5min")).values; h, l = b.h.values, b.l.values; n = len(b)
up = np.zeros(n, bool); dn = np.zeros(n, bool)
up[2:-2] = (h[2:-2] > np.maximum(h[:-4], h[1:-3])) & (h[2:-2] >= np.maximum(h[3:-1], h[4:])); dn[2:-2] = (l[2:-2] < np.minimum(l[:-4], l[1:-3])) & (l[2:-2] <= np.minimum(l[3:-1], l[4:]))
E = pd.read_csv(H / "tables/step_d65_e0e1.csv.gz", comment="#").merge(pd.read_csv(H / "tables/step_d65_lines.csv.gz", comment="#"), on="id")
Q = E[E["延ばす線"] == "×"]; out = {}
for e in ("e0", "e1", "e2"):
    g = Q[(Q[e + "_status"] == "入る") & Q[e + "_t"].notna()]; d = px = 0; ex = []
    for r in g.itertuples():
        T = np.datetime64(getattr(r, e + "_t")); sg = 1 if r.向き == "買い" else -1; L = float(r[E.columns.get_loc("線の値段_入る時") + 1])
        i = int(np.searchsorted(end, T, "right")) - 3          # 右 2 本まで閉じた最後の山谷
        idx = np.arange(max(0, i - 3000), i + 1); ok = idx[(dn if sg > 0 else up)[idx] & ((l if sg > 0 else -h)[idx] < sg * L)]
        my = None if len(ok) == 0 else round((l if sg > 0 else h)[ok[-1]] - sg * .01, 3)
        bad = my is None or abs(my - getattr(r, e + "_stop")) > 6e-4; d += bad; ex += [r.id] if bad and len(ex) < 4 else []
        o = M.at[pd.Timestamp(T), "AskOpen" if sg > 0 else "BidOpen"] if pd.Timestamp(T) in M.index else np.nan; px += not abs(o - getattr(r, e + "_px")) < 6e-4
    out[e] = (len(g), d, px, ex)
print("水平・首の線だけ。入り方:(行, 損切りの違い, 入る値段の違い, 例)", out)
k = pd.read_csv(H / "tables/step_d65_k.csv.gz", comment="#")
for s, sg in (("buy", 1), ("sell", -1)):
    a, st, tp = (k[f"w2_{s}_{c}"] for c in ("px", "stop", "target")); w, g = sg * (a - st) * 100, sg * (tp - a) * 100; v = a.notna() & st.notna()
    print(s, "行", int(v.sum()), "損切りが逆側", int((w[v] <= 0).sum()), "利確が逆側", int((g[v & tp.notna()] <= 0).sum()), "倍率の違い", int((abs(g / w - k[f"w2_{s}_rr"])[v & tp.notna()] > .02).sum()))
print("買いの損切り=売りの入る 1 pip 外か", ((k.w2_buy_stop - k.w2_sell_px).abs() * 100).describe()[["min", "50%", "max"]].round(2).to_dict())
import sys
if "--ties" in sys.argv:
    # 係と同じ山谷の決まり(左右 2 本以上。同じ値段が並んでもよい)で、もう一度照らす
    hs, ls = pd.Series(h), pd.Series(l); up2 = (hs >= hs.rolling(5, center=True).max()).values; dn2 = (ls <= ls.rolling(5, center=True).min()).values
    for e in ("e0", "e1", "e2"):
        g = Q[(Q[e + "_status"] == "入る") & Q[e + "_t"].notna()]; d = 0; ex = []; none = 0
        for r in g.itertuples():
            T = np.datetime64(getattr(r, e + "_t")); sg = 1 if r.向き == "買い" else -1; L = float(r[E.columns.get_loc("線の値段_入る時") + 1])
            i = int(np.searchsorted(end, T, "right")) - 3; idx = np.arange(max(0, i - 3000), i + 1)
            ok = idx[(dn2 if sg > 0 else up2)[idx] & ((l if sg > 0 else -h)[idx] < sg * L)]; my = None if len(ok) == 0 else round((l if sg > 0 else h)[ok[-1]] - sg * .01, 3)
            bad = my is None or abs(my - getattr(r, e + "_stop")) > 6e-4; d += bad; none += my is None; ex += [(r.id, my, getattr(r, e + "_stop"), L)] if bad and len(ex) < 8 else []
        print(e, len(g), "違い", d, "山谷なし", none, ex)
if "--why" in sys.argv:
    for i in ("R0260", "R0420", "R0429", "R0540"):
        r = E[E.id == i].iloc[0]; T = np.datetime64(r.e2_t); sg = 1 if r["向き"] == "買い" else -1; L = float(r["線の値段_入る時"]); j = int(np.searchsorted(end, T, "right")) - 3
        idx = np.arange(j - 400, j + 1); m = idx[(dn if sg > 0 else up)[idx]][-8:]
        print(i, r["向き"], r["線の種類"], "線", L, "入", r.e2_px, "損", r.e2_stop, "T", T, [(str(end[q])[5:16], round((l if sg > 0 else h)[q], 3)) for q in m])
