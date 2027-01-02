"""ボリンジャー第 77 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
土台は「30 分たって勝っていなければ降りて入り直す」(r73)。足すのは 1 つ:損切り幅の B 倍まで行った後は、損切りを入った値段へ動かす(B=2・3・4)。
入りの絵 152 回のうち 152 回、入り直しの絵 82 枚のうち 82 枚。B=2 で入値で出た 29 回のうち 29 回を、出た後まで描いた絵で開いた(後から見た感想)。1 回ごとに 0.5 pips 引く。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"; k = ["row", "N", "attempt", "side", "entry_utc"]
L = pd.read_csv(T + "LOOK_R77_BY_DESIGNER.csv", comment="#"); assert len(L) == 29 and L.note.nunique() == 29 and all(os.path.exists(B + p) for p in L.picture)
d = pd.read_csv(T + "r77_be.csv", comment="#", dtype={"B": str}); d["pips"] = (d.leg_out_price - d.leg_entry_price) * np.where(d.side == "buy", 1, -1) * 100 - 0.5
def line(n, x): print(f"  {n}: {len(x)} 回 {(x>0).sum()} 勝 {(x<=0).sum()} 敗 {100*(x>0).mean() if len(x) else 0:.0f}% {x.sum():+.0f} pips")
for b in ("none", "2", "3", "4"):
    g = d[d.B == b].sort_values(k + ["leg"]); bad = g[(g.leg > 1) & (g.rr_ok != "yes")].groupby(k).leg.min().rename("cut"); g = g.merge(bad, on=k, how="left"); u = g[g.cut.isna() | (g.leg < g.cut)]; c = u.groupby(k).pips.sum(); assert len(c) == 152
    print(f"B={b}"); line("場面ごと", c); print("   出口:", u.leg_reason.value_counts().to_dict(), " 一番大きい負けの場面", round(c.min()), " 回ごとの勝ち", (u.pips > 0).sum(), "/", len(u))
    if b != "none":
        e = u[u.leg_reason == "be"]; n0 = d[d.B == "none"].merge(e[k + ["leg"]], on=k + ["leg"])
        print(f"   入値で出た {len(e)} 回: その後に利確へ届いた {(e.be_then_target=='yes').sum()}(うち損切りに触れずに {((e.be_then_target=='yes')&(e.be_then_stop=='no')).sum()})、先に損切りへ {(e.be_then_stop=='yes').sum()}"); line("   その回の、動かさない時の結果", n0.pips)
