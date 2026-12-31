"""別ルート dride80(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride72 と同じ作りで、箱の長さだけ 4・8・12 本にした新しい場面(77 回の前後 6 時間は除く)75 回。
先に書いた予想(結果の一覧 dride79 の所):線から 10 pips 以上先で入った回は、5 pips 未満の回より勝率が高い。
入る前までの絵 72 枚は AI 本人が全部開き、「入る・入らない」を LOOKED_ALT.csv(dride80_blind)に書いて保存した後で、この結果を開いた。
a(損切りか 2 倍)は 1 分足から別の計算でも確かめる。"""
import sys, glob, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride80_blind")
T = B + "research_pdca/v9_maride/tables/"
r = pd.read_csv(T + "dride80_result.csv", comment="#"); s = pd.read_csv(T + "dride80_scenes.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride80_blind"].copy()
L["name"] = L.picture.str.extract(r"(V\d\d)\.png")
d = s.merge(r.drop(columns=["side", "in_utc"]), on="name").merge(L[["name", "enter", "note"]], on="name", how="left")
print(f"場面 {len(d)}。絵がある {int(d.drawn.sum())}。絵を開いて書いた {int(d.enter.notna().sum())}。見送り(損切り 3 pips 未満など){int((d.a_reason=='見送り').sum())}")
k = d[d.a_reason != "見送り"].copy()
def line(tt, x, c="a_pips"):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[c] > 0).sum(); l = (x[c] < 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {l} 敗 勝率 {w/n*100:.0f}% {x[c].sum():+.0f} pips(1 回 {x[c].mean():+.1f})")
line("全部 a(損切りか 2 倍)", k); line("全部 e5(5 分後 3 pips 逆なら降りる)", k, "e5_pips")
print(" a の終わり方:", k.a_reason.value_counts().to_dict())
print("--- 先に書いた予想:線からどれだけ先で入ったか(past_line_pips)---")
for lo, hi in [(-99, 0), (0, 5), (5, 10), (10, 999)]:
    x = k[(k.past_line_pips >= lo) & (k.past_line_pips < hi)]; line(f" {lo}〜{hi} pips a ", x); line(f" {lo}〜{hi} pips e5", x, "e5_pips")
x = k[k.past_line_pips < 5]; line(" まとめ 5 未満", x); x = k[k.past_line_pips >= 10]; line(" まとめ 10 以上", x)
print("--- 絵だけ見て先に書いた答え ---")
for e in ["yes", "no"]:
    x = k[k.enter == e]; line(f" {e} a ", x); line(f" {e} e5", x, "e5_pips")
line(" 絵なし", k[k.enter.isna()])
print("--- 損切りの幅 ---")
for lo, hi in [(0, 10), (10, 20), (20, 35), (35, 999)]:
    line(f" 損切り {lo}〜{hi} pips", k[(k.R_pips >= lo) & (k.R_pips < hi)])
print("--- 向き・箱の長さ・日足 ---")
for sd in ["BUY", "SELL"]: line(f" {sd}", k[k.side == sd])
for c in ["box4", "box8", "box12"]: line(f" {c}", k[k[c] == 1])
line(" 日足が新しい高値・安値の日(d_new_ext=1)", k[k.d_new_ext == 1]); line(" そうでない", k[k.d_new_ext == 0])
line(" 日足の助走が足りない(warmup_gap=1)", k[k.warmup_gap == 1])
print("--- 15 分後の進み ---")
for lo, hi in [(-999, -5), (-5, 0), (0, 5), (5, 999)]:
    line(f" 15 分後 {lo}〜{hi} pips", k[(k.prog15_pips >= lo) & (k.prog15_pips < hi)])
lost = k[k.a_pips < 0]
print(f"--- 負け {len(lost)} 回:一度でも損切り幅の 1 倍以上進んだ {int((lost.mfe_R>=1).sum())}、0.5 倍も進まなかった {int((lost.mfe_R<0.5).sum())}")
# --- 別の計算(1 分足)---
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m.DateTime); m = m[m.t < "2024-02-01"].set_index("t").sort_index()
bad = 0
for _, row in k.iterrows():
    buy = row.side == "BUY"; p = "Bid" if buy else "Ask"; sg = 1 if buy else -1
    t0 = pd.Timestamp(row.in_utc); x = m.loc[t0: t0 + pd.Timedelta(days=10)]; v = None
    for t, b in x.iterrows():
        hi, lo = b[p + "High"], b[p + "Low"]
        if (lo <= row.stop) if buy else (hi >= row.stop): v = (row.stop - row.in_price) * sg * 100; break
        if (hi >= row.t2) if buy else (lo <= row.t2): v = (row.t2 - row.in_price) * sg * 100; break
    if v is None: v = (x.iloc[-1][p + "Close"] - row.in_price) * sg * 100
    if abs(v - row.a_pips) > 0.15: bad += 1; print("  ずれ", row["name"], round(v, 1), row.a_pips, row.a_reason)
print(f"別の計算との違い(a、{len(k)} 回): {bad}")
d.to_csv(T + "dride80_trades.csv", index=False)
