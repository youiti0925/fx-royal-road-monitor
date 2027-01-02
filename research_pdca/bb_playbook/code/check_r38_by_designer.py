"""ボリンジャー第 38 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
入る前の場面の列(r38_context.csv。作業役。全部 AI の仮の決め方)が ○ の時と × の時で、勝ち負けが分かれるかを比べる。止める条件にはしない(記録して比べるだけ)。
入り方:合図の N 時間後にまだ切られていなければ入る・損切り A・2 倍以上。費用 0.5。列はまん中で 2 つに分ける(向きの列は + と −)。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
d = pd.concat([pd.read_csv(B + "r33_late.csv", comment="#"), pd.read_csv(B + "r35_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].copy()
c = pd.read_csv(B + "r38_context.csv", comment="#"); cols = [x for x in c.columns if x not in ("row", "side", "signal_utc")]
d = d.merge(c[["row"] + cols], on="row", how="left"); d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["p"] = (d.out_price_A - d.late_price) * d.sg * 100 - 0.5; d["t"] = pd.to_datetime(d.late_utc)
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def f(a): return f"{len(a):>3} 回 {(a.p>0).sum():>2} 勝 {(a.p<=0).sum():>2} 敗 {(a.p>0).mean():>4.0%} {a.p.sum():>+6.0f}" if len(a) else "  0 回" + " " * 24
for N in (2, 4, 12):
    z = d[d.N == N]; print(f"\n=== {N} 時間後に入る:全部 {f(z)} 損切りのまん中 {z.stop_pips_A.median():.0f} ===")
    for k in cols:
        th = 0 if "slope" in k else z[k].median(); lo, hi = z[z[k] <= th], z[z[k] > th]
        hh = " ".join(f"{(hi[hi.h==x].p>0).mean()-(lo[lo.h==x].p>0).mean():+.0%}" if len(hi[hi.h==x]) and len(lo[lo.h==x]) else "  -" for x in HS)
        print(f"  {k:<14} 境 {th:>7.2f} | 以下 {f(lo)} | 上 {f(hi)} | 半年ごとの勝率の差 {hh}")
print("\n=== 一番そろっていた列(日足の平均から、損切り幅の何倍離れているか)を、境と待つ時間を隣どうしで並べる。重ならない数え方 ===")
def no(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_A)
    return z.loc[k]
for N in sorted(d.N.unique()):
    z = d[d.N == N]; print(f"  {N:>2} 時間後: " + " | ".join(f"{th} 倍以下 {f(no(z[z.d_pos <= th]))}" for th in (2.0, 2.5, 3.0, 3.5)) + f" | 3 倍より遠い {f(no(z[z.d_pos > 3.0]))}")
z = d[(d.N == 2) & (d.d_pos <= 3.0)]; print("  2 時間後・3 倍以下の半年ごと(重ならない): " + " ".join(f"{x} {f(no(z[z.h == x]))}" for x in HS), f" 損切りのまん中 {z.stop_pips_A.median():.0f}")
print("\n=== 確かめ:上の差は「損切りが遠い回が勝つ」の言い換えではないか。離れ方を損切り幅ではなく、日足の 1 日の値幅(ATR)の何倍かで測り直す ===")
d["d_atr"] = d.d_pos * d.R_pips / d.atr14d_pips
for N in (1, 2, 3, 4, 6, 12):
    z = d[d.N == N]; m = z.d_atr.median(); a = z[z.R_pips > z.R_pips.median()]; b = z[z.R_pips <= z.R_pips.median()]
    print(f"  {N:>2} 時間後(境 {m:.2f} 倍): 近い {f(no(z[z.d_atr <= m]))} | 遠い {f(no(z[z.d_atr > m]))} || 損切りが遠い回だけ:近い {f(a[a.d_atr <= m])} 遠い {f(a[a.d_atr > m])} || 損切りが近い回だけ:近い {f(b[b.d_atr <= m])} 遠い {f(b[b.d_atr > m])}")
