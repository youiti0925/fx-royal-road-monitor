"""実験 / 売買未使用。dride31・r55 の列(作業役の表)のうち、60 分足の平均との位置・傾き・24 本の幅の中の位置を、別の計算で出して比べる。結果は見ない。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t")
h = m1.set_index("t").resample("60min", label="left", closed="left").agg({"BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
end = h.index.values + np.timedelta64(60, "m"); sma = h.BidClose.rolling(20).mean().values; cl = h.BidClose.values; hi = h.BidHigh.values; lo = h.BidLow.values
for nm, f in (("別ルート dride31", "research_pdca/v9_maride/tables/dride31_columns.csv"), ("ボリンジャー r55", "research_pdca/bb_playbook/tables/r55_columns.csv")):
    c = pd.read_csv(R + f, comment="#"); s = pd.read_csv(R + ("research_pdca/v9_maride/tables/dride29_stops.csv" if "dride31" in f else "research_pdca/bb_playbook/tables/r53_stops.csv"), comment="#")
    c = c.merge(s[["row", "N", "late_price"]], on=["row", "N"], suffixes=("", "_s")); sg = np.where(c.side.str.upper() == "BUY", 1, -1); out = []
    for t, e, g in zip(c.late_utc, c.late_price if "late_price" in c else c.late_price_s, sg):
        i = np.searchsorted(end, np.datetime64(pd.Timestamp(t)), side="right") - 1
        H, L = hi[i - 23:i + 1].max(), lo[i - 23:i + 1].min()
        out.append((g * (cl[i] - sma[i]) * 100, g * (sma[i] - sma[i - 5]) * 100, (e - L) / (H - L) if g > 0 else (H - e) / (H - L)))
    o = np.array(out)
    print(nm, len(c), "行。差の最大: 平均との位置", f"{np.abs(o[:,0]-c.ma60_side_pips).max():.2f} pips / 傾き {np.abs(o[:,1]-c.ma60_slope_pips).max():.2f} pips / 24 本の中の位置 {np.abs(o[:,2]-c.pos24).max():.3f}")
