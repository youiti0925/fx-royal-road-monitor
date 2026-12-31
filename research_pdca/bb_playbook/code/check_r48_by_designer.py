"""ボリンジャーの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
r48:r46 で後から見て良かった組(S = 損切りが 24 時間の値幅の 0.43 倍より大きい、D = 日足の 20 日平均から 14 日の値幅 1.23 個以内)を、
境を動かさずに、その組を探すのに使っていない細かい版(第 28 回の入り、r40_fine_late.csv)で確かめる。損切り A・2 倍以上・費用 0.5。
絵:この回のための絵は無い(細かい版の絵は第 28 回で見た物だけ)。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
d = pd.read_csv(B + "r40_fine_late.csv", comment="#"); d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].copy()
c = pd.read_csv(B + "r48_fine_columns.csv", comment="#"); d = d.merge(c[["row", "N_min", "d_atr", "range24_pips", "stop_per_range24_A", "pos_in_range24"]], on=["row", "N_min"], how="left")
d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["p"] = (d.out_price_A - d.late_price) * d.sg * 100 - 0.5; d["u"] = d.p / d.stop_pips_A
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], list(HS[:3]), HS[3])
def f(a): return (f"{len(a):>4} 回 {(a.p>0).sum():>3} 勝 {(a.p<=0).sum():>3} 敗 {(a.p>0).mean():>4.0%} {a.p.sum():>+6.0f} pips 金額をそろえて {a.u.sum():>+6.1f} 倍 損切りのまん中 {a.stop_pips_A.median():.0f}") if len(a) else "   0 回"
def no(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_A)
    return z.loc[k]
S, D = d.stop_per_range24_A > 0.43, d.d_atr <= 1.23
print(f"細かい版 全部の行(重なりあり): {f(d)}")
for lab, m in (("S ○ D ○", S & D), ("S ○ D ×", S & ~D), ("S × D ○", ~S & D), ("S × D ×", ~S & ~D)):
    z = d[m]; n = no(z.sort_values(["row", "N_min"]).groupby("row").head(1))
    print(f"  {lab}: 全部 {f(z)}\n      合図ごとに最初・重ならない: {f(n)}(半年 " + " ".join(f"{n[n.h==x].p.sum():+.0f}" for x in HS) + ")")
print("損切りの幅ごと(合図ごとに最初の行、重ならない):")
f1 = d.sort_values(["row", "N_min"]).groupby("row").head(1)
for lo, hi in ((0, 10), (10, 20), (20, 40), (40, 9999)): print(f"  {lo}〜{hi}: {f(no(f1[(f1.stop_pips_A >= lo) & (f1.stop_pips_A < hi)]))}")
print("損切りが 24 時間の値幅の何倍か(合図ごとに最初の行、重ならない):")
for lo, hi in ((0, 0.1), (0.1, 0.2), (0.2, 0.43), (0.43, 99)): print(f"  {lo}〜{hi}: {f(no(f1[(f1.stop_per_range24_A >= lo) & (f1.stop_per_range24_A < hi)]))}")
