"""ボリンジャーの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
r47:r46 で後から見て良かった組(a = 損切りが 24 時間の値幅の 0.43 倍より大きい × 日足の平均から値幅 1.23 個以内、12 回)と悪かった組(b、18 回)の、
入る前までの絵 30 枚を、どちらの組か隠して AI 本人が先に読んだ(LOOK_R47_BLIND_BY_DESIGNER.csv)。その後で結果を開く。損切り A、0.5 pips を引く。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/tables/"
d = pd.concat([pd.read_csv(B + "r33_late.csv", comment="#"), pd.read_csv(B + "r35_late.csv", comment="#")])
a = pd.read_csv(B + "LOOK_R47_BLIND_BY_DESIGNER.csv").merge(pd.read_csv(B + "r47_key.csv", comment="#"), on="name").merge(pd.read_csv(B + "r47_rows.csv"), on=["row", "N"]).merge(d, on=["row", "N"]); assert len(a) == 30 and a.note.nunique() == 30
a["p"] = (a.out_price_A - a.late_price) * np.where(a.side.str.upper() == "BUY", 1, -1) * 100 - 0.5; a["w"] = a.p > 0
def f(z): return f"{len(z):>3} 回 {z.w.sum():>2} 勝 {(~z.w).sum():>2} 敗 {z.w.mean() if len(z) else 0:>4.0%} {z.p.sum():>+6.0f} 損切りのまん中 {z.stop_pips_A.median() if len(z) else 0:.0f}"
print(a.sort_values("name")[["name", "side", "N", "g", "enter", "stop_pips_A", "out_reason_A", "p"]].round(1).to_string(index=False))
print("\n機械の組 a: " + f(a[a.g == "a"]) + "\n機械の組 b: " + f(a[a.g == "b"]))
for e in ("yes", "no"): print(f"目で 入る={e}: {f(a[a.enter == e])}")
for g in "ab":
    for e in ("yes", "no"): print(f"  組 {g} × 目 {e}: {f(a[(a.g == g) & (a.enter == e)])}")
print(f"目と機械が同じだった枚数: {((a.enter == 'yes') == (a.g == 'a')).sum()} / 30")
for lab, m in (("損切り 60 未満", a.stop_pips_A < 60), ("損切り 60 以上", a.stop_pips_A >= 60)): print(f"{lab}: 目 yes {f(a[m & (a.enter == 'yes')])} / 目 no {f(a[m & (a.enter == 'no')])}")
