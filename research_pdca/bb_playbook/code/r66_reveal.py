"""ボリンジャー第 66 回の答え合わせ(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
切られた所までの絵 42 枚で「反対向きに入るか」を先に書いた(LOOK_R66_BLIND_BY_DESIGNER.csv。先にコミット)。
反対向き:切られた値段で入り、損切りは元の入りからの一番遠い所の 1 pip 外。8 時間のうちに、損切り幅の 2 倍に先に届けば +2 倍、
先に損切りなら −1 倍、どちらも無ければ 8 時間後の値段。1 回 0.5 pips 引く。"""
import os, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"
L = pd.read_csv(T + "LOOK_R66_BLIND_BY_DESIGNER.csv", comment="#"); K = pd.read_csv(T + "r66_key.csv", comment="#"); P = pd.read_csv(T + "r66_after_fail.csv", comment="#")
assert len(L) == 42 and L.note.nunique() == 42 and all(os.path.exists(B + p) for p in L.picture)
d = L.merge(K, on="name").merge(P, on=["row", "N", "attempt", "side", "entry_utc"]); assert len(d) == 42, len(d)
def r(x):
    if pd.notna(x.t_opp_2R_min): return 2.0
    if pd.notna(x.t_opp_stop_min): return -1.0
    return x.opp_close_480 / x.opp_stop_pips
d["R"] = d.apply(r, axis=1); d["pips"] = d.R * d.opp_stop_pips - 0.5
def line(t, x): print(f"{t}: {len(x)} 回 / 2 倍に届いた {(x.R==2).sum()} / 損切り {(x.R==-1).sum()} / どちらも無し {((x.R!=2)&(x.R!=-1)).sum()} / 得 {(x.pips>0).sum()} 回 {100*(x.pips>0).mean():.0f}% / {x.pips.sum():+.0f} pips / 1 倍に届いた {x.t_opp_1R_min.notna().sum()}")
print("絵 42 枚のうち 42 枚を見て、先に書いた")
line("私が「入る」", d[d.call == "yes"]); line("私が「入らない」", d[d.call == "no"]); line("全部", d)
print(d[["name", "call", "opp_stop_pips", "opp_fav_60", "opp_adv_60", "opp_fav_480", "opp_adv_480", "t_opp_stop_min", "t_opp_1R_min", "t_opp_2R_min", "R"]].round(1).to_string(index=False))
