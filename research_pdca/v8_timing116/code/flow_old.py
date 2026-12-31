"""別ルートの実験(所有者 M655「試していいけど」)。王道の検証ではない。門は通っていない。
2022〜2023 年で黒字だった「10 日・15 日の流れの向きに、毎日決まった時刻に入って 24 時間後に閉じる」を、形を変えずに 2015〜2021 年のドル円で数える。
決まり(動かす前にここに書いた。変えない):N = 10・15 日、時刻 = 日本時間 7・9・15・21 時の 8 通り。損切りなしと、損切り 50 pips の 2 つ。費用 0.5 pips。年ごとに出す。
2015〜2021 年のデータは、ここで初めて勝ち負けに使う(それまでは向きの下準備だけ。M446)。結果を見てから N や時刻を選び直さない。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f, usecols=[0, 2, 3, 4]) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1_old/USDJPY_m1_20*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f") + pd.Timedelta(hours=9); m = m.sort_values(tc).reset_index(drop=True)
T = m[tc].values; H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values; s = pd.Series(C, index=m[tc]); print(m[tc].min(), m[tc].max(), len(m))
for Hh in (7, 9, 15, 21):
    d = s[(s.index.hour == Hh) & (s.index.minute == 0)]; d = d[d.index.dayofweek < 5]; d = d[~d.index.duplicated()]
    for N in (10, 15):
        sg = np.sign(d - d.shift(N)); r = (d.shift(-1) - d) * 100 * sg - .5; ok = sg.notna() & (sg != 0) & r.notna()
        x = pd.DataFrame(dict(t=d.index[ok], r=r[ok].values, sg=sg[ok].values, t1=d.index.to_series().shift(-1)[ok].values)); mae = []
        for t0, t1, g in zip(x.t.values, x.t1.values, x.sg):
            i, j = np.searchsorted(T, t0), np.searchsorted(T, t1); e = C[i]; mae.append(((L[i + 1:j + 1].min() - e) if g > 0 else (e - H[i + 1:j + 1].max())) * 100 if j > i else 0)
        x["r50"] = np.where(np.array(mae) <= -50, -50.5, x.r); y = x.t.dt.year
        print(f"{Hh:02d}時 {N}日 {len(x)}回 | 損切りなし 勝{(x.r > 0).mean():.0%} 計{x.r.sum():+.0f}:", " ".join(f"{k} {v:+.0f}" for k, v in x.groupby(y).r.sum().items()),
              f"| 損切り50 勝{(x.r50 > 0).mean():.0%} 計{x.r50.sum():+.0f}:", " ".join(f"{k} {v:+.0f}" for k, v in x.groupby(y).r50.sum().items()))
