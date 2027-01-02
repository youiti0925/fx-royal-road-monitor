"""ボリンジャー第 27 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
第 26 回で見えた「入る前 4 時間にもう動いていた回が負け」「損切りが近い回が負け」が、39 回に選ぶ前の 290 回でも出るかを見る。AI 本人が数える。結果は第 22 回の表(利確 b、損切り s1〜s4、費用 0.5 込み)。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/"
lk = pd.read_csv(B + "LOOK_R27_BLIND_BY_DESIGNER.csv", comment="#"); assert len(lk) == 24 and lk.note.nunique() == 24
r = pd.read_csv(B + "tables/r22_check_by_designer.csv"); mi = pd.read_csv(B + "tables/r27_micro_all.csv", comment="#")
d = r.merge(mi, on="row", suffixes=("", "_m")); assert len(d) == 290
d["t"] = pd.to_datetime(d.entry_utc); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a, n):
    return f"{len(a)} 回 勝率 {(a[n]>0).mean():.0%} {a[n].sum():+.0f}(1 回 {a[n].mean():+.1f}。半年 " + " ".join(f"{a[a.h==x][n].sum():+.0f}" for x in HS) + ")" if len(a) else "0 回"
key = pd.read_csv(B + "tables/r27_key.csv"); p = lk.merge(key, on="micro").merge(d, on="row")
print("絵 24 枚(39 回に入っていない回)。結果は s4 が 2 倍以上なら s4、そうでなければ s1")
p["res"] = np.where(p.ok2x_b_s4 == "○", p.res_b_s4, p.res_b_s1)
for v, a in p.groupby("chased"): print(f"  追っている={v}: {len(a)} 枚 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {a.res.sum():+.0f}")
print(p.sort_values("micro")[["micro", "chased", "move_240m", "res", "ok2x_b_s4"]].round(0).to_string(index=False))
for s in ("s4", "s1"):
    n = f"res_b_{s}"; z = d[(d[f"ok2x_b_{s}"] == "○") & d[n].notna()]
    print(f"\n損切り {s}・利確が 2 倍以上の全部: " + f(z, n)); print("  39 回に入っていない回だけ: " + f(z[z.in39 == 0], n))
    for c in ("move_240m", "from_extreme_240m", "pos_in_range_240m", "move_480m", "move_1440m", f"pips_{s}"):
        m = z[c].median(); print(f"  {c} まん中 {m:.1f} | 大きい方: " + f(z[z[c] > m], n) + " | 小さい方: " + f(z[z[c] <= m], n))
        o = z[z.in39 == 0]; print(f"      39 回の外だけ | 大きい方: " + f(o[o[c] > m], n) + " | 小さい方: " + f(o[o[c] <= m], n))
