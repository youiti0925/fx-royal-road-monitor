"""ボリンジャー第 31 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
s4 で切られた後、値段が最初に入った値段へ戻ったら入り直す。AI 本人が数える。先に LOOK_R31_BY_DESIGNER.csv(絵 24 枚)。
費用 0.5。利確が損切りの 2 倍以上の回だけ「入る」。足りない回は記録として別に出す(入る形ではない)。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/"
lk = pd.read_csv(B + "LOOK_R31_BY_DESIGNER.csv", comment="#"); assert len(lk) == 24 and lk.note.nunique() == 24
d = pd.read_csv(B + "tables/r31_reentry.csv", comment="#"); d["sg"] = np.where(d.side == "buy", 1, -1); d["res"] = (d.out_price - d.entry_price) * d.sg * 100 - 0.5
d["te"] = pd.to_datetime(d.entry_utc); d["to"] = pd.to_datetime(d.out_utc); t = pd.to_datetime(d.signal_utc)
d["h"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a): return (f"{len(a)} 回 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {(a.res>0).mean():.0%} {a.res.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切りまん中 {a.stop_pips.median():.0f}") if len(a) else "0 回"
def no(z):
    z = z.sort_values("te"); free = pd.Timestamp("2000-01-01"); k = []
    for q in z.itertuples():
        if q.te >= free: k.append(q.Index); free = q.to
    return z.loc[k]
l1 = d[(d.leg == 1) & (d.rr >= 2)]; l2 = d[d.leg == 2]; ok2 = l2[(l2.rr >= 2) & l2.row.isin(l1.row)]
print("1 回目(2 倍以上): " + f(l1)); print("  重ならない: " + f(no(l1)))
print("入り直し(1 回目が 2 倍以上で、入り直しも 2 倍以上): " + f(ok2))
both = pd.concat([l1, ok2]); print("1 回目 + 入り直し: " + f(both)); print("  重ならない: " + f(no(both)))
print("記録だけ(入る形ではない。入り直しで 2 倍に足りない回): " + f(l2[l2.rr < 2]))
