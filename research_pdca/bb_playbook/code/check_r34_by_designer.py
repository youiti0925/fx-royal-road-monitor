"""ボリンジャー第 34 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
合図の 4 時間後に遅れて入る・損切り A・利確が損切りの 2 倍以上の 46 回。AI 本人が絵 46 枚を先に読み(LOOK_R34_BLIND_BY_DESIGNER.csv)、その後で数える。費用 0.5。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/"
lk = pd.read_csv(B + "LOOK_R34_BLIND_BY_DESIGNER.csv", comment="#"); assert len(lk) == 46 and lk.note.nunique() == 46
d = pd.read_csv(B + "tables/r33_late.csv", comment="#"); d = d[(d.N == 4) & (d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].copy(); assert len(d) == 46
d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["to"] = pd.to_datetime(d.out_utc_A); d["res"] = (d.out_price_A - d.late_price) * d.sg * 100 - 0.5; d["sp"] = d.stop_pips_A
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a): return (f"{len(a)} 回 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {(a.res>0).mean():.0%} {a.res.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切りまん中 {a.sp.median():.0f}") if len(a) else "0 回"
def no(z):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = q.to
    return z.loc[k]
q = lk.merge(pd.read_csv(B + "tables/r34_key.csv", comment="#"), on="micro").merge(d, on="row"); assert len(q) == 46
seen = set(pd.read_csv(B + "tables/r33_key.csv", comment="#").row) | set(pd.read_csv(B + "tables/r32_key.csv", comment="#").row); q["seen"] = q.row.isin(seen)
print(q.sort_values("micro")[["micro", "side", "enter", "seen", "pos_R", "sp", "res", "out_reason_A"]].round(2).to_string(index=False))
for lab, a in (("46 枚の全部", q), ("前の回の絵で先を見ていない回", q[~q.seen]), ("前の回の絵で先を見た回", q[q.seen])):
    print(f"\n{lab}:"); 
    for v in ("yes", "no"): print(f"  入る={v}: " + f(a[a.enter == v]) + " | 重ならない: " + f(no(a[a.enter == v])))
print("\n私の答えと「4 分の 1 以上は逆へ行っていない」の一致:", ((q.enter == "yes") == (q.pos_R >= -0.25)).sum(), "/ 46")
print("pos_R >= -0.25: " + f(q[q.pos_R >= -0.25]) + " | それ以外: " + f(q[q.pos_R < -0.25]))
