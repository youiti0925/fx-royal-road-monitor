"""別ルートの実験。王道の検証ではない。門は通っていない。
wave_exit で出た「入って 3〜5 分で 10 pips 以上走った回は、その先も進む」を、線なしの形で、形を探してよい期間の全部
(2022-02-11〜2024-01-31、所有者 M627)で確かめる。3 分で X pips 以上動いた 1 分足の終値で同じ向きに入り、n 分後に出る。費用 0.5。
注意:データは買値だけ。急に動く時は売値との差が広がるので、本当の費用は 0.5 より大きい。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")]
T = m[tc].values.astype("datetime64[m]").astype(np.int64); C = m.BidClose.values; day = m[tc].values
per = np.where(day < np.datetime64("2022-08-11"), "22年2〜8月", np.where(day < np.datetime64("2023-02-11"), "22年8月〜23年2月", np.where(day < np.datetime64("2023-08-11"), "23年2〜8月", "23年8月〜24年1月")))
n = len(C); idx = np.arange(40, n - 65); ok = (T[idx] - T[idx - 30] == 30) & (T[idx + 60] - T[idx] == 60); idx = idx[ok]
rows = []
for W in (1, 3, 5):
    mv = (C[idx] - C[idx - W]) * 100
    for X in (5, 7, 10, 15, 20, 30):
        hit = np.abs(mv) >= X; j = idx[hit]; sg = np.sign(mv[hit])
        keep = np.ones(len(j), bool); last = -10**9
        for k in range(len(j)):                                   # 同じ走りを何度も数えない(10 分あける)
            if T[j[k]] - last < 10: keep[k] = False
            else: last = T[j[k]]
        j, sg = j[keep], sg[keep]
        for Hn in (3, 5, 12, 30, 60):
            r = (C[j + Hn] - C[j]) * 100 * sg - 0.5
            for p in np.unique(per): 
                x = r[per[j] == p]; rows.append(dict(W=W, X=X, H=Hn, per=p, n=len(x), mean=x.mean() if len(x) else np.nan, win=(x > 0).mean() if len(x) else np.nan))
o = pd.DataFrame(rows); o.to_csv(R + "research_pdca/v8_timing116/tables/burst.csv", index=False)
g = o.pivot_table(index=["W", "X", "H"], columns="per", values="mean"); cn = o.pivot_table(index=["W", "X", "H"], columns="per", values="n")
g["min"] = g.min(axis=1); g["n_min"] = cn.min(axis=1); pd.set_option("display.width", 200)
print(g.round(2).sort_values("min", ascending=False).head(25).to_string())
print("4 つの期間すべてでプラスの形:", int((g["min"] > 0).sum()), "/", len(g))
