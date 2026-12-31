"""別ルート dride37 の答え合わせ(実験)。2 時間後までの絵 48 枚で「持つ・降りる」を先に書いた(LOOKED_ALT.csv の dride37_blind。先にコミット済み)。
持つ = 損切りか利確か期限まで持つ。降りる = 2 時間後の値段で降りる。費用なし。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/v9_maride/tables/"
sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first; pic_first.require("dride37_blind")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride37_blind"].copy(); L["name"] = L.picture.str[-7:-4]
K = pd.read_csv(T + "dride37_key.csv", comment="#"); P = pd.read_csv(T + "dride37_path.csv", comment="#").drop_duplicates(["side", "entry_utc", "stop_price"])
d = L.merge(K, on="name").merge(P, on=["row", "N", "attempt", "side", "entry_utc"]); assert len(d) == 48, len(d)
d["hold"] = (d.out_price - d.entry_price) * d.side.map({"BUY": 1, "SELL": -1}) * 100; d["ex"] = d.pl_120
def line(t, x, c):
    w = (x[c] > 0).sum(); print(f"{t}: {len(x)} 回 {w} 勝 {len(x)-w} 敗 勝率 {100*w/max(len(x),1):.0f}% {x[c].sum():+.0f} pips({(x[c]/x.stop_pips).sum():+.1f} 倍)")
h, e = d[d.enter == "yes"], d[d.enter == "no"]
line("私が「持つ」→ 最後まで持った", h, "hold"); line("  (同じ回を 2 時間で降りたら)", h, "ex")
line("私が「降りる」→ 2 時間で降りた", e, "ex"); line("  (同じ回を最後まで持ったら)", e, "hold")
d["mine"] = d.hold.where(d.enter == "yes", d.ex); line("私の答えどおり", d, "mine"); line("全部持つ", d, "hold"); line("全部 2 時間で降りる", d, "ex")
print(d[["name", "enter", "stop_pips", "pl_120", "hold", "reason"]].round(1).to_string(index=False))
