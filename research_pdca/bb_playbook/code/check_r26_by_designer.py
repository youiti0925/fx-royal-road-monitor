"""ボリンジャー第 26 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
入る瞬間の勢いを、勝ち負けを隠した絵で先に書き(LOOK_R26_BLIND_BY_DESIGNER.csv)、後から鍵を開いて第 23 回の結果(b・s4・そのまま持つ)と合わせる。AI 本人が数える。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/"
lk = pd.read_csv(B + "LOOK_R26_BLIND_BY_DESIGNER.csv", comment="#"); assert len(lk) == 39 and lk.note.nunique() == 39
key = pd.read_csv(B + "tables/r26_key.csv"); pa = pd.read_csv(B + "tables/r23_path.csv", comment="#")[["picture", "row"]]; pa["picture"] = pa.picture.str[:3]
r = pd.read_csv(B + "tables/r23_check_by_designer.csv", comment="#")[["row", "h", "base", "hrs_base", "pips_s4"]]
mi = pd.read_csv(B + "tables/r26_micro.csv", comment="#").drop(columns="picture")
d = lk.merge(key, on="micro").merge(pa, on="picture").merge(r, on="row").merge(mi, on="micro"); assert len(d) == 39
HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
f = lambda a: f"{len(a)} 回 {(a.base>0).sum()} 勝 {(a.base<=0).sum()} 敗 勝率 {(a.base>0).mean():.0%} {a.base.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].base.sum():+.0f}" for x in HS) + f")12 時間以内の負け {((a.base<=0)&(a.hrs_base<=12)).sum()}"
print("全部:", f(d))
for v in ("strong", "weak", "none"): print(f"私の目 {v}:", f(d[d.momentum == v]))
print("私の目 strong+weak:", f(d[d.momentum != "none"]))
print("機械の列(入る前の 1 分足。まん中で 2 つに分ける)")
for c in ("move_15m", "move_60m", "move_240m", "range_60m", "from_extreme_60m", "from_extreme_240m", "minutes_since_extreme_240m", "last5_dir", "dist_to_stop_pips"):
    m = d[c].median(); print(f"  {c} まん中 {m:.1f} | 大きい方:", f(d[d[c] > m]), "| 小さい方:", f(d[d[c] <= m]))
for c in ("m5_higher_low",):
    for v, a in d.groupby(c): print(f"  {c}={v}:", f(a))
d.drop(columns=["row"]).to_csv(B + "tables/r26_check_by_designer.csv", index=False)
print(d.sort_values("micro")[["micro", "picture", "momentum", "base", "hrs_base", "move_60m", "from_extreme_60m"]].round(0).to_string(index=False))
