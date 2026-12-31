"""ボリンジャー第 35 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
遅れて入る形(損切り A・利確が損切りの 2 倍以上)で、待つ時間(1・2・3・4・6・8・12・24)と「逆へ行っていない」の境目を隣どうしで並べる。AI 本人が数える。
絵:この形の絵は第 33 回 24 枚・第 34 回 46 枚を見た(LOOK_R33_BLIND / LOOK_R34_BLIND)。この回の新しい絵はない。費用 0.5。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/"
assert len(pd.read_csv(B + "LOOK_R34_BLIND_BY_DESIGNER.csv", comment="#")) == 46 and len(pd.read_csv(B + "LOOK_R33_BLIND_BY_DESIGNER.csv", comment="#")) == 24
d = pd.concat([pd.read_csv(B + "tables/r35_late.csv", comment="#"), pd.read_csv(B + "tables/r33_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_A == 1)].copy()
d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["to"] = pd.to_datetime(d.out_utc_A); d["res"] = (d.out_price_A - d.late_price) * d.sg * 100 - 0.5; d["sp"] = d.stop_pips_A
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a): return (f"{len(a):>3} 回 {(a.res>0).sum():>2} 勝 {(a.res<=0).sum():>2} 敗 {(a.res>0).mean():>4.0%} {a.res.sum():>+6.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切り {a.sp.median():.0f}") if len(a) else "  0 回"
def no(z):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = q.to
    return z.loc[k]
ok = d[d.rr_A >= 2]
for N in (1, 2, 3, 4, 6, 8, 12, 24):
    z = ok[ok.N == N]; print(f"\n{N} 時間後(2 倍以上の全部 " + f(z) + ")")
    for th in (-0.5, -0.35, -0.25, -0.15, -0.05, 0.05):
        a = z[z.pos_R >= th]; print(f"  進み {th:+.2f} 以上: " + f(a) + " | 重ならない " + f(no(a)) + " | 下の回 " + f(z[z.pos_R < th]))
print("\n進みの帯ごと(2 倍以上):")
for N in (1, 2, 3, 4, 6, 8, 12):
    z = ok[ok.N == N]
    for lo, hi in ((-9, -0.35), (-0.35, -0.15), (-0.15, 0.05), (0.05, 0.3), (0.3, 9)):
        print(f"  {N:>2} 時間後 {lo:+.2f}〜{hi:+.2f}: " + f(z[(z.pos_R >= lo) & (z.pos_R < hi)]))
print("\n合図ですぐ入った形(2 倍以上)を、N 時間後に逆へ行っていたら降りる(降りる値段は N 時間後の値段。売り買いの差は見込みで 1 pips 引く):")
m = pd.read_csv(B + "tables/r31_reentry.csv", comment="#"); m = m[(m.leg == 1) & (m.rr >= 2)].copy(); m["sg"] = np.where(m.side.str.lower() == "buy", 1, -1)
m["t"] = pd.to_datetime(m.entry_utc); m["to"] = pd.to_datetime(m.out_utc); m["res"] = (m.out_price - m.entry_price) * m.sg * 100 - 0.5; m["sp"] = m.stop_pips
m["h"] = np.select([m.t < "2022-08-01", m.t < "2023-02-01", m.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
print("  降りない: " + f(m) + " | 重ならない " + f(no(m)))
allN = pd.concat([pd.read_csv(B + "tables/r35_late.csv", comment="#"), pd.read_csv(B + "tables/r33_late.csv", comment="#")])
for N in (1, 2, 3, 4, 6, 8, 12):
    for th in (-0.25, -0.35, -0.5):
        L = allN[(allN.N == N) & (allN.alive == 1)].set_index("row"); z = m.copy(); hit = z.row.isin(L.index) & (z.row.map(L.pos_R) <= th)
        z.loc[hit, "res"] = ((z.row.map(L.late_price) - z.entry_price) * z.sg * 100 - 1.5)[hit]; z.loc[hit, "to"] = pd.to_datetime(z.row.map(L.late_utc))[hit]
        print(f"  {N:>2} 時間後に {th:+.2f} 以下なら降りる(降りた {hit.sum():>2} 回): " + f(z) + " | 重ならない " + f(no(z)))
