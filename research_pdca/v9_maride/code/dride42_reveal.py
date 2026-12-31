"""別ルート dride42 の答え合わせ(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
横ばいの端で反転を確かめて入る形(dride41 と同じ入り方)。入る所までの絵で先に答えを書いた 2 組:
dride41_blind(F01〜F48)と dride42_blind(G01〜G48)。降り方 5 通りを並べる。費用なし(cost=0.5 の行も出す)。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/v9_maride/tables/"
sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride41_blind"); pic_first.require("dride42_blind")
A = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv")
X = pd.read_csv(T + "dride42_exits.csv", comment="#")
k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]; k2 = ["side", "entry_utc", "stop_price"]
P = pd.read_csv(T + "dride41_entries.csv", comment="#")[k + ["stop_price"]].drop_duplicates(k)
out = []
for nm in ("dride41", "dride42"):
    L = A[A["count"] == nm + "_blind"].copy(); L["name"] = L.picture.str[-7:-4]
    K = pd.read_csv(T + nm + "_key.csv", comment="#")
    d = L.merge(K, on="name").merge(P, on=k); assert len(d) == 48, len(d)
    d = d[["name", "enter", "note"] + k2].merge(X, on=k2); assert len(d) == 48, (nm, len(d)); d["組"] = nm; out.append(d)
d = pd.concat(out); sg = np.where(d.side == "BUY", 1, -1); pp = lambda c: (d[c] - d.entry_price) * sg * 100
d["元"] = pp("orig_out_price"); d["1 倍で全部降りる"] = pp("x1_out_price"); d["半分 1 倍・半分は建値で利確まで"] = (pp("h1_a_price") + pp("h1_b_price")) / 2
d["1 倍の後 5 分足の山谷へ追う"] = pp("t5_out_price"); d["30 分で 0.5 倍に届かなければ降りる"] = pp("q30_out_price")
V = ["元", "1 倍で全部降りる", "半分 1 倍・半分は建値で利確まで", "1 倍の後 5 分足の山谷へ追う", "30 分で 0.5 倍に届かなければ降りる"]
def line(t, x, c): p = x[c]; print(f"  {t}: {len(x)} 回 {(p>0.05).sum()} 勝 {(p<=0.05).sum()} 敗 {100*(p>0.05).mean() if len(x) else 0:.0f}% {p.sum():+.0f} pips(費用 0.5 引くと {p.sum()-0.5*len(x):+.0f})({(p/x.stop_pips).sum():+.1f} 倍)")
print("絵 96 枚のうち 96 枚を見て、先に書いた")
for c in V:
    print(c)
    for g, x in (("2 組の全部", d), ("dride41 の 48", d[d.組 == "dride41"]), ("dride42 の 48", d[d.組 == "dride42"]), ("私が「入る」", d[d.enter == "yes"]), ("私が「入らない」", d[d.enter == "no"]),
                 ("dride42 だけ 私が「入る」", d[(d.組 == "dride42") & (d.enter == "yes")]), ("dride42 だけ 私が「入らない」", d[(d.組 == "dride42") & (d.enter == "no")])): line(g, x, c)
print("入る前 60 分の動き(入る向きを + )。元の降り方"); 
for t, x in (("向かってきた(−10 pips より下)", d[d.pre60_move_pips < -10]), ("−10〜0", d[(d.pre60_move_pips >= -10) & (d.pre60_move_pips < 0)]), ("0 以上", d[d.pre60_move_pips >= 0])): line(t, x, "元")
h = pd.to_datetime(d.entry_utc).dt.hour; print("UTC 21〜22 時台"); line("全部", d[h.isin([21, 22])], "元"); print("それ以外"); line("全部", d[~h.isin([21, 22])], "元")
print(d[d.組 == "dride42"][["name", "enter", "side", "stop_pips", "pre60_move_pips", "orig_reason"] + V[:2]].round(1).to_string(index=False))
