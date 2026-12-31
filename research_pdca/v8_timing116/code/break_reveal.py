"""別ルートの実験。王道の検証ではない。門は通っていない。
break_pics.py の 24 回(線を抜けて・戻って・切り返した所で、抜けた向きに入る)の結果を開く。先に LOOKED_ALT.csv に答えがある事を pic_first が確かめる。
損切り・利確は break_entries.csv のまま(利確=tp 列)。最長 120 分と 240 分の 2 通り。費用 0.5。同じ足なら損切りが先。
その後、全部の回を前半(〜2022-11)・後半で、列ごと(real・2 倍以上・held)に出す。"""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/fx-royal-road-monitor/research_pdca/v8_timing116/code"); import pic_first; pic_first.require("break24")
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values; N = len(C)
def run(q, hold):
    x0, d = int(q.x), int(q.d)
    if not (q.tp - q.e) * d > 0: return "bad", np.nan, 0
    for x in range(x0 + 1, min(x0 + hold + 1, N)):
        if ((L[x] if d == 1 else H[x]) - q.sl) * d <= 0: return "STOP", (q.sl - q.e) * d * 100 - .5, x - x0
        if ((H[x] if d == 1 else L[x]) - q.tp) * d >= 0: return "TARGET", (q.tp - q.e) * d * 100 - .5, x - x0
    return "time", (C[min(x0 + hold, N - 1)] - q.e) * d * 100 - .5, hold
e = pd.read_csv(R + "research_pdca/v8_timing116/tables/break_entries.csv", dtype={"id": str})
for hold in (120, 240):
    rr = [run(q, hold) for q in e.itertuples()]; e[f"why{hold}"] = [a[0] for a in rr]; e[f"pnl{hold}"] = [round(a[1], 1) for a in rr]; e[f"mins{hold}"] = [a[2] for a in rr]
b = pd.read_csv(R + "research_pdca/v8_timing116/tables/break_list.csv", dtype={"id": str}); k_ = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", dtype=str); k_ = k_[k_["count"] == "break24"].set_index("panel")
dd = b[["no", "x", "d"]].merge(e, on=["x", "d"]); dd["enter"] = dd.no.map(k_.enter); print(dd[["no", "d", "enter", "t", "stop_p", "held", "push_bars", "why120", "mins120", "pnl120", "why240", "pnl240"]].to_string(index=False))
for v, q in dd.groupby("enter"): print(f"{v}: {len(q)} 回 | 120 分 勝ち {(q.pnl120>0).sum()} 負け {(q.pnl120<=0).sum()} 計 {q.pnl120.sum():+.1f} | 240 分 勝ち {(q.pnl240>0).sum()} 負け {(q.pnl240<=0).sum()} 計 {q.pnl240.sum():+.1f}")
F = e.t < "2022-12-01"
for lab, kk in (("real で 2 倍以上", e.real & e.ok2x), ("real 全部", e.real), ("real でない 2 倍以上(比べる用)", ~e.real & e.ok2x), ("線が壁だった(held)", e.held)):
    print(lab + ": " + " | ".join(f"{h} {int(z.sum())} 回 120分 勝 {(e.pnl120[z]>0).mean():.0%} 計 {e.pnl120[z].sum():+.0f} 1回 {e.pnl120[z].mean():+.1f} / 240分 勝 {(e.pnl240[z]>0).mean():.0%} 計 {e.pnl240[z].sum():+.0f}" for h, z in (("前", kk & F), ("後", kk & ~F))))
e.to_csv(R + "research_pdca/v8_timing116/tables/break_result.csv", index=False)
