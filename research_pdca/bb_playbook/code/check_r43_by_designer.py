"""ボリンジャー第 43 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
第 42 回の「○ がそろった最初の時刻で入る」形を、入る前までの絵 48 枚で AI 本人が先に読んだ(LOOK_R43_BLIND_BY_DESIGNER.csv)。
48 枚 = ○ がそろった 30 回(a)+ 一度もそろわなかった 18 回(b、最初の時刻)。読む時は a・b も結果も見ていない。損切り A・費用 0.5。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/tables/"
lk = pd.read_csv(B + "LOOK_R43_BLIND_BY_DESIGNER.csv", comment="#"); assert len(lk) == 48 and lk.note.nunique() == 48 and set(lk.enter) <= {"yes", "no"}
d = pd.concat([pd.read_csv(B + "r33_late.csv", comment="#"), pd.read_csv(B + "r35_late.csv", comment="#")])
a = lk.merge(pd.read_csv(B + "r43_key.csv", comment="#"), on="name").merge(pd.read_csv(B + "r43_rows.csv"), on=["row", "N"]).merge(d, on=["row", "N"]); assert len(a) == 48
a["sg"] = np.where(a.side.str.lower() == "buy", 1, -1); a["p"] = (a.out_price_A - a.late_price) * a.sg * 100 - 0.5; a["w"] = a.p > 0; a["t"] = pd.to_datetime(a.late_utc)
def f(z): return f"{len(z):>3} 回 {z.w.sum():>2} 勝 {(~z.w).sum():>2} 敗 {z.w.mean():>4.0%} {z.p.sum():>+6.0f}" if len(z) else "  0 回"
def no(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_A)
    return z.loc[k]
print(a[["name", "side", "N", "g", "enter", "stop_pips_A", "rr_A", "p"]].round(1).to_string(index=False))
print("\n機械の ○ がそろった(a): " + f(a[a.g == "a"]) + " / そろわなかった(b): " + f(a[a.g == "b"]))
for e in ("yes", "no"): z = a[a.enter == e]; print(f"目で 入る={e}: {f(z)} | 重ならない {f(no(z))} | 損切りのまん中 {z.stop_pips_A.median():.0f}")
for g in "ab":
    for e in ("yes", "no"): print(f"  機械 {g} × 目 {e}: {f(a[(a.g == g) & (a.enter == e)])}")
# 後から見た事:機械 a で勝った回は損切りが遠い回が多い。2 年分の「○ がそろった最初の時刻で入る」全部で、損切りの幅ごとに並べる(第 42 回のスクリプトをそのまま走らせて v を取る)。
import runpy, io, contextlib
with contextlib.redirect_stdout(io.StringIO()): g = runpy.run_path(B + "../code/check_r42_by_designer.py")
v, f2, no2 = g["v"], g["f"], g["no"]
print("\n損切りの幅ごと(○ がそろった最初の時刻で入る、2 年分。重なりは数えたまま | 重ならない):")
for lo, hi in ((0, 40), (40, 60), (60, 90), (90, 999)): z = v[(v.stop_pips_A >= lo) & (v.stop_pips_A < hi)]; print(f"  損切り {lo:>2}〜{hi:<3} pips: {f2(z)} | {f2(no2(z))}")
L = v[~v.w]; W = v[v.w].sort_values("t").reset_index(drop=True); W = W.iloc[np.unique(np.linspace(0, len(W) - 1, 12).round().astype(int))]
pd.concat([L, W]).sort_values("t")[["row", "N"]].to_csv(B + "r44_rows.csv", index=False); print(f"r44_rows.csv {len(L) + len(W)} 行(負け {len(L)} 全部 + 勝ち {len(W)}。入った後の絵で負けを 4 つに分ける用)")
