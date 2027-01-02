"""別ルートの実験(所有者 M654)。王道の検証ではない。門は通っていない。
learn.py(特徴 70 個を機械に探させた)で、±10 pips の向きは 1 分足の形からは当たらなかった。効いたのは「大きい流れ」と「時刻」だけ。そこで 2 つを直接数える。
(1) 大きい流れ:W 分前より上なら買い・下なら売りで、その後 60 分・240 分・1440 分の pips(費用なし、5 分ごとの全部の時点の平均)。W = 4 時間、1 日、3 日、5 日、10 日。
(2) 時刻:日本時間の 1 時間ごとに、その 1 時間の始まりで買って終わりで売った pips の平均と、上がった日の割合。4 期間。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")].reset_index(drop=True)
s = m.set_index(tc).BidClose.resample("5min").last().dropna()   # 5 分ごと。休みの間は抜ける
per = pd.cut(s.index, pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"])
print("(1) 大きい流れの向きに持った時の平均 pips(足の数で数える。1 日=288 本)")
for W, nm in ((48, "4時間"), (288, "1日"), (864, "3日"), (1440, "5日"), (2880, "10日")):
    d = np.sign(s - s.shift(W))
    for Fw, fn in ((12, "60分"), (48, "4時間"), (288, "1日")):
        f = (s.shift(-Fw) - s) * 100 * d
        print(f"  流れ{nm} → {fn}後:", " ".join(f"{p} {x.mean():+.2f}" for p, x in f.groupby(per, observed=True)), f"| 全体 {f.mean():+.2f}  買いだけ {((s.shift(-Fw) - s) * 100)[d > 0].mean():+.2f} 売りだけ {(-(s.shift(-Fw) - s) * 100)[d < 0].mean():+.2f}")
print("(2) 日本時間の 1 時間ごと(始まりで買い、終わりで売る)")
h = m.set_index(tc).BidClose.resample("1h").agg(["first", "last"]).dropna(); h["r"] = (h["last"] - h["first"]) * 100; h["jst"] = (h.index.hour + 9) % 24
hp = pd.cut(h.index, pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"])
for j in range(24):
    x = h[h.jst == j]; print(f"  {j:02d}時:", " ".join(f"{p} {y.r.mean():+.1f}({(y.r > 0).mean():.0%})" for p, y in x.groupby(hp[h.jst == j], observed=True)), f"| 全体 {x.r.mean():+.2f} {len(x)}日")
