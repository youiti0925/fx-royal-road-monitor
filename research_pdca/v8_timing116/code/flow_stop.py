"""別ルートの実験(所有者 M654)。王道の検証ではない。門は通っていない。
絵(flow_1/2.png、24 回)で見えた事:勝った回は、入ってからほとんど逆へ行かない(8 回のうち 6 回が −20 pips 以内)。負けた回は深く逆へ行く。
所有者の決まり「損切りは近く。間違っていたらすぐ切る」を入れて数える:10 日・15 日の流れ × 4 つの時刻の 8 通りに、損切り S pips(15・20・30・50・なし)を付ける。
1 分足を順に見て、S pips 逆へ行ったらそこで閉じる(−S−費用)。行かなければ 24 時間後に閉じる。費用 0.5。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f") + pd.Timedelta(hours=9); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")].reset_index(drop=True)
T = m[tc].values; H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values
g = pd.read_csv(R + "research_pdca/v8_timing116/tables/flow_daily.csv", parse_dates=["t"]); g = g[g.N.isin([10, 15])].reset_index(drop=True)
i0 = np.searchsorted(T, g.t.values); nxt = g.groupby(["H", "N"]).t.shift(-1)
mae = []
for k, (i, sg, r) in enumerate(zip(i0, g.sg, g.r)):
    e = C[i]; j1 = i + int(round(((r + .5) / 100 / sg + e) * 0)) ; t1 = np.searchsorted(T, np.datetime64(g.t[k] + pd.Timedelta(days=1))) if pd.isna(nxt[k]) else np.searchsorted(T, nxt[k].to_datetime64())
    seg = slice(i + 1, t1 + 1); mae.append(((L[seg].min() - e) if sg > 0 else (e - H[seg].max())) * 100 if t1 > i else 0)
g["mae"] = mae
g["per"] = pd.cut(g.t, pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"])
for (Hh, N), x in g.groupby(["H", "N"]):
    for S in (15, 20, 30, 50, None):
        r = x.r if S is None else np.where(x.mae <= -S, -S - .5, x.r); y = x.assign(r2=r)
        print(f"{Hh:02d}時 {N}日 損切り{S if S else 'なし':>3} {len(y)}回 勝{(y.r2 > 0).mean():.0%} 計{y.r2.sum():+.0f} |", " ".join(f"{p} {z.r2.sum():+.0f}" for p, z in y.groupby("per", observed=True)), f"| 勝ち平均 {y.r2[y.r2 > 0].mean():+.0f} 負け平均 {y.r2[y.r2 <= 0].mean():+.0f}")
