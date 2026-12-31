"""別ルート dride46(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride45 の 128 回の「勝った時・負けた時の状況」(dride46_state.csv)と、絵 128 枚のうち 128 枚を開いて付けた負けの分け
(LOOK_DRIDE46_AFTER_BY_DESIGNER.csv。入った後まで見えている絵なので、後から見た感想)を並べる。実際の売り買いの差を引いた pips。"""
import sys, os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride44_blind"); pic_first.require("dride45_blind")
T = B + "research_pdca/v9_maride/tables/"; k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
L = pd.read_csv(T + "LOOK_DRIDE46_AFTER_BY_DESIGNER.csv", comment="#"); assert len(L) == 128 and L.note.nunique() == 128 and all(os.path.exists(B + p) for p in L.picture)
d = L.merge(pd.read_csv(T + "dride46_key.csv", comment="#"), on="name").merge(pd.read_csv(T + "dride46_state.csv", comment="#"), on=k); assert len(d) == 128
d["win"] = d.real_orig_pips > 0; assert ((d.kind == "W") == d.win).all()
ex = pd.read_csv(T + "dride44_exits.csv", comment="#"); d = d.merge(ex[k + ["stop_pips"]], on=k) if "stop_pips" in ex.columns else d
W, Lo = d[d.win], d[~d.win]; print(f"128 回。勝ち {len(W)}・負け {len(Lo)}。元の降り方で {d.real_orig_pips.sum():+.0f} pips")
print("負けの分け(絵で):", {a: int(b) for a, b in Lo.kind.value_counts().items()}, " pips:", {a: round(float(b)) for a, b in Lo.groupby("kind").real_orig_pips.sum().items()})
cols = ["h1_sma20_slope_pips", "h1_close_vs_sma20_pips", "h4_sma20_slope_pips", "d3_pos", "pre30_move_pips", "pre120_move_pips", "m5_atr14_pips", "stop_over_atr", "m1_last5_range_pips", "mfe_r_before_exit", "min_to_exit", "r_at_5", "r_at_15", "r_at_30"]
print("真ん中の値: 列 / 勝ち / 負け全部 / V(入る価値なし) / M(逃げる所) / T+B(タイミング)")
for c in cols: print(f"  {c}: {W[c].median():.2f} / {Lo[c].median():.2f} / {d[d.kind=='V'][c].median():.2f} / {d[d.kind=='M'][c].median():.2f} / {d[d.kind.isin(['T','B'])][c].median():.2f}")
def split(c, bins):
    print(c)
    for kk, g in d.groupby(pd.cut(d[c], bins), observed=True): print(f"  {kk}: {len(g)} 回 {g.win.sum()} 勝 {100*g.win.mean():.0f}% {g.real_orig_pips.sum():+.0f} pips / 分け {g.kind.value_counts().to_dict()}")
split("pre120_move_pips", [-999, -30, -15, 0, 15, 999]); split("pre30_move_pips", [-999, -10, -3, 3, 999]); split("h1_sma20_slope_pips", [-999, -15, -5, 5, 15, 999]); split("h4_sma20_slope_pips", [-999, -20, 0, 20, 999]); split("d3_pos", [-9, .15, .3, .5, 9]); split("stop_over_atr", [0, 3, 5, 8, 99]); split("hour_utc", [-1, 5, 11, 16, 24])
print("入った後の途中の位置(倍)と結果")
for c in ("r_at_15", "r_at_30"):
    x = d[d[c].notna()]
    for lab, g in (("プラス", x[x[c] > 0]), ("マイナス", x[x[c] <= 0])): print(f"  {c} {lab}: {len(g)} 回 {g.win.sum()} 勝 {100*g.win.mean():.0f}% {g.real_orig_pips.sum():+.0f} pips")
m = d[d.kind == "M"]; print(f"M 42 回: 一番良かった所の真ん中 {m.mfe_r_before_exit.median():.2f} 倍、そこまで {m.mfe_min.median():.0f} 分、負けまで {m.min_to_exit.median():.0f} 分。1 倍に届いた {int((m.reached_1r=='yes').sum())} 回")
v = d[d.kind == "V"]; print(f"V 37 回: 一番良かった所 {v.mfe_r_before_exit.median():.2f} 倍、負けまで {v.min_to_exit.median():.0f} 分。売り {int((v.side=='SELL').sum())}・買い {int((v.side=='BUY').sum())}")
print("売り買い:", {s: (len(g), int(g.win.sum()), round(float(g.real_orig_pips.sum()))) for s, g in d.groupby("side")})
