"""別ルートの実験(所有者 M654)。王道の検証ではない。門は通っていない。
flow_hour.py で 4 期間とも + だったのは「10 日の流れの向きに持つ」だけ。重ならない売買として数え直す。
毎日 1 回、日本時間 H 時の値段で、N 日前の同じ時刻より上なら買い・下なら売り、24 時間後に閉じる(週末をまたぐ分は次の同じ時刻の足)。費用 0.5 pips。
N = 5, 7, 10, 15, 20 日、H = 7, 9, 15, 21 時を全部並べる(1 つだけ選ばない)。4 期間、勝率、pips、月ごと。
N 日前の値段は 2022-02-11 より前が要らないよう、最初の N 日は入らない。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")]
s = m.set_index(tc).BidClose; s.index = s.index + pd.Timedelta(hours=9)   # 日本時間
rows = []
for Hh in (7, 9, 15, 21):
    d = s[(s.index.hour == Hh) & (s.index.minute == 0)]; d = d[d.index.dayofweek < 5]   # 平日のその時刻の 1 分足の終値
    for N in (5, 7, 10, 15, 20):
        sg = np.sign(d - d.shift(N)); r = (d.shift(-1) - d) * 100 * sg - .5; ok = sg.notna() & (sg != 0) & r.notna()
        x = pd.DataFrame(dict(t=d.index[ok], r=r[ok].values, sg=sg[ok].values))
        x["per"] = pd.cut(x.t, pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"])
        mo = x.groupby(x.t.dt.to_period("M")).r.sum()
        print(f"{Hh:02d}時 {N:2d}日 {len(x)}回 勝{(x.r > 0).mean():.0%} 計{x.r.sum():+.0f} |", " ".join(f"{p} {(y.r > 0).mean():.0%} {y.r.sum():+.0f}" for p, y in x.groupby("per", observed=True)),
              f"| 買い {x[x.sg > 0].r.sum():+.0f}({(x.sg > 0).sum()}回) 売り {x[x.sg < 0].r.sum():+.0f}({(x.sg < 0).sum()}回) | 月 黒{int((mo > 0).sum())} 赤{int((mo <= 0).sum())} 最悪{mo.min():+.0f} | 1回の負けの最大 {x.r.min():+.0f}")
        x["H"] = Hh; x["N"] = N; rows.append(x)
pd.concat(rows).to_csv(R + "research_pdca/v8_timing116/tables/flow_daily.csv", index=False)
