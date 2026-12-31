"""別ルートの実験(当初の話)。王道の検証ではない。門は通っていない。
絵(scene_win.png / scene_lose.png、24 回)で見えた違いを半年分 11,333 回で数える:
勝ち=60 分の平均が入る向きに傾いていて、値段が平均の入る向き側にある。負け=平均が逆に傾いている所で入る(下げの途中で買う、上げの途中で売る)。
傾き = 60 分平均の 30 分での変化(入る向きを +、pips)。位置 = 終値 − 60 分平均(入る向きを +、pips)。入る足までの値だけ使う。結果は use_hints.csv の x0(±10)と x1。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
T = m[tc].values; C = m.BidClose.values; ma = pd.Series(C).rolling(60).mean().values; ma240 = pd.Series(C).rolling(240).mean().values
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
g = s.merge(pd.read_csv(R + "research_pdca/v8_timing116/tables/use_hints.csv", dtype={"id": str}), on="id"); g["t"] = pd.to_datetime(g.time_utc)
i = np.searchsorted(T, g.t.values) - 1; sg = np.where(g.side == "買い", 1, -1)
g["slope"] = (ma[i] - ma[i - 30]) * sg * 100; g["pos"] = (C[i] - ma[i]) * sg * 100; g["slope240"] = (ma240[i] - ma240[i - 120]) * sg * 100; g["half"] = np.where(g.t < "2022-12-01", "前", "後")
g[["id", "slope", "pos", "slope240"]].to_csv(R + "research_pdca/v8_timing116/tables/scene_ma.csv", index=False)
def rep(nm, k):
    print(nm, " | ".join(f"{h} {len(x)}回 勝{(x.x0 > 0).mean():.0%} ±10 {x.x0.sum():+.0f} X1 {x.x1.sum():+.0f}" for h, x in g[k].groupby("half", sort=False)))
for lo, hi in ((-99, -5), (-5, -2), (-2, 0), (0, 2), (2, 5), (5, 99)): rep(f"60分平均の傾き {lo}〜{hi}", (g.slope >= lo) & (g.slope < hi))
for lo, hi in ((-99, -10), (-10, -3), (-3, 0), (0, 3), (3, 10), (10, 99)): rep(f"平均からの位置 {lo}〜{hi}", (g.pos >= lo) & (g.pos < hi))
rep("傾き+ かつ 位置+", (g.slope > 0) & (g.pos > 0)); rep("傾き− かつ 位置−", (g.slope < 0) & (g.pos < 0)); rep("傾き+ 位置−(押し)", (g.slope > 0) & (g.pos < 0)); rep("傾き− 位置+(逆へ伸びた)", (g.slope < 0) & (g.pos > 0))
for lo, hi in ((-99, -5), (-5, 0), (0, 5), (5, 99)): rep(f"4時間平均の傾き {lo}〜{hi}", (g.slope240 >= lo) & (g.slope240 < hi))
