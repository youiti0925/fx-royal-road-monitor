"""別ルート dride41 の答え合わせ(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
横ばいの端で、反転を確かめてから入る。損切りは 5 分足の山谷の 1 pip 外、利確は反対の端。
入る所までの絵 48 枚で「入るか」を先に書いた(LOOKED_ALT.csv の dride41_blind。先にコミット済み)。費用なし。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/v9_maride/tables/"
sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first; pic_first.require("dride41_blind")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride41_blind"].copy(); L["name"] = L.picture.str[-7:-4]
K = pd.read_csv(T + "dride41_key.csv", comment="#"); P = pd.read_csv(T + "dride41_entries.csv", comment="#")
k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]; P = P.drop_duplicates(k)
d = L.merge(K, on="name").merge(P, on=k); assert len(d) == 48, len(d)
sg = np.where(d.side == "BUY", 1, -1)
d["元"] = (d.out_price - d.entry_price) * sg * 100; d["1 倍で損切りを入った値段へ"] = (d.be_out_price - d.entry_price) * sg * 100
def line(t, x, c): p = x[c]; print(f"  {t}: {len(x)} 回 {(p>0.05).sum()} 勝 {(p<=0.05).sum()} 敗 {100*(p>0.05).mean() if len(x) else 0:.0f}% {p.sum():+.0f} pips({(p/x.stop_pips).sum():+.1f} 倍)")
print("絵 48 枚のうち 48 枚を見て、先に書いた")
for c in ("元", "1 倍で損切りを入った値段へ"):
    print(c); line("全部", d, c); line("私が「入る」", d[d.enter == "yes"], c); line("私が「入らない」", d[d.enter == "no"], c)
print("元の降り方の内訳:", d.reason.value_counts().to_dict(), "/ 1 倍に届いた", int(d.t_1R_min.notna().sum()))
print("損切り幅 6 pips 未満"); line("全部", d[d.stop_pips < 6], "元"); print("損切り幅 6 pips 以上"); line("全部", d[d.stop_pips >= 6], "元")
print("場面の線から離れる向き(with_line_side=1)"); line("全部", d[d.with_line_side == 1], "元"); print("線へ向かう向き"); line("全部", d[d.with_line_side == 0], "元")
print(d[["name", "enter", "side", "stop_pips", "target_pips", "edge_touches", "mfe_pips", "mae_pips", "reason", "元", "1 倍で損切りを入った値段へ"]].round(1).to_string(index=False))
