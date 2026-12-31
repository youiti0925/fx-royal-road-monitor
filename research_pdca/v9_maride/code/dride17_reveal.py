"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride17:時刻が来たらすぐ入るのをやめ、押しを待って入る(損切りの場所と利確は同じ。損切りの幅は近くなる)。表は作業役 dride17_pull.csv。
 P25 = 損切りまでの 4 分の 1 戻った所 / P50 = 半分戻った所 / MA5 = 5 分足の平均(20 本)に触れた所。待つのは 2 時間か 4 時間。届かなければ入らない。
AI 本人が、入る前までの絵 24 枚(MA5・4 時間・8 時間後)を先に読んだ(LOOKED_ALT.csv の dride17_24)。回:進んでいた回(損切り幅の 4 分の 1 以上)・2 倍以上。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride17_24")
V = R + "research_pdca/v9_maride/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
d = pd.read_csv(V + "dride17_pull.csv", comment="#"); d = d[d.pos_R >= 0.25].copy(); d["sg"] = np.where(d.side == "BUY", 1, -1)
d["pm"] = (d.out_price_C - d.late_price) * d.sg * 100; d["tm"] = pd.to_datetime(d.late_utc); d["tf"] = pd.to_datetime(d.fill_utc)
def hh(t): return np.select([t < pd.Timestamp("2022-08-01"), t < pd.Timestamp("2023-02-01"), t < pd.Timestamp("2023-08-01")], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def f(z, c): r = z[c]; return (f"{len(z):>3} 回 {(r>0).sum():>2} 勝 {(r<=0).sum():>2} 敗 {(r>0).mean():>4.0%} {r.sum():>+6.0f}") if len(z) else "  0 回" + " " * 24
def no(z, t, o):
    z = z.sort_values(t).reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q[t] >= free: k.append(i); free = pd.Timestamp(q[o])
    return z.loc[k]
for N in (4, 6, 8, 12):
    b = d[(d.N == N) & (d.variant == "P25") & (d.W == 2) & (d.rr_C >= 2)]; x = no(b, "tm", "out_utc_C"); print(f"\n=== {N} 時間後 ===\n  すぐ入る(今まで)        : {f(x, 'pm')} 損切りのまん中 {x.stop_pips_C.median():.0f}")
    for v in ("P25", "P50", "MA5"):
        for W in (2, 4):
            a = d[(d.N == N) & (d.variant == v) & (d.W == W)]; g = a[(a.filled == 1) & (a.valid == 1) & (a.rr >= 2)]; x = no(g, "tf", "out_utc"); x = x.assign(h=hh(x.tf))
            print(f"  {v} 待つ {W} 時間(届いた {int(a.filled.sum())}/{len(a)}): {f(x, 'pips')} 損切りのまん中 {x.stop_pips.median():.0f} 半年 " + " ".join(f"{x[x.h==q].pips.sum():+.0f}" for q in HS) + f" | 届かなかった回がすぐ入っていたら {f(a[a.filled==0], 'pm')}")
lk = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); a = lk[lk["count"] == "dride17_24"][["panel", "enter"]].rename(columns={"panel": "micro"}).merge(pd.read_csv(V + "dride17_key.csv", comment="#"), on="micro").merge(d, on=["row", "N", "variant", "W"]); assert len(a) == 24
print("\n先に読んだ 24 枚(MA5・4 時間・8 時間後):"); print(a.sort_values("micro")[["micro", "side", "enter", "stop_pips", "rr", "out_reason", "pips"]].round(1).to_string(index=False))
for e in ("yes", "no"): print(f"  入る={e}: {f(a[a.enter==e], 'pips')}")
print("\n押しが来なかった回が勝っている。では「N 時間後に進んでいて、その後 W 時間、4 分の 1 も戻らなかった」のを見てから N+W 時間後に入ると?(入る値段・損切り・2 倍の決まりは N+W 時間後の表のまま)")
m = d[(d.variant == "P25")]
for N, W in ((4, 2), (4, 4), (6, 2), (8, 4)):
    a = m[(m.N == N) & (m.W == W)]; b = m[(m.N == N + W) & (m.W == 2) & (m.rr_C >= 2)]
    held = b[b.row.isin(a[a.filled == 0].row)]; back = b[b.row.isin(a[a.filled == 1].row)]
    print(f"  {N} 時間後に進んでいて {W} 時間戻らず → {N+W} 時間後に入る: {f(no(held, 'tm', 'out_utc_C'), 'pm')} 損切りのまん中 {held.stop_pips_C.median():.0f} | 戻った回: {f(no(back, 'tm', 'out_utc_C'), 'pm')}")
print("すぐ入って、4 分の 1 戻ったら降りる(損は損切り幅の 4 分の 1。待つ時間の後は元の損切り):")
for N in (4, 6, 8, 12):
    for W in (2, 4):
        a = m[(m.N == N) & (m.W == W) & (m.rr_C >= 2)].copy(); cut = a.reason.isna() & (a.filled == 1); a["q"] = np.where(a.filled == 1, -0.25 * a.stop_pips_C, a.pm); a["o"] = np.where(a.filled == 1, a.fill_utc, a.out_utc_C); x = no(a, "tm", "o")
        print(f"  {N} 時間後・{W} 時間見る: {f(x, 'q')}")
