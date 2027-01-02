"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride27:近い損切りで入った 139 回(dride26 と同じ回。絵は dride24〜26 で見た)の、入る時点の周りの数字(作業役の表 dride27_columns.csv。結果は使っていない)を、
まん中で 2 つに分けて、そのまま持った結果(base)と比べる。境は「まん中」だけ。列は 18 個あるので、たまたまの差が 1〜2 個は出る前提で読む。"""
import sys, runpy, io, contextlib, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride26_36")
with contextlib.redirect_stdout(io.StringIO()): g = runpy.run_path(R + "research_pdca/v9_maride/code/dride26_reveal.py")
a = g["a"].merge(pd.read_csv(R + "research_pdca/v9_maride/tables/dride27_columns.csv", comment="#").drop(columns=["side", "in_utc"]), on=["row", "N", "attempt"]); assert len(a) == 139
a["w"] = a.p_base > 0; a["u"] = a.p_base / a.R_pips; a["t2"] = a.p_t2 > 0
a["h"] = pd.to_datetime(a.in_utc).map(lambda t: 0 if t < pd.Timestamp("2022-08-01") else 1 if t < pd.Timestamp("2023-02-01") else 2 if t < pd.Timestamp("2023-08-01") else 3)
C = [c for c in pd.read_csv(R + "research_pdca/v9_maride/tables/dride27_columns.csv", comment="#").columns if c not in ("row", "N", "side", "attempt", "in_utc")] + ["R_pips"]
print(f"全部 {len(a)} 回: 得 {a.w.mean():.0%} 2 倍に届く {a.t2.mean():.0%} 金額をそろえて {a.u.sum():+.1f} 倍\n列 | 小さい側: 回 得 2倍 倍 | 大きい側: 回 得 2倍 倍 | 半年ごとに大きい側の方が得の割合が高い数(4 つ中)")
out = []
for c in C:
    m = a[c].median(); lo, hi = a[a[c] <= m], a[a[c] > m]
    if len(hi) < 20: continue
    k = sum((a[(a.h == h) & (a[c] > m)].w.mean() > a[(a.h == h) & (a[c] <= m)].w.mean()) for h in range(4))
    out.append((abs(hi.w.mean() - lo.w.mean()), f"{c:<18} まん中 {m:>7.2f} | {len(lo):>3} {lo.w.mean():>4.0%} {lo.t2.mean():>4.0%} {lo.u.sum():>+6.1f} | {len(hi):>3} {hi.w.mean():>4.0%} {hi.t2.mean():>4.0%} {hi.u.sum():>+6.1f} | {k}"))
for _, s in sorted(out, reverse=True): print(s)
for k in (1, 2, 3): z = a[a.attempt == k]; print(f"{k} 回目: {len(z)} 回 得 {z.w.mean():.0%} 2 倍 {z.t2.mean():.0%} {z.u.sum():+.1f} 倍")
