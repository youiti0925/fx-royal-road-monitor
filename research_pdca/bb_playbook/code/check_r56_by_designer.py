"""ボリンジャー第 56 回(実験)。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
合図の後、60 分足が平均の味方側へ切り替わるまで待って入る形(作業役の表 r56_switch.csv)を、元の形(r53_stops の orig)と並べる。0.5 pips 引く。"""
import pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/tables/"
lk = pd.read_csv(R + "LOOK_R56_AFTER_BY_DESIGNER.csv", comment="#"); assert len(lk) == 50 and lk.note.nunique() == 50
import os; assert all(os.path.exists("/home/user/fx-royal-road-monitor/" + p) for p in lk.picture)
print(f"絵 50 枚のうち 50 枚を開いた(入る形 {(lk.enter=='yes').sum()}・入らない形 {(lk.enter=='no').sum()})")
S = pd.read_csv(R + "r53_stops.csv", comment="#"); W = pd.read_csv(R + "r56_switch.csv", comment="#")
d = S.merge(W, on=["row", "N"], suffixes=("", "_w")); assert len(d) == 99
sg = np.where(d.side == "buy", 1, -1)
d["pA"] = (d.out_price_orig - d.late_price) * sg * 100 - 0.5; d["okA"] = (d.target - d.late_price) * sg * 100 >= 2 * d.stop_pips_orig
d["pW"] = (d.out_price - d.entry_price) * sg * 100 - 0.5; d["okW"] = d.rr >= 2
t = pd.to_datetime(d.late_utc); d["half"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], [1, 2, 3], 4)
def line(p, r): return f"{len(p):3d} 回 {100*(p>0).mean():3.0f}% {p.sum():+6.0f} pips {(p/r).sum():+6.1f} 倍" if len(p) else "  0 回"
a = d[d.okA]; w = d[d.okW]; w1 = w.drop_duplicates(["side", "entry_utc"])
print("元の形(2 倍に届く回)           :", line(a.pA, a.stop_pips_orig), " 損切りのまん中", a.stop_pips_orig.median())
print("切り替えを待つ形(2 倍に届く回)   :", line(w.pW, w.stop_pips), " 損切りのまん中", w.stop_pips.median())
print("  同じ入りを 1 回に数える        :", line(w1.pW, w1.stop_pips))
print("  2 倍に足りず見送り", (~d.okW).sum(), "回(その結果:", line(d.pW[~d.okW], d.stop_pips[~d.okW]), ")")
print("  待ち時間のまん中", d.wait_hours.median(), "時間。損切りが元より遠くなった", (d.stop_pips > d.stop_pips_orig).sum(), "/ 99")
for h in (1, 2, 3, 4): print(f"  半年 {h}: 元 {line(a.pA[a.half==h], a.stop_pips_orig[a.half==h])} | 待つ {line(w.pW[w.half==h], w.stop_pips[w.half==h])}")
