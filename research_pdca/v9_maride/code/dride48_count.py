"""別ルート dride48(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
合図の後、思った方へ損切り幅の X 倍動いたのを 1 分足の終値で確かめてから入る形(W 分以内)を、合図ですぐ入る形と並べる。
絵を見た 224 回(128 + 96)。実際の売り買いの差を引いた pips。新しい入る所の絵は、X=0.3・W=15 で入る 48 回のうち 36 回を、結果を開く前に見て答えた。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride48_blind")
T = B + "research_pdca/v9_maride/tables/"; k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
d = pd.read_csv(T + "dride48_delayed.csv", comment="#"); assert len(d) == 896
def line(n, x): print(f"  {n}: {len(x)} 回 {(x>0).sum()} 勝 {(x<=0).sum()} 敗 {100*(x>0).mean() if len(x) else 0:.0f}% {x.sum():+.0f} pips")
o = d[(d.X == 0.3) & (d.W == 15)]; print("224 回"); line("合図ですぐ入る(元)", o.real_orig_pips)
for (X, W), g in d.groupby(["X", "W"]):
    print(f"X={X} 倍・{W} 分以内: 入る前に損切り {(g.status=='stopped_before_confirm').sum()}、確かめられず {(g.status=='no_confirm').sum()}、入る {(g.status=='entered').sum()}(うち 2 倍に足りる {((g.status=='entered')&(g.rr_ok=='yes')).sum()})")
    e = g[g.status == "entered"]; line("確かめて入った全部", e.real_pips); line("うち 2 倍に足りる回だけ", e[e.rr_ok == "yes"].real_pips); line("うち 2 倍に足りない回", e[e.rr_ok == "no"].real_pips)
    line("入る前に損切りだった回の、元の結果", g[g.status == "stopped_before_confirm"].real_orig_pips); line("確かめられなかった回の、元の結果", g[g.status == "no_confirm"].real_orig_pips); line("確かめて入った回の、元の結果", e.real_orig_pips)
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride48_blind"]; L["name"] = L.picture.str.extract(r"(V\d+)\.png")
m = L.merge(pd.read_csv(T + "dride48_key.csv", comment="#"), on="name").merge(d, on=k + ["X", "W"]); assert len(m) == 36
print("絵を見て先に答えた 36 回(X=0.3・15 分)"); line("入ると答えた", m[m.enter == "yes"].real_pips); line("入らないと答えた", m[m.enter == "no"].real_pips)
print("  降り方:", m.reason.value_counts().to_dict())
