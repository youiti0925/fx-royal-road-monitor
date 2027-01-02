"""別ルート dride39 の答え合わせ(実験)。切られた所までの絵 49 枚で「反対向きに入るか」を先に書いた(LOOKED_ALT.csv の dride39_blind。先にコミット済み)。
反対向き:切られた値段で入り、損切りは元の入りからの一番遠い所の 1 pip 外。利確は決めていないので、8 時間のうちに
「損切り幅の 2 倍に先に届いた=+2 倍」「先に損切り=−1 倍」「どちらも無し= 8 時間後の値段」で数える。費用なし。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/v9_maride/tables/"
sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first; pic_first.require("dride39_blind")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride39_blind"].copy(); L["name"] = L.picture.str[-7:-4]
K = pd.read_csv(T + "dride39_key.csv", comment="#"); P = pd.read_csv(T + "dride39_after_fail.csv", comment="#")
d = L.merge(K, on="name").merge(P, on=["row", "N", "attempt", "side", "entry_utc"]); assert len(d) == 49, len(d)
def r(x):
    if pd.notna(x.t_opp_2R_min): return 2.0
    if pd.notna(x.t_opp_stop_min) and x.t_opp_stop_min <= 480: return -1.0
    return x.opp_close_480 / x.opp_stop_pips
d["R"] = d.apply(r, axis=1); d["pips"] = d.R * d.opp_stop_pips; d["one"] = d.t_opp_1R_min.notna()
def line(t, x):
    print(f"{t}: {len(x)} 回 / 2 倍に届いた {(x.R==2).sum()} / 損切り {(x.R==-1).sum()} / どちらも無し {((x.R!=2)&(x.R!=-1)).sum()} / 得 {(x.R>0).sum()} 回 {100*(x.R>0).mean():.0f}% / {x.pips.sum():+.0f} pips({x.R.sum():+.1f} 倍) / 1 倍に届いた {x.one.sum()}")
line("私が「入る」", d[d.enter == "yes"]); line("私が「入らない」", d[d.enter == "no"]); line("全部", d)
line("反対の損切りが 35 pips 以下", d[d.opp_stop_pips <= 35]); line("反対の損切りが 35 pips より遠い", d[d.opp_stop_pips > 35])
print(d[["name", "enter", "opp_stop_pips", "opp_fav_60", "opp_adv_60", "opp_fav_480", "opp_adv_480", "t_opp_stop_min", "t_opp_1R_min", "t_opp_2R_min", "R"]].round(1).to_string(index=False))
