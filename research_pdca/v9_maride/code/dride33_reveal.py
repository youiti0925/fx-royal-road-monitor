"""別ルート dride33(実験)。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
入って 6 時間たった所までしか描いていない絵 21 枚(結果を見ていない場面の全部)で「持つ・降りる」を先に書き、それから結果を開く。
先に書いた予想: (1) 「持つ」12 回は「降りる」9 回より、最後まで持った結果(倍)が良い。(2) 「降りる」9 回は、6 時間で降りた方が最後まで持つより良い。
不利な事: 先を隠した絵は 21 枚しか無い(門の 24 枚に足りない)。門は前の回の絵(dride32_30・dride30_61)で通し、21 枚はここで別に確かめる。"""
import sys, os, csv; sys.path.insert(0, "/home/user/fx-royal-road-monitor/research_pdca/v8_timing116/code")
import pic_first; pic_first.require("dride32_30"); pic_first.require("dride30_61")
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/v9_maride/tables/"
lk = [r for r in csv.DictReader(open(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", encoding="utf-8")) if r["count"] == "dride33_blind"]
assert len(lk) == 21 and len({r["note"] for r in lk}) == 21 and all(os.path.exists(B + r["picture"]) for r in lk)
lk = pd.DataFrame(lk); lk["name"] = lk.picture.str[-7:-4]
S = pd.read_csv(T + "dride29_stops.csv", comment="#"); H = pd.read_csv(T + "dride33_horizon.csv", comment="#"); C = pd.read_csv(T + "dride31_columns.csv", comment="#")
d = S.merge(H[["row", "N", "alive_6", "pl_6_R", "mfe_6_R", "mae_6_R", "bars60_for_6", "side60_6"]], on=["row", "N"]).merge(C[["row", "N", "ma60_side_pips", "ma60_slope_pips"]], on=["row", "N"]); assert len(d) == 149
sg = np.where(d.side == "BUY", 1, -1); d["fin"] = (d.out_price_orig - d.late_price) * sg * 100 / d.stop_pips_orig
d["o"] = (d.ma60_side_pips > 0) & (d.ma60_slope_pips > 0)
# 利確に 6 時間以内に触れた回は、持つも降りるも利確の結果にする
d["hit6"] = (d.alive_6 == 1) & (pd.to_datetime(d.out_utc_orig) <= pd.to_datetime(d.late_utc) + pd.Timedelta(hours=6)) & (d.reason_orig != "stop")
d["ex6"] = np.where(d.hit6, d.fin, d.pl_6_R)
def line(x): return f"{len(x):3d} 回 勝ち {100*(x>0).mean():3.0f}% 合計 {x.sum():+6.1f} 倍" if len(x) else "  0 回"
k = pd.read_csv(T + "dride33_key.csv", comment="#").merge(lk[["name", "enter"]], on="name").merge(d, on=["row", "N"]); assert len(k) == 21
print("先を隠した絵 21 枚のうち 21 枚を開いた。6 時間以内に利確に触れていた回:", int(k.hit6.sum()))
for e, nm in (("yes", "持つと書いた"), ("no", "降りると書いた")):
    x = k[k.enter == e]; print(f"  {nm}: 最後まで持つ {line(x.fin)} | 6 時間で降りる {line(x.ex6)}")
print("  私の書いた通りにする(持つ→最後まで、降りる→6 時間で):", line(np.where(k.enter == "yes", k.fin, k.ex6)), "| 全部最後まで持つ:", line(k.fin))
for _, r in k.iterrows(): print(f"    {r['name']} {r.enter:3s} 6時間 {r.pl_6_R:+5.2f} 最後 {r.fin:+6.2f} {r.reason_orig}")
print("--- 下は絵ではなく表だけ(149 場面。6 時間後にまだ持っていた回)。後から数えただけ ---")
a = d[d.alive_6 == 1]
for nm, m in (("全部", a.index == a.index), ("60 分足が味方 ○", a.o), ("×", ~a.o)):
    x = a[m]; print(f" {nm}: {len(x)} 回")
    for lab, c in (("6 時間後に負け側", x.pl_6_R < 0), ("0〜1 倍", (x.pl_6_R >= 0) & (x.pl_6_R < 1)), ("1 倍以上", x.pl_6_R >= 1)):
        y = x[c]; print(f"   {lab}: 持つ {line(y.fin)} | 降りる {line(y.ex6)}")
print(" 6 時間以内に損切り:", int((d.alive_6 == 0).sum()), "/ 149(○", int(((d.alive_6 == 0) & d.o).sum()), "/", int(d.o.sum()), ")")
