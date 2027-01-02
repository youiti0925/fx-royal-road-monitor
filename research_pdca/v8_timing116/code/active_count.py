"""別ルートの実験(所有者 M651、M653)。王道の検証ではない。門は通っていない。
active.csv(大きく動き出した最初の足 1,267 回)を、絵で見えた違いで分けて数える。その足までの値動きだけで分ける。
分け方:動いた向き(上・下)/その足の終値が直前 4 時間の高値・安値を越えたか/24 時間前より上か下か(大きい流れ)と同じ向きか。
結果:その足の終値から、動いた向きに 30 分後・60 分後の pips(費用なし)と、±10 pips のどちらに先に届くか(費用 0.5)。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")].reset_index(drop=True)
H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values; n = len(C)
g = pd.read_csv(R + "research_pdca/v8_timing116/tables/active.csv"); g = g[g.i > 1500].copy()
def first(i, sg):
    e = C[i]
    for j in range(i + 1, min(i + 240, n)):
        if (sg == 1 and L[j] <= e - .10) or (sg == -1 and H[j] >= e + .10): return -10.5
        if (sg == 1 and H[j] >= e + .10) or (sg == -1 and L[j] <= e - .10): return 9.5
    return (C[min(i + 240, n - 1)] - e) * sg * 100 - .5
g["brk"] = [(C[i] > H[i - 240:i].max()) if d > 0 else (C[i] < L[i - 240:i].min()) for i, d in zip(g.i, g.d20)]
g["big"] = [np.sign(C[i] - C[i - 1440]) == d for i, d in zip(g.i, g.d20)]
g["s30"] = g.f30 * g.d20; g["s60"] = g.f60 * g.d20; g["w"] = [first(i, int(d)) for i, d in zip(g.i, g.d20)]
g["per"] = pd.cut(pd.to_datetime(g.time), pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"])
def rep(nm, q): print(nm, len(q), "回 |", " ".join(f"{p} {len(x)}回 勝{(x.w > 0).mean():.0%} {x.w.sum():+.0f} 30分{x.s30.mean():+.1f}" for p, x in q.groupby("per", observed=True)))
rep("全部(動いた向きに入る)", g)
rep("上に動いた", g[g.d20 > 0]); rep("下に動いた", g[g.d20 < 0])
rep("4時間の端を越えた", g[g.brk]); rep("越えていない", g[~g.brk])
rep("大きい流れと同じ", g[g.big]); rep("大きい流れと逆", g[~g.big])
rep("越えた+同じ", g[g.brk & g.big]); rep("越えた+逆", g[g.brk & ~g.big]); rep("越えていない+同じ", g[~g.brk & g.big]); rep("越えていない+逆", g[~g.brk & ~g.big])
print("--- 大きい流れと逆に動き出した時に、大きい流れの向き(動きと逆)へ入る。±10 pips、費用 0.5")
g["fade"] = [first(i, -int(d)) for i, d in zip(g.i, g.d20)]
q = g[~g.big]; print(len(q), "回 |", " ".join(f"{p} {len(x)}回 勝{(x.fade > 0).mean():.0%} {x.fade.sum():+.0f}" for p, x in q.groupby("per", observed=True)), "| 計", f"{q.fade.sum():+.0f}")
mo = q.groupby(pd.to_datetime(q.time).dt.to_period("M")).fade.sum(); print("月:黒字", int((mo > 0).sum()), "赤字", int((mo <= 0).sum()), "一番悪い月", f"{mo.min():+.0f}")
print("--- 絵(active_against_1/2.png、24 回)で見えた違い:急な動きの前から、もうその向きに階段で動いていた回は戻らない。前が平らか逆向きだった回は戻る。")
print("    前の向き = 急な動きの 20 分前までの 60 分で、60 分の平均が動いた pips(急な動きの向きを +)。流れの向き(急な動きと逆)へ入る。±10、費用 0.5")
ma = pd.Series(C).rolling(60).mean().values
g["pre"] = [(ma[i - 20] - ma[i - 80]) * d * 100 for i, d in zip(g.i, g.d20)]; q = g[~g.big]
for nm, x in (("前からその向き(3 pips 以上)", q[q.pre >= 3]), ("前は平ら(−3〜+3)", q[(q.pre > -3) & (q.pre < 3)]), ("前は逆向き(−3 以下)", q[q.pre <= -3])):
    print(nm, len(x), "回 |", " ".join(f"{p} {len(y)}回 勝{(y.fade > 0).mean():.0%} {y.fade.sum():+.0f}" for p, y in x.groupby("per", observed=True)), "| 計", f"{x.fade.sum():+.0f}")
