"""ボリンジャー第 73 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
「30 分(15 分)で勝っていなければ降りる → 高値(安値)を越えたら入り直す」を、同じ 152 回で数える。1 回入るごとに 0.5 pips 引く。
絵:入り直しの絵 24 枚のうち 24 枚を、結果を開く前に答えた(LOOK_R73_BY_DESIGNER.csv)。入りの 152 回は 152 回とも絵を開いている。
2 倍に足りない入り直し(rr_ok=no)は入らない(それより後の入り直しも無し)。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"; k = ["row", "N", "attempt", "side", "entry_utc"]
P = pd.read_csv(T + "r68_all.csv", comment="#"); R = pd.read_csv(T + "r73_reentry.csv", comment="#")
L = pd.read_csv(T + "LOOK_R73_BY_DESIGNER.csv", comment="#"); assert len(L) == 24 and L.note.nunique() == 24 and all(os.path.exists(B + p) for p in L.picture)
sg = np.where(P.side == "buy", 1, -1); P["元"] = (P.out_price - P.entry_price) * sg * 100 - 0.5
print(f"元の降り方: 152 回 {(P['元']>0).sum()} 勝 {(P['元']<=0).sum()} 敗 {100*(P['元']>0).mean():.0f}% {P['元'].sum():+.0f} pips")
R["pips"] = (R.leg_out_price - R.leg_entry_price) * np.where(R.side == "buy", 1, -1) * 100 - 0.5
def keep(g, strict):
    out = []
    for _, r in g.sort_values("leg").iterrows():
        if r.leg > 1 and (r.rr_ok != "yes" or (strict and r.after_base_out != "no")): break
        out.append(r)
    return pd.DataFrame(out)
for t in (15, 30):
    for strict, nm in ((True, "元の出口の時刻までに入り直す"), (False, "10 日の間いつでも入り直す")):
        X = pd.concat([keep(g, strict) for _, g in R[R["T"] == t].groupby(k)]); c = X.groupby(k).pips.sum()
        print(f"{t} 分・{nm}: 入った回数 {len(X)}(1 回目 {(X.leg==1).sum()}・2 回目 {(X.leg==2).sum()}・3 回目 {(X.leg==3).sum()})")
        print(f"  場面ごとの合計: 152 場面 {(c>0).sum()} 勝 {(c<=0).sum()} 敗 {100*(c>0).mean():.0f}% {c.sum():+.0f} pips")
        for lg in (1, 2, 3):
            x = X[X.leg == lg]; print(f"  {lg} 回目だけ: {len(x)} 回 {(x.pips>0).sum()} 勝 {100*(x.pips>0).mean() if len(x) else 0:.0f}% {x.pips.sum():+.0f} pips / 出口 {x.leg_reason.value_counts().to_dict()}")
        if t == 30 and not strict: W = X
m = L.merge(pd.read_csv(T + "r73_key.csv", comment="#"), on="name").merge(R[(R["T"] == 30) & (R.leg == 2)], on=k); assert len(m) == 24
print("私の先の答え(30 分・2 回目の 24 枚)")
for v, g in m.groupby("enter"): print(f"  入る {v}: {len(g)} 回 {(g.pips>0).sum()} 勝 {g.pips.sum():+.0f} pips / 出口 {g.leg_reason.value_counts().to_dict()}")
print(m[["name", "enter", "leg_stop_pips", "rr_ok", "leg_reason", "pips"]].round(1).to_string(index=False))
