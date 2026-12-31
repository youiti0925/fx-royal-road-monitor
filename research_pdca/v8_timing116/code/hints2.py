"""別ルートの実験。絵(勝ち 12・負け 12)で見えた事を数字で確かめる。王道の検証ではない。門は通っていない。
 階段 = 直前 n 分で、入る向きに進んだ幅 ÷ その間の 1 分足の動きの合計(1 に近いほど、まっすぐ階段のように進んだ)
 逆の急な動き = 直前 30 分の中で、入る向きと逆に一番大きく動いた 5 分の幅"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index(); c = m.BidClose
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_5days.csv", comment="#", dtype=str, keep_default_na=False)
h = pd.read_csv(R + "research_pdca/v8_timing116/tables/hints.csv").merge(s[["id", "time_utc", "side"]], on="id")
out = []
for _, r in h.iterrows():
    t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1
    if len(c.loc[t - pd.Timedelta(minutes=65):t - pd.Timedelta(minutes=1)]) < 40: continue   # 週明けなどで足が足りない
    d = dict(id=r.id, day=r.day, win=r.win)
    for n in (30, 60, 90, 180):
        x = c.loc[t - pd.Timedelta(minutes=n):t - pd.Timedelta(minutes=1)].values
        d[f"階段{n}"] = (x[-1] - x[0]) * sg / max(np.abs(np.diff(x)).sum(), 1e-9)
    x = c.loc[t - pd.Timedelta(minutes=35):t - pd.Timedelta(minutes=1)].values
    d["逆の急な動き30"] = max(0, ((x[:-5] - x[5:]) * sg).max() * 100)
    x = c.loc[t - pd.Timedelta(minutes=65):t - pd.Timedelta(minutes=1)].values
    d["逆の急な動き60"] = max(0, ((x[:-5] - x[5:]) * sg).max() * 100)
    d["同じ向きの急な動き30"] = max(0, ((x[-30:][5:] - x[-30:][:-5]) * sg).max() * 100)
    out.append(d)
o = pd.DataFrame(out); o.to_csv(R + "research_pdca/v8_timing116/tables/hints2.csv", index=False)
A = o[o.day == "2023-02-10"]; B = o[o.day != "2023-02-10"]
for col in o.columns[3:]:
    q = A[col].quantile([1/3, 2/3]).values
    def f(X): return " ".join(f"{g.win.sum()}/{len(g)}={g.win.mean():.0%}" for g in (X[X[col] <= q[0]], X[(X[col] > q[0]) & (X[col] <= q[1])], X[X[col] > q[1]]))
    print(f"{col}(分け目 {q[0]:.2f}, {q[1]:.2f}) 小・中・大  2/10: {f(A)} | 4日: {f(B)}")
