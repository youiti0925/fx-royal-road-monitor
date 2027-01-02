"""ボリンジャー第 59 回(実験)。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
5 分足で直前 1 時間の端を終値で越えてから入り、損切りは 5 分足の端の 1 pip 先、損切り後に 1 回入り直す形(作業役の表 r59_entries.csv)を元の形と並べる。0.5 pips 引く。
引数 alt で別ルート(dride35_entries.csv。費用なし。pic_first の門を通す)。"""
import sys, os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; alt = len(sys.argv) > 1 and sys.argv[1] == "alt"
if alt:
    sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first; pic_first.require("dride35_84")
    T = B + "research_pdca/v9_maride/tables/"; S = pd.read_csv(T + "dride29_stops.csv", comment="#"); E = pd.read_csv(T + "dride35_entries.csv", comment="#"); cost = 0.0; buy = "BUY"
    S["okA"] = S.rr_orig >= 2
else:
    T = B + "research_pdca/bb_playbook/tables/"; lk = pd.read_csv(T + "LOOK_R59_AFTER_BY_DESIGNER.csv", comment="#"); assert len(lk) == 52 and lk.note.nunique() == 52 and all(os.path.exists(B + p) for p in lk.picture)
    print(f"絵 52 枚のうち 52 枚を開いた(入る形 {(lk.enter=='yes').sum()}・入らない形 {(lk.enter=='no').sum()})")
    S = pd.read_csv(T + "r53_stops.csv", comment="#"); E = pd.read_csv(T + "r59_entries.csv", comment="#"); cost = 0.5; buy = "buy"
    S["okA"] = (S.target - S.late_price) * np.where(S.side == buy, 1, -1) * 100 >= 2 * S.stop_pips_orig
sgS = np.where(S.side == buy, 1, -1); S["pA"] = (S.out_price_orig - S.late_price) * sgS * 100 - cost
E = E[E.attempt >= 1].copy(); sg = np.where(E.side == buy, 1, -1)
sp = (E.entry_price - E.stop_price) * sg * 100; print("損切り幅の食い違い(最大)", round(float((sp - E.stop_pips).abs().max()), 2), " 倍率の食い違い(最大)", round(float(((E.target - E.entry_price) * sg * 100 / sp - E.rr).abs().max()), 2))
E["p"] = (E.out_price - E.entry_price) * sg * 100 - cost; E["ok"] = E.rr >= 2
t = pd.to_datetime(E.late_utc); E["half"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], [1, 2, 3], 4)
tS = pd.to_datetime(S.late_utc); S["half"] = np.select([tS < "2022-08-01", tS < "2023-02-01", tS < "2023-08-01"], [1, 2, 3], 4)
def line(p, r): return f"{len(p):3d} 回 {100*(p>0).mean():3.0f}% {p.sum():+6.0f} pips {(p/r).sum():+6.1f} 倍" if len(p) else "  0 回"
a = S[S.okA]; w = E[E.ok]; w1 = w.drop_duplicates(["side", "entry_utc", "stop_price"])
print("元の形(2 倍に届く回)              :", line(a.pA, a.stop_pips_orig), " 損切りのまん中", a.stop_pips_orig.median())
print("5 分足で越えてから入る形(全部の入り) :", line(w.p, w.stop_pips), " 損切りのまん中", w.stop_pips.median())
print("  同じ入りを 1 回に数える           :", line(w1.p, w1.stop_pips))
for k in (1, 2): x = w1[w1.attempt == k]; print(f"  {k} 回目の入り: {line(x.p, x.stop_pips)}")
print("  2 倍に足りず見送り", int((~E.ok).sum()), "回。待ち時間のまん中", E.wait_min.median(), "分。元の入りより先へ進んでから入った(追いかけ)", int((E.chase_pips > 0).sum()), "/", len(E), " そのまん中", E.chase_pips.median(), "pips")
for h in (1, 2, 3, 4): print(f"  半年 {h}: 元 {line(a.pA[a.half==h], a.stop_pips_orig[a.half==h])} | 新 {line(w1.p[w1.half==h], w1.stop_pips[w1.half==h])}")
big = w1.sort_values("p", ascending=False).head(5); print("  儲けの上位 5 回の合計", round(big.p.sum()), "pips(全体", round(w1.p.sum()), ")")
for nm, c in (("損切り 15 pips 未満", w1.stop_pips < 15), ("15〜30", (w1.stop_pips >= 15) & (w1.stop_pips < 30)), ("30 以上", w1.stop_pips >= 30)): x = w1[c]; print(f"  {nm}: {line(x.p, x.stop_pips)}")
for nm, c in (("追いかけ(元の入りより 20 pips 以上先)", w1.chase_pips >= 20), ("元の入りの近く(±20)", w1.chase_pips.abs() < 20), ("元の入りより 20 pips 以上手前", w1.chase_pips <= -20)): x = w1[c]; print(f"  {nm}: {line(x.p, x.stop_pips)}")
