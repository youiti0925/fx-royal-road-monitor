"""別ルート dride88(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
前の回で分かった負けの原因(dride87):短い箱の a は 47 回 11 勝 36 敗。絵で「入らない」と書いた理由は、天井・大台のすぐ下、横ばいの中、箱へ戻った足、遠い損切り。
今回それを直すために変える所:その理由を ○× の列にして(止める条件にはしない)、dride87 の 47 回と、列作りに使っていない dride72・80 の a 152 回で、列ごとに勝ち負けを並べる。
似ている回:dride74・dride81(152 回を後から分けた)。違い:列の決め方を、別の場面(dride87)の絵から先に決めた。数字(R の 1 倍、30 pips、120 本、72 本)は AI の仮の決め方。
絵:dride87 は 78 枚(dride87_blind)、152 回は dride85 までに全部開いた(dride85_blind ほか)。新しい入り方は無い。a の結果は前に数えた物をそのまま使う。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride87_blind"); pic_first.require("dride85_blind")
T = B + "research_pdca/v9_maride/tables/"
c = pd.read_csv(T + "dride88_cols.csv", comment="#")
a87 = pd.read_csv(T + "dride87_trades_a.csv"); a87 = a87[a87.state == "置ける"][["name", "my_pips"]].rename(columns={"my_pips": "pips"})
a152 = pd.read_csv(T + "dride82_trades.csv")[["name", "a_pips"]].rename(columns={"a_pips": "pips"})
c = c.merge(pd.concat([a87, a152]), on="name", how="left"); assert c.pips.notna().all() and len(c) == 199, (len(c), c.pips.isna().sum())
c["grp"] = np.where(c.set == 87, "短い箱47", "長い箱152")
def line(tt, x):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x.pips > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n - w} 敗 勝率 {w / n * 100:.0f}% {x.pips.sum():+.0f} pips(1 回 {x.pips.mean():+.1f})")
for g, x in c.groupby("grp"):
    print(f"=== {g} ==="); line(" 全部", x)
    for col in ["c_back", "c_wide", "c_ceil", "c_new72", "c_round"]:
        line(f"  {col} ○", x[x[col] == "○"]); line(f"  {col} ×", x[x[col] != "○"])
    for lo, hi in [(-99, 0), (0, 0.3), (0.3, 0.6), (0.6, 99)]: line(f"  越えた幅÷損切り幅 {lo}〜{hi}", x[(x.past_over_R > lo) & (x.past_over_R <= hi)])
    for lo, hi in [(0, 10), (10, 20), (20, 30), (30, 40), (40, 999)]: line(f"  損切り幅 {lo}〜{hi}", x[(x.R_pips >= lo) & (x.R_pips < hi)])
    for lo, hi in [(-9, 0.5), (0.5, 0.8), (0.8, 1.0), (1.0, 9)]:
        p = np.where(x.side == "BUY", x.pos72, 1 - x.pos72); line(f"  72 本の幅の中の位置(進む向きの端=1){lo}〜{hi}", x[(p > lo) & (p <= hi)])
    n_bad = (x[["c_back", "c_wide", "c_ceil", "c_round"]] == "○").sum(axis=1)
    for k in [0, 1, 2, 3, 4]: line(f"  悪い印(back・wide・ceil・round)が {k} 個", x[n_bad == k])
    line("  悪い印 0 個 かつ 72 本の新しい端", x[(n_bad == 0) & (x.c_new72 == "○")])
c.to_csv(T + "dride88_counted.csv", index=False)

# ---- 入った後の絵 47 枚(dride88_look)。AI 本人が 1 枚ずつ開いて書いた「負けの分け」。結果が見える絵なので「後から見た感想」。
pic_first.require("dride88_look")
import csv, re
key = pd.read_csv(T + "dride88_key.csv", comment="#"); key["no"] = key["no"].astype(str).str.replace(r"^A?0*", "", regex=True).astype(int)
lk = [r for r in csv.DictReader(open(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv", encoding="utf-8", newline="")) if r["count"] == "dride88_look"]
L = pd.DataFrame([{"no": int(re.search(r"A(\d+)\.png", r["picture"]).group(1)), "look": r["enter"], "cat": re.search(r"\[負けの分け:(.+?)\]", r["note"]).group(1)} for r in lk])
L = L.merge(key[["no", "name"]], on="no").merge(c[c.set == 87], on="name"); assert len(L) == 47, len(L)
print("=== 短い箱47:入った後の絵で分けた(後から見た感想) ===")
for k, x in L.groupby("cat"): line(f"  {k}", x)
for k, x in L.groupby("look"): line(f"  後から見て入る={k}", x)
for k, x in L.groupby("side"): line(f"  {k}", x)
for col in ["c_back", "c_wide", "c_ceil", "c_new72", "c_round"]:
    print(f"  {col} ○ の分け:", dict(L[L[col] == "○"].cat.value_counts()))
L[["no", "name", "side", "in_utc", "R_pips", "pips", "look", "cat", "c_back", "c_wide", "c_ceil", "c_new72", "c_round", "past_over_R", "pos72"]].to_csv(T + "dride88_losscat.csv", index=False)

# ---- 絵で見えた「伸び切った先・落ち切った底で入る」を数字にした列(記録だけ。止める条件ではない。AI の仮の決め方)
# run72 = 入る値段が、前の 72 本(60 分足)の反対の端からどれだけ進んだ所か(pips)。
c["run72"] = np.where(c.side == "BUY", c.pos72 * c.rng72_pips, (1 - c.pos72) * c.rng72_pips)
for g, x in c.groupby("grp"):
    print(f"=== {g}:3 日でもう進んだ幅(run72)===")
    for lo, hi in [(0, 100), (100, 150), (150, 250), (250, 9999)]: line(f"  run72 {lo}〜{hi} pips", x[(x.run72 >= lo) & (x.run72 < hi)])
    for s in ["BUY", "SELL"]: line(f"  {s}", x[x.side == s])
    for lo, hi in [(0, 60), (60, 120), (120, 200), (200, 9999)]: line(f"  72 本の幅 {lo}〜{hi} pips", x[(x.rng72_pips >= lo) & (x.rng72_pips < hi)])
