"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride9:合図ですぐ入らず 2 時間後に入る。その時までにどれだけ進んだか(pos_120_R)で分ける。損切り 3 通り(A 元の線/B 元の入る値段/C 2 時間の一番悪い値)。AI 本人が数える。
先に絵 24 枚(LOOKED_ALT.csv の dride9_24。結果まで描いた絵=後から見た感想)。利確が損切りの 2 倍以上の回だけ数える。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride9_24")
V = R + "research_pdca/v9_maride/tables/"
d = pd.read_csv(V + "dride9_late.csv", comment="#"); r = pd.read_csv(V + "dride5_result.csv")[["row", "sg", "h", "long_pull"]]; d = d.merge(r, on="row")
d["t"] = pd.to_datetime(d.late_utc); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a): return (f"{len(a)} 回 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {(a.res>0).mean():.0%} {a.res.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切りまん中 {a.sp.median():.0f}") if len(a) else "0 回"
def no(z):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = q.to
    return z.loc[k]
for X in "ABC":
    for sfx, nm in (("", "持つ"), ("2", "2 倍進んだら損切りを入った値段へ")):
        z = d[(d[f"valid_{X}"] == 1) & (d[f"rr_{X}"] >= 2)].copy(); z["res"] = (z[f"out_price_{X}{sfx}"] - z.late_price) * z.sg * 100; z["sp"] = z[f"stop_pips_{X}"]; z["to"] = pd.to_datetime(z[f"out_utc_{X}{sfx}"])
        print(f"\n損切り {X}・{nm}: " + f(z) + " | 重ならない: " + f(no(z)))
        for lo, hi, lab in ((-9, 0, "逆へ行った"), (0, 0.25, "0〜4 分の 1"), (0.25, 0.5, "4 分の 1〜半分"), (0.5, 1, "半分〜1 倍"), (1, 99, "1 倍以上")):
            a = z[(z.pos_120_R >= lo) & (z.pos_120_R < hi)]; print(f"  2 時間で{lab}: " + f(a))
