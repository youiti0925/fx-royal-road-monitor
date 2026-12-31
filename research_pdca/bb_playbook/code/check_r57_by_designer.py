"""ボリンジャー第 57 回(実験)。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
合図の後、60 分足の最初の切り返しで入る形(作業役の表 r57_turn.csv)を、元の形(r53_stops の orig)と並べる。0.5 pips 引く。"""
import pandas as pd, numpy as np, os
B = "/home/user/fx-royal-road-monitor/"; R = B + "research_pdca/bb_playbook/tables/"
lk = pd.read_csv(R + "LOOK_R57_AFTER_BY_DESIGNER.csv", comment="#"); assert len(lk) == 46 and lk.note.nunique() == 46
assert all(os.path.exists(B + p) for p in lk.picture)
print(f"絵 46 枚のうち 46 枚を開いた(入る形 {(lk.enter=='yes').sum()}・入らない形 {(lk.enter=='no').sum()})")
S = pd.read_csv(R + "r53_stops.csv", comment="#"); W = pd.read_csv(R + "r57_turn.csv", comment="#")
d = S.merge(W, on=["row", "N"], suffixes=("", "_w")); assert len(d) == 99
sg = np.where(d.side == "buy", 1, -1)
# 別の計算で確かめる: 損切り幅・倍率
sp = (d.entry_price - d.stop_price) * sg * 100; tp = (d.target - d.entry_price) * sg * 100
print("損切り幅の食い違い(最大)", round(float((sp - d.stop_pips).abs().max()), 2), " 倍率の食い違い(最大)", round(float((tp / sp - d.rr).abs().max()), 2))
d["pA"] = (d.out_price_orig - d.late_price) * sg * 100 - 0.5; d["okA"] = (d.target - d.late_price) * sg * 100 >= 2 * d.stop_pips_orig
d["pW"] = (d.out_price - d.entry_price) * sg * 100 - 0.5; d["okW"] = d.rr >= 2
t = pd.to_datetime(d.late_utc); d["half"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], [1, 2, 3], 4)
def line(p, r): return f"{len(p):3d} 回 {100*(p>0).mean():3.0f}% {p.sum():+6.0f} pips {(p/r).sum():+6.1f} 倍" if len(p) else "  0 回"
a = d[d.okA]; w = d[d.okW]; w1 = w.drop_duplicates(["side", "entry_utc", "stop_price"])
print("元の形(2 倍に届く回)             :", line(a.pA, a.stop_pips_orig), " 損切りのまん中", a.stop_pips_orig.median())
print("最初の切り返しで入る形(2 倍に届く回):", line(w.pW, w.stop_pips), " 損切りのまん中", w.stop_pips.median())
print("  同じ入りを 1 回に数える          :", line(w1.pW, w1.stop_pips))
print("  2 倍に足りず見送り", (~d.okW).sum(), "回(その結果:", line(d.pW[~d.okW], d.stop_pips[~d.okW]), ")")
print("  待ち時間のまん中", d.wait_hours.median(), "時間。損切りが元より遠くなった", (d.stop_pips > d.stop_pips_orig).sum(), "/ 99")
for h in (1, 2, 3, 4): print(f"  半年 {h}: 元 {line(a.pA[a.half==h], a.stop_pips_orig[a.half==h])} | 切り返し {line(w.pW[w.half==h], w.stop_pips[w.half==h])}")
k = pd.read_csv(R + "r57_key.csv", comment="#").merge(lk, on="name").merge(d[["row","N","pW","stop_pips","okW"]], on=["row","N"])
for e in ("yes", "no"): x = k[(k.enter == e) & k.okW]; print(f"  後から見た感想で「{e}」(2 倍に届く回): {line(x.pW, x.stop_pips)}")
for nm, c in (("60 分平均の味方側", d.ma60_side_pips > 0), ("60 分平均の逆側", d.ma60_side_pips <= 0)):
    x = d[c & d.okW].drop_duplicates(["side", "entry_utc", "stop_price"]); print(f"  {nm}: {line(x.pW, x.stop_pips)}")
