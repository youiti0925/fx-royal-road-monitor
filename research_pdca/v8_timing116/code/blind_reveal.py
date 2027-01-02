"""別ルートの実験。王道の検証ではない。門は通っていない。
blind_pics.py の 24 回の結果を開く。先に LOOKED_ALT.csv に「入る・入らない」を書いてある事を pic_first が確かめる。
形:線で入る、損切り=線の向こう 7、利確 20、最長 120 分、費用 0.5。"""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/fx-royal-road-monitor/research_pdca/v8_timing116/code"); import pic_first; pic_first.require("blind24")
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
t = pd.read_csv(R + "research_pdca/v8_timing116/tables/touch.csv", dtype={"id": str}).set_index("id"); b = pd.read_csv(R + "research_pdca/v8_timing116/tables/blind_list.csv", dtype=str)
k = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", dtype=str); k = k[k["count"] == "blind24"].set_index("panel"); out = []
for r in b.itertuples():
    q = t.loc[r.id]; j, sg, ln = int(q.j), int(q.sg), q.line; e = ln if (O[j] - ln) * sg > 0 else O[j]; sl, tp = ln - sg * .07, e + sg * .20; why, px = "time", C[j + 120]
    for x in range(j, j + 121):
        if ((L[x] if sg == 1 else H[x]) - sl) * sg <= 0: why, px = "STOP", sl; break
        if x > j and ((H[x] if sg == 1 else L[x]) - tp) * sg >= 0: why, px = "TARGET", tp; break
    out.append(dict(no=r.no, side=r.side, enter=k.loc[r.no, "enter"], why=why, pnl=round((px - e) * sg * 100 - .5, 1)))
d = pd.DataFrame(out); print(d.to_string(index=False)); d.to_csv(R + "research_pdca/v8_timing116/tables/blind_result.csv", index=False)
for v, q in d.groupby("enter"): print(f"{v}: {len(q)} 回 勝ち {(q.pnl>0).sum()} 負け {(q.pnl<=0).sum()} 計 {q.pnl.sum():+.1f}")
