"""ボリンジャーの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
r45(発表・週明けの列)と r46(遅い入りの時点で測った周りの列)を、AI 本人が勝ち負けと合わせる。損切り A、2 倍以上ある行。
列ごとに、まん中で 2 つに分けて勝率を比べる(4 つの半年で同じ向きか)。○ がそろった形(check_r42 の v)でも見る。"""
import pandas as pd, numpy as np, runpy, io, contextlib
R = "/home/user/fx-royal-road-monitor/"; B = R + "research_pdca/bb_playbook/tables/"
with contextlib.redirect_stdout(io.StringIO()): g = runpy.run_path(R + "research_pdca/bb_playbook/code/check_r42_by_designer.py")
d, v, f, no = g["d"], g["v"], g["f"], g["no"]
c = pd.read_csv(B + "r46_context_late.csv", comment="#"); n = pd.read_csv(B + "r45_news.csv", comment="#")
C = [x for x in c.columns if x not in ("row", "side", "N", "source", "late_utc", "late_price", "R_pips", "hour_utc", "weekday")]
NW = ["hrs_to_next_big", "hrs_since_last_big", "hrs_to_next_event", "jump5_before_R"]
c = c[["row", "N"] + C].rename(columns={x: "L_" + x for x in C}); C = ["L_" + x for x in C] + NW
def prep(x):
    x = x.merge(c, on=["row", "N"], how="left").merge(n[["row", "N", "weekend_open"] + NW], on=["row", "N"], how="left")
    x["p"] = (x.out_price_A - x.late_price) * np.where(x.side.str.upper() == "BUY", 1, -1) * 100 - 0.5; x["w"] = x.p > 0
    t = pd.to_datetime(x.signal_utc); x["h"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], [1, 2, 3], 4); return x
d = prep(d); v = prep(v)
print(f"2 倍以上ある行(重なりあり){len(d)} 行 勝率 {d.w.mean():.0%} / ○ がそろった回 {len(v)} 回 勝率 {v.w.mean():.0%}")
print("列(L_ = 遅い入りの時点): 大きい側 回数・勝率 / 小さい側 回数・勝率 / 差 / 半年ごとの差の向き / ○ がそろった回での 大・小")
rows = []
for x in C:
    z = d[d[x].notna()]; m = z[x].median(); hi, lo = z[z[x] > m], z[z[x] <= m]
    if len(hi) < 20 or len(lo) < 20: continue
    sg = [np.sign(z[(z.h == k) & (z[x] > m)].w.mean() - z[(z.h == k) & (z[x] <= m)].w.mean()) for k in (1, 2, 3, 4)]
    df = hi.w.mean() - lo.w.mean(); same = int(sum(s == np.sign(df) for s in sg))
    vv = v[v[x].notna()]; vh, vl = vv[vv[x] > m], vv[vv[x] <= m]
    rows.append((abs(df), f"  {x:<22} 大 {len(hi):>3} {hi.w.mean():>4.0%} {hi.p.sum():>+6.0f} / 小 {len(lo):>3} {lo.w.mean():>4.0%} {lo.p.sum():>+6.0f} / 差 {df:>+5.0%} / 同じ向きの半年 {same}/4 / そろった回 大 {len(vh):>2} {vh.w.mean() if len(vh) else 0:>4.0%} 小 {len(vl):>2} {vl.w.mean() if len(vl) else 0:>4.0%}"))
for _, s in sorted(rows, reverse=True): print(s)
print("\n損切りの幅と分けて見る(R で割った列は、損切りが遠いほど小さくなるので、そのままでは「損切りが遠いと勝つ」の言い換えかもしれない)")
d["sb"] = pd.cut(d.stop_pips_A, [0, 40, 60, 90, 9999], labels=["<40", "40-60", "60-90", ">=90"])
for x, lab in (("L_d_pos", "日足の平均より向きの側へ離れている"), ("L_d_atr", "同じ物を日足の値幅で割った(損切りと無関係)"), ("L_stop_per_range24", "損切りが 24 時間の値幅に対して大きい"), ("L_pos_in_range24", "24 時間の幅の中で向きの側にいる")):
    m = d[x].median(); print(f"  {x}({lab})まん中 {m:.2f}")
    for s in ["<40", "40-60", "60-90", ">=90"]:
        z = d[d.sb == s]; hi, lo = z[z[x] > m], z[z[x] <= m]
        print(f"     損切り {s:<6} 大 {len(hi):>3} 回 {hi.w.mean() if len(hi) else 0:>4.0%} / 小 {len(lo):>3} 回 {lo.w.mean() if len(lo) else 0:>4.0%}")
d["t"] = pd.to_datetime(d.late_utc)
def non(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_A)
    return z.loc[k]
def ff(z): return f"{len(z):>3} 回 {z.w.sum():>3} 勝 {(~z.w).sum():>3} 敗 {z.w.mean() if len(z) else 0:>4.0%} {z.p.sum():>+6.0f}(半年 " + " ".join(f"{z[z.h==k].p.sum():+.0f}" for k in (1, 2, 3, 4)) + f")損切りのまん中 {z.stop_pips_A.median():.0f}"
print("\n日足の 20 日平均のどちら側で入ったか(重ならないように数える。合図ごとに最初に当てはまる N)")
for lab, m in (("平均より手前(買いなら平均より下)", d.L_d_atr <= 0), ("平均より向こう(買いなら平均より上)", d.L_d_atr > 0)):
    z = non(d[m].sort_values(["row", "N"]).groupby("row").head(1)); print(f"  {lab}: {ff(z)}")
    for s, mm in (("損切り 60 未満", z.stop_pips_A < 60), ("損切り 60 以上", z.stop_pips_A >= 60)): print(f"      {s}: {ff(z[mm])}")
print("\n後から見た組み合わせ(まん中で切っただけ。確かめではない):損切りが 24 時間の値幅の 0.43 倍より大きい(S)・日足の平均から値幅 1.23 個以内(D)")
S, D = d.L_stop_per_range24 > d.L_stop_per_range24.median(), d.L_d_atr <= d.L_d_atr.median(); out = []
for lab, m in (("S ○ D ○", S & D), ("S ○ D ×", S & ~D), ("S × D ○", ~S & D), ("S × D ×", ~S & ~D), ("S ○ だけ", S), ("D ○ だけ", D)):
    z = non(d[m].sort_values(["row", "N"]).groupby("row").head(1)); print(f"  {lab}: {ff(z)}")
    for s, mm in (("損切り 60 未満", z.stop_pips_A < 60), ("損切り 60 以上", z.stop_pips_A >= 60)): print(f"      {s}: {ff(z[mm])}")
    if lab in ("S ○ D ○", "S × D ×"): out.append(z.assign(g="a" if lab == "S ○ D ○" else "b"))
o = pd.concat(out); a = o[o.g == "a"]; b = o[o.g == "b"].sample(n=min(18, (o.g == "b").sum()), random_state=47)
pd.concat([a, b]).sample(frac=1, random_state=47)[["row", "N", "g"]].to_csv(B + "r47_rows.csv", index=False); print(f"r47_rows.csv: a {len(a)} + b {len(b)}")
print("\n1 回に賭ける金額を同じにした時(損切りまでを 1 と数える)、合図ごとに最初の N、重ならない数え方、損切りの幅ごと:")
f1 = d.sort_values(["row", "N"]).groupby("row").head(1)
for lo, hi in ((0, 40), (40, 60), (60, 90), (90, 9999)):
    z = non(f1[(f1.stop_pips_A >= lo) & (f1.stop_pips_A < hi)]); r = z.p / z.stop_pips_A; print(f"  損切り {lo}〜{hi}: {len(z)} 回 {z.w.sum()} 勝 {(~z.w).sum()} 敗 勝率 {z.w.mean():.0%} {z.p.sum():+.0f} pips 合計 {r.sum():+.1f} 倍(1 回あたり {r.mean():+.2f} 倍)")
