"""別ルート dride36(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
入る所までしか描いていない絵 47 枚で「入る・入らない」を先に書き(先にコミット)、ここで結果を開く。費用は足さない。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first; pic_first.require("dride36_blind")
T = B + "research_pdca/v9_maride/tables/"
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride36_blind"].copy(); L["name"] = L.picture.str[-7:-4]
K = pd.read_csv(T + "dride36_key.csv"); E = pd.read_csv(T + "dride35_entries.csv", comment="#")
d = L.merge(K, on="name").merge(E, on=["row", "N", "attempt", "side", "entry_utc"]); assert len(d) == 47, len(d)
d["pl"] = (d.out_price - d.entry_price) * np.where(d.side == "BUY", 1, -1) * 100
def line(x): p = x.pl; return f"{len(p):3d} 回 {(p>0).sum():2d} 勝 {(p<=0).sum():2d} 敗 {100*(p>0).mean():3.0f}% {p.sum():+6.0f} pips {(p/x.stop_pips).sum():+6.1f} 倍" if len(p) else "0 回"
print("絵 47 枚のうち 47 枚を見て、先に書いた"); print("全部        :", line(d))
print("入ると書いた:", line(d[d.enter == "yes"])); print("入らない    :", line(d[d.enter == "no"]))
for e in ("yes", "no"):
    x = d[d.enter == e]; print(e, " ".join(f"{n}({p:+.0f})" for n, p in zip(x.name, x.pl)))
