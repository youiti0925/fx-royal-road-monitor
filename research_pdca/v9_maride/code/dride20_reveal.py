"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride20:dride19 で後から見て良かった組(72 時間の走りが小さい × 60 分の帯が広い = a、24 回)と、ほかの組(b、12 回)の、入る前までの絵 36 枚を、
どちらの組か隠して AI 本人が先に読んだ(LOOKED_ALT.csv の dride20_36)。その後でここを走らせて結果を開く。損切り C。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride20_36")
V = R + "research_pdca/v9_maride/tables/"
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")])
lk = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); lk = lk[lk["count"] == "dride20_36"][["panel", "enter"]].rename(columns={"panel": "name"})
a = lk.merge(pd.read_csv(V + "dride20_key.csv", comment="#"), on="name").merge(pd.read_csv(V + "dride20_rows.csv"), on=["row", "N"]).merge(d, on=["row", "N"]); assert len(a) == 36
a["sg"] = np.where(a.side.str.upper() == "BUY", 1, -1); a["p"] = (a.out_price_C - a.late_price) * a.sg * 100; a["w"] = a.p > 0; a["t"] = pd.to_datetime(a.late_utc)
def f(z): return f"{len(z):>3} 回 {z.w.sum():>2} 勝 {(~z.w).sum():>2} 敗 {z.w.mean():>4.0%} {z.p.sum():>+6.0f}" if len(z) else "  0 回"
def no(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_C)
    return z.loc[k]
print(a.sort_values("name")[["name", "side", "N", "g", "enter", "stop_pips_C", "rr_C", "out_reason_C", "p"]].round(1).to_string(index=False))
print("\n組 a(走り小 × 帯広): " + f(a[a.g == "a"]) + " / 組 b(ほか): " + f(a[a.g == "b"]))
for e in ("yes", "no"): z = a[a.enter == e]; print(f"目で 入る={e}: {f(z)} | 重ならない {f(no(z))} | 損切りのまん中 {z.stop_pips_C.median():.0f}")
for g in "ab":
    for e in ("yes", "no"): print(f"  組 {g} × 目 {e}: {f(a[(a.g == g) & (a.enter == e)])}")
print("損切りの幅ごと(36 回): " + " / ".join(f"{lo}〜{hi} {f(a[(a.stop_pips_C >= lo) & (a.stop_pips_C < hi)])}" for lo, hi in ((0, 40), (40, 60), (60, 999))))
