"""ボリンジャー第 36 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
合図の 12 時間後に遅れて入る・損切り A・利確が損切りの 1 倍以上の 74 回。AI 本人が絵 74 枚を先に読み(LOOK_R36_BLIND_BY_DESIGNER.csv)、その後で数える。費用 0.5。
2 倍に足りない回は「記録だけ」(入らない。所有者の決まり 33)。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/"
lk = pd.read_csv(B + "LOOK_R36_BLIND_BY_DESIGNER.csv", comment="#"); assert len(lk) == 74 and lk.note.nunique() == 74
d = pd.read_csv(B + "tables/r33_late.csv", comment="#"); d = d[(d.N == 12) & (d.alive == 1) & (d.valid_A == 1)].copy()
d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["to"] = pd.to_datetime(d.out_utc_A); d["res"] = (d.out_price_A - d.late_price) * d.sg * 100 - 0.5; d["sp"] = d.stop_pips_A
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a): return (f"{len(a)} 回 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {(a.res>0).mean():.0%} {a.res.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切りまん中 {a.sp.median():.0f}") if len(a) else "0 回"
def no(z):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = q.to
    return z.loc[k]
q = lk.merge(pd.read_csv(B + "tables/r36_key.csv", comment="#"), on="micro").merge(d, on="row"); assert len(q) == 74
seen = set(); 
for k in ("r32_key.csv", "r33_key.csv", "r34_key.csv"): seen |= set(pd.read_csv(B + "tables/" + k, comment="#").row)
q["seen"] = q.row.isin(seen); q["two"] = q.rr_A >= 2
print(q.sort_values("micro")[["micro", "side", "enter", "seen", "two", "pos_R", "sp", "res", "out_reason_A"]].round(2).to_string(index=False))
for lab, a in (("2 倍以上(入る形)", q[q.two]), ("2 倍以上・前の絵で先を見ていない", q[q.two & ~q.seen]), ("2 倍に足りない(記録だけ)", q[~q.two]), ("2 倍に足りない・前の絵で先を見ていない", q[~q.two & ~q.seen]), ("74 枚の全部(記録)", q)):
    print(f"\n{lab}:")
    for v in ("yes", "no"): print(f"  入る={v}: " + f(a[a.enter == v]) + " | 重ならない: " + f(no(a[a.enter == v])))
print("\n進み(pos_R)で分ける(2 倍以上の 33 回):")
for lo, hi in ((-9, -0.33), (-0.33, 0), (0, 0.15), (0.15, 9)): a = q[q.two & (q.pos_R >= lo) & (q.pos_R < hi)]; print(f"  {lo}〜{hi}: " + f(a))
# 道のりの列(r36_path.csv)で、2 倍以上の回を半分ずつに分ける。待つ時間ごと。絵は第 33・34・36 回で同じ形を 144 枚見た
p = pd.read_csv(B + "tables/r36_path.csv", comment="#").drop(columns="pos_R")
a = pd.concat([pd.read_csv(B + "tables/r33_late.csv", comment="#"), pd.read_csv(B + "tables/r35_late.csv", comment="#")]); a = a[(a.alive == 1) & (a.valid_A == 1) & (a.rr_A >= 2)].drop(columns=["mfe_R", "mae_R"], errors="ignore").merge(p, on=["row", "N"], how="left")
a["sg"] = np.where(a.side.str.lower() == "buy", 1, -1); a["res"] = (a.out_price_A - a.late_price) * a.sg * 100 - 0.5; a["w"] = a.res > 0
print("\n道のりの列で半分に分けた勝率(下半分 / 上半分。かっこは回数):")
C = ["pos_R", "mfe_R", "mae_R", "giveback", "hours_since_mfe", "rng90_R", "move90_R", "max_adverse_swing_R", "flips60", "jump15_R"]
print("N   全体      " + "  ".join(f"{c[:10]:>10}" for c in C))
for N in (1, 2, 3, 4, 6, 8, 12, 24):
    z = a[a.N == N]; s = f"{N:<3} {z.w.mean():.0%}({len(z)})  "
    for c in C:
        v = z[z[c].notna()]; m = v[c].median(); lo, hi = v[v[c] <= m], v[v[c] > m]; s += f"  {lo.w.mean():>4.0%}/{hi.w.mean():<4.0%} " if len(lo) and len(hi) else "     -     "
    print(s)
# 「静かな道のり」の確かめ:R(合図から最初の損切りまで)の大きさのせいではないか。pips に直した振れでも分ける
a["Rp"] = (a.signal_price - a.s4).abs() * 100; a["swing_p"] = a.max_adverse_swing_R * a.Rp; a["jump_p"] = a.jump15_R * a.Rp; a["sp"] = a.stop_pips_A
a["t"] = pd.to_datetime(a.late_utc); a["to"] = pd.to_datetime(a.out_utc_A); a["h"] = np.select([a.t < "2022-08-01", a.t < "2023-02-01", a.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
print("\n半分に分けた勝率(下半分/上半分):R の大きさ / 振れ(pips) / 15 分の一番大きい動き(pips) / 入る時の損切り幅")
for N in (1, 2, 3, 4, 6, 8, 12, 24):
    z = a[a.N == N]; s = f"{N:<3}"
    for c in ("Rp", "swing_p", "jump_p", "sp"):
        v = z[z[c].notna()]; m = v[c].median(); s += f"  {v[v[c]<=m].w.mean():>4.0%}/{v[v[c]>m].w.mean():<4.0%}(境 {m:.0f})"
    print(s)
print("\n「振れが損切り幅 R の 0.6 倍以下」かつ「3 分の 1 以上は逆へ行っていない」(隣の境目 0.5・0.8 も):")
for N in (1, 2, 3, 4, 6, 8, 12):
    for th in (0.5, 0.6, 0.8):
        z = a[(a.N == N) & (a.max_adverse_swing_R <= th) & (a.pos_R >= -0.33)]; print(f"  {N:>2} 時間後 振れ≤{th}: " + f(z) + " | 重ならない: " + f(no(z)))
