"""別ルートの実験。王道の検証ではない。門は通っていない。
confirm_pics.py の 24 回(返したのを見てから入る形)の結果を開く。先に LOOKED_ALT.csv に答えがある事を pic_first が確かめる。
損切り・利確はチャートの山谷(confirm_entries.csv のまま)。最長 120 分。費用 0.5。入って 5 分後・10 分後の位置(pips)も出す(勢いの有り無しを後で見るため)。"""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/fx-royal-road-monitor/research_pdca/v8_timing116/code"); import pic_first; pic_first.require("confirm24")
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values
e = pd.read_csv(R + "research_pdca/v8_timing116/tables/confirm_entries.csv", dtype={"id": str}); b = pd.read_csv(R + "research_pdca/v8_timing116/tables/confirm_list.csv", dtype={"id": str})
k_ = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", dtype=str); k_ = k_[k_["count"] == "confirm24"].set_index("panel"); out = []
for r in b.itertuples():
    q = e[(e.id == r.id) & (e.k == r.k)].iloc[0]; k, sg = int(q.k), int(q.sg); why, px, n = "time", C[k + 120], 120
    for x in range(k + 1, k + 121):
        if ((L[x] if sg == 1 else H[x]) - q.sl) * sg <= 0: why, px, n = "STOP", q.sl, x - k; break
        if ((H[x] if sg == 1 else L[x]) - q.tp) * sg >= 0: why, px, n = "TARGET", q.tp, x - k; break
    out.append(dict(no=r.no, side="BUY" if sg == 1 else "SELL", enter=k_.loc[r.no, "enter"], stop_p=q.stop_p, tgt_p=q.tgt_p, why=why, mins=n, pnl=round((px - q.e) * sg * 100 - .5, 1), at5=round((C[k + 5] - q.e) * sg * 100, 1), at10=round((C[k + 10] - q.e) * sg * 100, 1)))
d = pd.DataFrame(out); print(d.to_string(index=False)); d.to_csv(R + "research_pdca/v8_timing116/tables/confirm_result.csv", index=False)
for v, q in d.groupby("enter"): print(f"{v}: {len(q)} 回 勝ち {(q.pnl>0).sum()} 負け {(q.pnl<=0).sum()} 計 {q.pnl.sum():+.1f}")
