"""ボリンジャー第 76 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
1 倍の後、一番良い所から X 倍戻ったら降り、一番良い所を越えたら入り直す(最大 4 回)。2 倍に足りない入り直しは入らない。1 回ごとに 0.5 pips 引く。
入りの絵 152 回のうち 152 回。入り直しの絵は X=1.5 の 55 回のうち 28 回を、結果を開く前に見て答えた(X=1.0・2.0 の入り直しの絵は見ていない)。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"; k = ["row", "N", "attempt", "side", "entry_utc"]
L = pd.read_csv(T + "LOOK_R76_BY_DESIGNER.csv", comment="#"); assert len(L) == 28 and L.note.nunique() == 28 and all(os.path.exists(B + p) for p in L.picture)
d = pd.read_csv(T + "r76_reentry.csv", comment="#"); d["pips"] = (d.leg_out_price - d.leg_entry_price) * np.where(d.side == "buy", 1, -1) * 100 - 0.5
def line(n, x): print(f"  {n}: {len(x)} 回 {(x>0).sum()} 勝 {(x<=0).sum()} 敗 {100*(x>0).mean() if len(x) else 0:.0f}% {x.sum():+.0f} pips")
print("元の降り方(r75 で数えた): 152 回 28 勝 124 敗 18% +2,812 pips")
for X, g in d.groupby("X"):
    u = g[(g.leg == 1) | (g.rr_ok == "yes")]; c = u.groupby(k).pips.sum(); assert len(c) == 152
    print(f"X={X} 倍戻ったら降りて、越えたら入り直す"); line("場面ごと(全部の回を足す)", c); line("1 回目だけ", u[u.leg == 1].pips)
    r = u[u.leg > 1]; line("入り直し(2 倍に足りる回)", r.pips); print("   降り方:", r.leg_reason.value_counts().to_dict(), " 損切りの真ん中", r.leg_stop_pips.median())
    for a, b in ((0, 30), (30, 60), (60, 999)): line(f"   入り直しの損切り {a}〜{b} pips", r[(r.leg_stop_pips > a) & (r.leg_stop_pips <= b)].pips)
    line("   元の場面が終わった後の入り直し", r[r.after_base_out == "yes"].pips); line("   元の場面が続いている間の入り直し", r[r.after_base_out == "no"].pips)
    line("  入らなかった(2 倍に足りない)入り直し", g[(g.leg > 1) & (g.rr_ok == "no")].pips)
m = L.merge(pd.read_csv(T + "r76_key.csv", comment="#"), on="name").merge(d, on=k + ["X", "leg"]); assert len(m) == 28
print("絵を見て先に答えた 28 回(X=1.5)"); line("入ると答えた", m[m.enter == "yes"].pips); line("入らないと答えた", m[m.enter == "no"].pips)
