"""別ルート dride40 の答え合わせ(実験)。抜けた後、押して、また進み始めた所で入る。損切りは押しの底の 1 pip 外。
入る所までの絵 48 枚で「入るか」を先に書いた(LOOKED_ALT.csv の dride40_blind。先にコミット済み)。費用なし。
降り方 3 通り:元(損切りか利確か期限)/be(損切り幅の 1 倍に届いたら損切りを入った値段へ)/trail(5 分足の押しの 1 pip 外へ追う)。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/v9_maride/tables/"
sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first; pic_first.require("dride40_blind")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride40_blind"].copy(); L["name"] = L.picture.str[-7:-4]
K = pd.read_csv(T + "dride40_key.csv", comment="#"); P = pd.read_csv(T + "dride40_entries.csv", comment="#")
P = P.dropna(subset=["entry_utc"]).drop_duplicates(["side", "entry_utc", "stop_price"])
d = L.merge(K, on="name").merge(P, on=["row", "N", "attempt", "side", "entry_utc"]); assert len(d) == 48, len(d)
sg = np.where(d.side == "BUY", 1, -1)
for k, c in (("base", "out_price"), ("be", "be_out_price"), ("trail", "trail_out_price")): d[k] = (d[c] - d.entry_price) * sg * 100
def line(t, x, k): p = x[k]; print(f"  {t}: {len(x)} 回 {(p>0.05).sum()} 勝 {100*(p>0.05).mean():.0f}% {p.sum():+.0f} pips({(p/x.stop_pips).sum():+.1f} 倍)")
print("絵 48 枚のうち 48 枚を見て、先に書いた")
for k, nm in (("base", "元"), ("be", "1 倍で損切りを入った値段へ"), ("trail", "5 分足の押しへ追う")):
    print(nm); line("私が「入る」", d[d.enter == "yes"], k); line("私が「入らない」", d[d.enter == "no"], k); line("全部", d, k)
print("元の降り方の内訳:", d.reason.value_counts().to_dict(), "/ 1 倍に届いた", d.t_first_1R_min.notna().sum(), "/ 2 倍に届いた", d.t_first_2R_min.notna().sum())
print("押しが線の上で止まった回(pull_low_vs_L >= 0)"); line("全部", d[d.pull_low_vs_L_pips >= 0], "base"); print("押しが線の下まで沈んだ回"); line("全部", d[d.pull_low_vs_L_pips < 0], "base")
print(d[["name", "enter", "stop_pips", "chase_pips", "pull_low_vs_L_pips", "mfe_120", "reason", "base", "be", "trail"]].round(1).to_string(index=False))
