"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride8:入った後 2 時間の動きで「勢いがある・ない」を読み、ない回は 2 時間で降りる(所有者 M671)。AI 本人が数える。
先に絵 24 枚(入った後 2 時間までしか描いていない絵。LOOKED_ALT.csv の dride8_24。yes = 勢いがある=持つ、no = 降りる)。最後までの結果は dride5_result.csv(AI 本人が数えた物)。
機械の物差し(AI の仮の決め方):2 時間後の位置 pos_120_R(損切り幅の何倍か)が t 未満なら 2 時間後の終値で降りる。t を 5 通り並べる。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride8_24")
V = R + "research_pdca/v9_maride/tables/"
e = pd.read_csv(V + "dride8_early.csv", comment="#"); r = pd.read_csv(V + "dride5_result.csv")[["row", "entry", "sg", "h", "long_pull", "in_utc", "mfe_R", "x0", "x2", "x0_hrs", "x2_hrs"]]
d = e.merge(r, on="row"); assert len(d) == 321; d["t"] = pd.to_datetime(d.in_utc); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
d["out120"] = (d.exit_price_120 - d.entry) * d.sg * 100          # 2 時間で降りた時の pips(切られた回は損切りの値段)
print(f"点検: 2 時間以内に切られた {int(d.stopped_by_120.sum())} 回の out120 と x0 のずれ {(d[d.stopped_by_120==1].out120 - d[d.stopped_by_120==1].x0).abs().max():.2f} pips")
k = pd.read_csv(V + "dride8_key.csv", comment="#"); lk = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); lk = lk[lk["count"] == "dride8_24"][["panel", "enter"]].rename(columns={"panel": "micro"})
q = lk.merge(k, on="micro").merge(d, on="row"); assert len(q) == 24; print("絵 24 枚(先に書いた答え。yes = 勢いがある)")
for v, a in q.groupby("enter"): print(f"  {v}: {len(a)} 枚 | そのまま持つ {(a.x0>0).sum()} 勝 {(a.x0<=0).sum()} 敗 {a.x0.sum():+.0f}(X2 {a.x2.sum():+.0f})| 2 時間で降りる {a.out120.sum():+.0f}")
print(q.sort_values("micro")[["micro", "side", "enter", "pos_120_R", "mfe_R", "x0", "x2", "out120"]].round(2).to_string(index=False))
def no(z, res, hrs):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); kk = []
    for i, q in z.iterrows():
        if q.t >= free: kk.append(i); free = q.t + pd.Timedelta(hours=q[hrs])
    return z.loc[kk]
def f(a, c): return f"{len(a)} 回 {(a[c]>0).mean():.0%} {a[c].sum():+.0f}(半年 " + " ".join(f"{a[a.h==x][c].sum():+.0f}" for x in HS) + ")"
for nm, z in (("押しが長い回 141", d[d.long_pull == 1]), ("全部 321", d)):
    print("\n" + nm); print("  そのまま(X2): " + f(z, "x2") + " | 重ならない: " + f(no(z, "x2", "x2_hrs"), "x2"))
    for t in (-0.25, 0.0, 0.25, 0.5, 1.0):
        z = z.copy(); cut = (z.stopped_by_120 == 0) & (z.pos_120_R < t); z["y"] = np.where(cut, z.out120, z.x2); z["yh"] = np.where(cut, 2.0, z.x2_hrs)
        keep = z[~cut & (z.stopped_by_120 == 0)]
        print(f"  t={t:+.2f}: 降りた {int(cut.sum())} 回(降りた分 {z[cut].out120.sum():+.0f}、持っていたら {z[cut].x2.sum():+.0f})| 持った {len(keep)} 回 勝率 {(keep.x2>0).mean():.0%} {keep.x2.sum():+.0f} | 合計 " + f(z, "y") + " | 重ならない: " + f(no(z, "y", "yh"), "y"))
