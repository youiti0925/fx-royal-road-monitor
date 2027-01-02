"""別ルートの実験。王道の検証ではない。門は通っていない。
reentry_pics.py の 24 回(損切りの後の入り直し)の結果を開く。先に LOOKED_ALT.csv に答えがある事を pic_first が確かめる。
損切り・利確は reentry_entries.csv のまま。最長 120 分。費用 0.5。同じ足なら損切りが先。最初の入りの損(損切り幅+0.5)も横に出す。
その後、入り直しがある全部の回(2 倍以上の 83 回、全部の 335 回)も前半・後半で出す。"""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/fx-royal-road-monitor/research_pdca/v8_timing116/code"); import pic_first; pic_first.require("reentry24")
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
H, L, C = m.BidHigh.values, m.BidLow.values, m.BidClose.values
def run(q):
    x0, sg = int(q.x), int(q.sg)
    for x in range(x0 + 1, x0 + 121):
        if ((L[x] if sg == 1 else H[x]) - q.sl) * sg <= 0: return "STOP", (q.sl - q.e) * sg * 100 - .5, x - x0
        if ((H[x] if sg == 1 else L[x]) - q.tp) * sg >= 0: return "TARGET", (q.tp - q.e) * sg * 100 - .5, x - x0
    return "time", (C[x0 + 120] - q.e) * sg * 100 - .5, 120
e = pd.read_csv(R + "research_pdca/v8_timing116/tables/reentry_entries.csv", dtype={"id": str}); rr = [run(q) for q in e.itertuples()]
e["why"] = [a[0] for a in rr]; e["pnl"] = [round(a[1], 1) for a in rr]; e["mins"] = [a[2] for a in rr]; e["first_loss"] = -((e.e1 - e.sl1) * e.sg * 100 + .5).round(1)
b = pd.read_csv(R + "research_pdca/v8_timing116/tables/reentry_list.csv", dtype={"id": str}); k_ = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", dtype=str); k_ = k_[k_["count"] == "reentry24"].set_index("panel")
d = b[["no", "id", "x"]].merge(e, on=["id", "x"]); d["enter"] = d.no.map(k_.enter); print(d[["no", "sg", "enter", "stop_p", "tgt_p", "why", "mins", "pnl", "first_loss"]].to_string(index=False))
for v, q in d.groupby("enter"): print(f"{v}: {len(q)} 回 勝ち {(q.pnl>0).sum()} 負け {(q.pnl<=0).sum()} 入り直しだけ {q.pnl.sum():+.1f} 最初の損も入れて {(q.pnl+q.first_loss).sum():+.1f}")
F = e.t < "2022-12-01"
for lab, kk in (("2 倍以上の入り直し", e.ok2x), ("全部の入り直し", e.ok2x | True)):
    print(lab + ": " + " | ".join(f"{h} {int(z.sum())} 回 勝 {(e.pnl[z]>0).mean():.0%} 入り直しだけ {e.pnl[z].sum():+.0f} 最初の損も入れて {(e.pnl[z]+e.first_loss[z]).sum():+.0f}" for h, z in (("前", kk & F), ("後", kk & ~F))))
e.to_csv(R + "research_pdca/v8_timing116/tables/reentry_result.csv", index=False)
