"""別ルート dride50(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
合図の後、思った方へ動いたのを確かめて(X 倍・30 分以内)確かめた値段で入り、損切りを「合図から確かめまでの間の安値・高値 + 1 pip」へ近づける形(swing)。元の遠い損切りのまま(orig)と並べる。
絵を見た 224 回。実際の売り買いの差を引いた pips。入る所の絵は、0.3 倍・近い損切り・2 倍に足りる 119 回のうち 60 回を、結果を開く前に見て答えた。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride50_blind")
T = B + "research_pdca/v9_maride/tables/"; k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
d = pd.read_csv(T + "dride50_closer.csv", comment="#"); assert len(d) == 896
def line(n, x): print(f"  {n}: {len(x)} 回 {(x>0).sum()} 勝 {(x<=0).sum()} 敗 {100*(x>0).mean() if len(x) else 0:.0f}% {x.sum():+.0f} pips")
o = d[(d.X == 0.3) & (d.S == "orig")]; print("224 回"); line("合図ですぐ入る(元)", o.real_orig_pips)
for (X, S), g in d.groupby(["X", "S"]):
    e = g[g.status == "entered"]; print(f"X={X} 倍で確かめ、損切り {S}:", g.status.value_counts().to_dict()); line("入った全部", e.real_pips)
    r = e[e.rr_ok == "yes"]; line("うち 2 倍に足りる回", r.real_pips); line("その回の、元の形の結果", r.real_orig_pips)
    print("   2 倍に足りる回の降り方:", r.reason.value_counts().to_dict(), " 損切り pips の真ん中", r.new_stop_pips.median(), " 損切りの後に利確へ届いた", (r.after_stop_then_target == "yes").sum())
    for lab, mk in (("損切り 6 pips まで", r.new_stop_pips <= 6), ("6〜10", (r.new_stop_pips > 6) & (r.new_stop_pips <= 10)), ("10 より遠い", r.new_stop_pips > 10)): line("   " + lab, r[mk].real_pips)
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride50_blind"]; L["name"] = L.picture.str.extract(r"(Y\d+)\.png")
m = L.merge(pd.read_csv(T + "dride50_key.csv", comment="#")[["name"] + k + ["X", "W", "S"]], on="name").merge(d, on=k + ["X", "W", "S"]); assert len(m) == 60
print("絵を見て先に答えた 60 回(0.3 倍・近い損切り)"); line("入ると答えた", m[m.enter == "yes"].real_pips); line("入らないと答えた", m[m.enter == "no"].real_pips)
for s, g in m.groupby("side"): line("向き " + s + " 入る", g[g.enter == "yes"].real_pips); line("向き " + s + " 入らない", g[g.enter == "no"].real_pips)
print(m[["name", "side", "enter", "new_stop_pips", "reason", "real_pips", "after_stop_then_target"]].to_string(index=False))
