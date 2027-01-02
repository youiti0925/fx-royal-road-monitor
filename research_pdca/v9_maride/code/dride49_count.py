"""別ルート dride49(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
合図の後、思った方へ動いたのを確かめ(X 倍・30 分以内)、元の入る値段まで戻ってくるのを P 分待って入る形。戻らなければ入らない。
絵を見た 224 回。実際の売り買いの差を引いた pips。入る所の絵は、0.5 倍・60 分待ちで入る 63 回のうち 32 回を、結果を開く前に見て答えた。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride49_blind")
T = B + "research_pdca/v9_maride/tables/"; k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
d = pd.read_csv(T + "dride49_pullback.csv", comment="#"); assert len(d) == 1344
def line(n, x): print(f"  {n}: {len(x)} 回 {(x>0).sum()} 勝 {(x<=0).sum()} 敗 {100*(x>0).mean() if len(x) else 0:.0f}% {x.sum():+.0f} pips")
o = d[(d.X == 0.3) & (d.P == 30)]; print("224 回"); line("合図ですぐ入る(元)", o.real_orig_pips)
for (X, P), g in d.groupby(["X", "P"]):
    print(f"X={X} 倍で確かめ、{P} 分待つ:", g.status.value_counts().to_dict())
    e = g[g.status == "entered"]; line("入った全部", e.real_pips); line("うち 2 倍に足りる回", e[e.rr_ok == "yes"].real_pips); line("入った回の、元の結果", e.real_orig_pips)
    line("戻らなかった回の、元の結果", g[g.status == "no_fill"].real_orig_pips); line("戻る前に利確に届いた回の、元の結果", g[g.status == "target_before_fill"].real_orig_pips)
    print("   入った回の降り方:", e.reason.value_counts().to_dict(), " 戻るまでの分の真ん中", e.minutes_confirm_to_fill.median(), " 戻る前に行った倍の真ん中", round(e.max_favourable_r_before_fill.median(), 2))
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride49_blind"]; L["name"] = L.picture.str.extract(r"(W\d+)\.png")
m = L.merge(pd.read_csv(T + "dride49_key.csv", comment="#"), on="name").merge(d, on=k + ["X", "W", "P"]); assert len(m) == 32
print("絵を見て先に答えた 32 回(0.5 倍・60 分待ち)"); line("入ると答えた", m[m.enter == "yes"].real_pips); line("入らないと答えた", m[m.enter == "no"].real_pips)
