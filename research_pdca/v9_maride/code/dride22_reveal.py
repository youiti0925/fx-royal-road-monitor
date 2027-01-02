"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride22:遅く入る直前の 1 分足の動き(dride22_micro.csv、作業役が測った。AI の仮定)と勝ち負けを、AI 本人が合わせる。損切り C、2 倍以上ある行。
列ごとに、まん中で 2 つに分けて勝率を比べる(4 つの半年で同じ向きか)。絵は dride20(36 枚、入る前まで)と dride21(27 枚、入った後)を見た後。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride20_36"); pic_first.require("dride21_27")
V = R + "research_pdca/v9_maride/tables/"
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2)].copy()
m = pd.read_csv(V + "dride22_micro.csv", comment="#"); C = [c for c in m.columns if c not in ("row", "N", "side", "late_utc", "late_price", "stop_pips_C", "time_utc") and pd.api.types.is_numeric_dtype(m[c])]
d = d.merge(m[["row", "N"] + C], on=["row", "N"], how="left")
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["p"] = (d.out_price_C - d.late_price) * d.sg * 100; d["w"] = d.p > 0; d["t"] = pd.to_datetime(d.late_utc)
t0 = pd.to_datetime(d.time_utc); d["h"] = np.select([t0 < "2022-08-01", t0 < "2023-02-01", t0 < "2023-08-01"], [1, 2, 3], 4)
def ff(z): return f"{len(z):>3} 回 {z.w.sum():>3} 勝 {(~z.w).sum():>3} 敗 {z.w.mean() if len(z) else 0:>4.0%} {z.p.sum():>+6.0f}(半年 " + " ".join(f"{z[z.h==k].p.sum():+.0f}" for k in (1, 2, 3, 4)) + f")損切りのまん中 {z.stop_pips_C.median():.0f}"
def non(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_C)
    return z.loc[k]
for nm, x in (("8・12 時間後の行", d[d.N.isin([8, 12])]), ("全部の N の行(重なりあり)", d)):
    print(f"{nm}: {len(x)} 行 勝率 {x.w.mean():.0%}"); rows = []
    for c in C:
        z = x[x[c].notna()]; md = z[c].median(); hi, lo = z[z[c] > md], z[z[c] <= md]
        if len(hi) < 15 or len(lo) < 15: continue
        df = hi.w.mean() - lo.w.mean(); same = int(sum(np.sign(z[(z.h == k) & (z[c] > md)].w.mean() - z[(z.h == k) & (z[c] <= md)].w.mean()) == np.sign(df) for k in (1, 2, 3, 4)))
        rows.append((abs(df), f"  {c:<24} まん中 {md:>6.2f} 大 {len(hi):>3} {hi.w.mean():>4.0%} {hi.p.sum():>+6.0f} / 小 {len(lo):>3} {lo.w.mean():>4.0%} {lo.p.sum():>+6.0f} / 差 {df:>+5.0%} / 同じ向きの半年 {same}/4 / 損切りのまん中 大 {hi.stop_pips_C.median():.0f} 小 {lo.stop_pips_C.median():.0f}"))
    for _, s in sorted(rows, reverse=True): print(s)
print("\n損切りの幅と分けて見る(R で割った列は損切りが遠いほど小さくなる。8・12 時間後の行)")
x = d[d.N.isin([8, 12])].copy(); x["sb"] = pd.cut(x.stop_pips_C, [0, 25, 40, 60, 9999], labels=["<25", "25-40", "40-60", ">=60"])
print("  損切りの幅だけ: " + " / ".join(f"{s} {len(z)} 回 {z.w.mean():.0%} {z.p.sum():+.0f}" for s, z in x.groupby("sb", observed=True)))
for c in ("m60_maxdd_R", "pos_in_m240", "m180_move_R", "m60_range_R", "m60_eff"):
    md = x[c].median(); print(f"  {c}(まん中 {md:.2f}): " + " / ".join(f"{s} 大 {(z[c] > md).sum()} 回 {z[z[c] > md].w.mean() if (z[c] > md).any() else 0:.0%}・小 {(z[c] <= md).sum()} 回 {z[z[c] <= md].w.mean() if (z[c] <= md).any() else 0:.0%}" for s, z in x.groupby("sb", observed=True)))
print("重ならないように数える(8・12 時間後の最初の 1 回)、損切りの幅ごと:")
f8 = x.sort_values(["row", "N"]).groupby("row").head(1)
for lo, hi in ((0, 25), (25, 40), (40, 60), (60, 9999)): print(f"  {lo}〜{hi}: {ff(non(f8[(f8.stop_pips_C >= lo) & (f8.stop_pips_C < hi)]))}")
print("1 回に賭ける金額を同じにした時(損切りまでを 1 と数える。遠い損切りは枚数を減らす)、重ならない数え方:")
for lo, hi in ((0, 25), (25, 40), (40, 60), (60, 9999)):
    z = non(f8[(f8.stop_pips_C >= lo) & (f8.stop_pips_C < hi)]); r = z.p / z.stop_pips_C; print(f"  損切り {lo}〜{hi}: {len(z)} 回 勝率 {z.w.mean():.0%} 合計 {r.sum():+.1f} 倍(1 回あたり {r.mean():+.2f} 倍)")
