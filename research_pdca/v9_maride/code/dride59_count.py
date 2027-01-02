"""別ルート dride59(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
同じ 139 回(入りは dride57 と同じ)で、入ってすぐ逆へ来たら降りる形を並べる。降りる所を描いた絵 24 枚を開いてから数える。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride59_look")
T = B + "research_pdca/v9_maride/tables/"; K = ["row", "N", "side", "attempt", "in_utc"]
a = pd.read_csv(T + "dride59_exits.csv", comment="#"); s = pd.read_csv(T + "dride57_state.csv", comment="#")
assert len(a) == 139; a = a.merge(s[K + ["base_real_pips", "R_pips"]], on=K); assert len(a) == 139
assert (a.X0_pips - a.base_real_pips).abs().max() < 0.05
a["yr"] = a.in_utc.str[:4]
N = {"X0": "元のまま", "E30": "30 分内に半分逆で降りる", "E60": "60 分内に半分逆で降りる", "E120": "120 分内に半分逆で降りる", "F60": "60 分で半分進まなければ降りる", "E60R": "E60 + 越え直したら入り直す", "E60T": "60 分だけ損切りを半分の所に"}
for v, n in N.items():
    p = a[v + "_pips"]; w = (p > 0.5).sum(); z = (p.abs() <= 0.5).sum(); l = (p < -0.5).sum(); y = a.groupby("yr")[v + "_pips"].sum()
    print(f"{n}: 得 {w}・±0 {z}・損 {l}(得 {w/139*100:.0f}%){p.sum():+.0f} pips / 2022 {y['2022']:+.0f}・2023 {y['2023']:+.0f} / 倍で {(p/a.R_pips).sum():+.1f} / 一番大きい 5 回を抜くと {p.sum()-p.nlargest(5).sum():+.0f}")
w0 = a.X0_pips > 0
for v in ["E30", "E60", "E120", "F60", "E60T"]:
    ch = (a[v + "_pips"] - a.X0_pips).abs() > 0.05
    print(f"{v}: 元と変わった {ch.sum()} 回 / 元の勝ち {w0.sum()} 回のうち変わった {(ch & w0).sum()} 回で {(a[v+'_pips']-a.X0_pips)[ch & w0].sum():+.0f} / 元の負けで変わった {(ch & ~w0).sum()} 回で {(a[v+'_pips']-a.X0_pips)[ch & ~w0].sum():+.0f}")
r = a[a.E60R_n_re > 0] if "E60R_n_re" in a else a.iloc[:0]
print("E60R 入り直した", len(r), "回: 入り直しの分", f"{(r.E60R_pips - r.E60_pips).sum():+.0f}", "pips / 得", ((r.E60R_pips - r.E60_pips) > 0).sum())
