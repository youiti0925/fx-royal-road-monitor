"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride6:入った後に損切り幅ぶん進んだ回と進まなかった回を、入る前の動きの列で比べる。AI 本人が数える。
先に絵 24 枚(LOOKED_ALT.csv の dride6_24。入る前までしか描いていない絵で、結果を見る前に書いた)。結果は dride5_result.csv(AI 本人が数えた物)。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride6_24")
V = R + "research_pdca/v9_maride/tables/"
p = pd.read_csv(V + "dride6_pre.csv", comment="#"); r = pd.read_csv(V + "dride5_result.csv")[["row", "mfe_R", "x0", "x2", "x5", "h", "in_utc", "x0_hrs", "x2_hrs"]]
d = p.merge(r, on="row"); assert len(d) == 321; d["t"] = pd.to_datetime(d.in_utc); d["r1"] = d.mfe_R >= 1; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a): return f"{len(a)} 回 進んだ {a.r1.mean():.0%} | 持つ {(a.x0>0).mean():.0%} {a.x0.sum():+.0f} | X2 {a.x2.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].x2.sum():+.0f}" for x in HS) + ")"
k = pd.read_csv(V + "dride6_key.csv", comment="#"); lk = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); lk = lk[lk["count"] == "dride6_24"][["panel", "enter"]].rename(columns={"panel": "micro"})
q = lk.merge(k, on="micro").merge(d, on="row"); print("絵 24 枚(先に書いた答え)")
for v, a in q.groupby("enter"): print(f"  入る={v}: {len(a)} 枚 進んだ {a.r1.sum()} 枚 | 持つ {(a.x0>0).sum()} 勝 {(a.x0<=0).sum()} 敗 {a.x0.sum():+.0f} | X2 {a.x2.sum():+.0f}")
print(q.sort_values("micro")[["micro", "side", "enter", "mfe_R", "x0", "x2"]].round(1).to_string(index=False))
cols = [c for c in p.columns if c not in ("row", "side", "time_utc", "long_pull")]
for nm, z in (("押しが長い回 141", d[d.long_pull == 1]), ("全部 321", d)):
    print("\n" + nm + ": " + f(z))
    for c in cols:
        m = z[c].median(); print(f"  {c} まん中 {m:.1f} | 大: " + f(z[z[c] > m]) + " | 小: " + f(z[z[c] <= m]))
