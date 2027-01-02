"""別ルートの実験。王道の検証ではない。門は通っていない。
touch_pics.py の絵 24 枚(返した 12・突き抜けた 12)で見えた違いを、線まで戻った 8,236 回で数える。使うのは、線に触れる前の足までで分かる事だけ。
絵で見えた事:返した回は、合図のすぐ後(5 分以内)に小さく触れている。突き抜けた回は、線から 10〜20 pips 離れた後、大きい足で勢いよく戻って来ている。
入る=線の値段、損切り=線の向こう 7、利確 20、最長 120 分、費用 0.5(read_grid.py と同じ)。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
t = pd.read_csv(R + "research_pdca/v8_timing116/tables/touch.csv", dtype={"id": str}); out = []
for r in t.itertuples():
    i, j, sg, ln = r.i, r.j, r.sg, r.line; f = lambda v: (v - ln) * sg * 100
    pk = max(f(C[i]), (f(H[i + 1:j]) if sg == 1 else f(L[i + 1:j])).max() if j > i + 1 else -99)      # 触れる前に線から一番離れた pips
    last = f(C[j - 1]); d3 = f(C[j - 4]) - last; rng = (H[j - 3:j] - L[j - 3:j]).mean() * 100              # 直前の終値の位置、直前 3 本で線へ近づいた pips、直前 3 本の足の大きさ
    e = ln if (O[j] - ln) * sg > 0 else O[j]; s = slice(j, j + 121); lo = ((L[s] - e) if sg == 1 else (e - H[s])) * 100; hi = ((H[s] - e) if sg == 1 else (e - L[s])) * 100; hi[0] = -99
    a = np.argmax(lo <= -7) if (lo <= -7).any() else 999; b = np.argmax(hi >= 20) if (hi >= 20).any() else 999
    pnl = (C[j + 120] - e) * sg * 100 if a == b == 999 else (-7 if a <= b else 20)
    out.append(dict(half="前" if r.t < "2022-12-01" else "後", kind=r.kind, wait=j - i, pk=pk, last=last, d3=d3, rng=rng, pnl=pnl - .5))
d = pd.DataFrame(out); d.to_csv(R + "research_pdca/v8_timing116/tables/touch_feat.csv", index=False)
def show(nm, col, bins):
    print("==", nm); d["b"] = pd.cut(d[col], bins)
    for b, q in d.groupby("b", observed=True):
        print(f"  {str(b):14s} {len(q):5d} 回 返した {(q.kind=='hold').mean():.0%} 突き抜け {(q.kind=='break').mean():.0%} | " + " | ".join(f"{h} 勝{(y.pnl>0).mean():.0%} 1回{y.pnl.mean():+.2f} 計{y.pnl.sum():+.0f}" for h, y in q.groupby("half", sort=False)))
show("合図から触れるまでの分", "wait", [0, 1, 2, 5, 10, 20, 30])
show("触れる前に線から一番離れた pips", "pk", [-99, 3, 5, 8, 12, 20, 999])
show("直前 3 本で線へ近づいた pips(勢い)", "d3", [-99, 0, 2, 4, 7, 12, 999])
show("直前 3 本の足の大きさ(平均 pips)", "rng", [0, 1.5, 2.5, 4, 6, 999])
k = (d.wait <= 5) & (d.d3 < 4); print("合図から 5 分以内 + 勢い 4 未満:", " | ".join(f"{h} {len(y)} 回 勝{(y.pnl>0).mean():.0%} 計{y.pnl.sum():+.0f}" for h, y in d[k].groupby("half", sort=False)))
k = (d.pk >= 12) & (d.d3 >= 7); print("12 以上離れてから勢い 7 以上で戻る:", " | ".join(f"{h} {len(y)} 回 勝{(y.pnl>0).mean():.0%} 計{y.pnl.sum():+.0f}" for h, y in d[k].groupby("half", sort=False)))
