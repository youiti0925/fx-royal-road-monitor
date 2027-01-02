"""別ルート dride79(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
入り方・損切り・利確(2 倍)は dride72 のまま。降り方だけを列で並べる:
a = そのまま / e5 = 5 分後に 3 pips より逆なら降りる / be3 = 15 分後に +3 pips 未満なら、その後入った値段に触れた所で降りる /
be0 = 15 分後に負けている時だけ同じ / e5be3・e5be0 = 両方。
降りた回の絵 49 枚は AI 本人が全部開いて LOOKED_ALT.csv(dride79_look)に書いた後で数える。be3・be0 は 1 分足から別の計算でも確かめる。"""
import sys, glob, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride79_look")
T = B + "research_pdca/v9_maride/tables/"
r = pd.read_csv(T + "dride79_result.csv", comment="#")
s = pd.read_csv(T + "dride77_scenes.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride79_look"].copy()
L["name"] = L.picture.str.extract(r"(T\d\d)\.png")
d = r.merge(L[["name", "enter", "note"]], on="name", how="left")
print(f"場面 {len(r)}。降りた回の絵を開いた {int(d.enter.notna().sum())} 枚(be3 が付いて a が 15 分後も続いていた回 {int(d.enter.notna().sum())})")
def line(tt, x, c):
    n = len(x); w = (x[c] > 0).sum(); z = (x[c] == 0).sum(); l = (x[c] < 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {l} 敗 引き分け {z}  勝率 {w/n*100:.0f}%(引き分けを除くと {w/max(w+l,1)*100:.0f}%) {x[c].sum():+.0f} pips")
for c in ["a", "e5", "be3", "be0", "e5be3", "e5be0"]:
    line(f"{c:6s}", d, c + "_pips")
k = d[d.enter.notna()]
print("--- 絵 49 枚の中(be3 が付いた回)---")
print(" a の終わり方:", k.a_reason.value_counts().to_dict(), " be3 の終わり方:", k.be3_reason.value_counts().to_dict())
x = k[(k.be3_reason == "be") & (k.a_pips > 0)]; print(f" 降りて勝ちを捨てた: {len(x)} 回 捨てた pips {x.a_pips.sum():+.0f}")
x = k[(k.be3_reason == "be") & (k.a_pips < 0)]; print(f" 降りて負けを避けた: {len(x)} 回 避けた pips {-x.a_pips.sum():+.0f}")
x = k[k.be3_reason != "be"]; print(f" 入った値段へ戻らなかった: {len(x)} 回 {x.be3_pips.sum():+.0f} pips")
print(" 15 分後の進みで分ける(a の結果):")
for lo, hi in [(-99, -5), (-5, 0), (0, 3), (3, 99)]:
    x = d[(d.prog15_pips >= lo) & (d.prog15_pips < hi) & d.a_minutes.ge(15)]
    if len(x): line(f"  {lo}〜{hi} pips", x, "a_pips")
# --- 別の計算(1 分足から be3 / be0)---
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))])
m["t"] = pd.to_datetime(m.DateTime); m = m[m.t < "2024-02-01"].set_index("t").sort_index()
def sim(row, th):
    buy = row.side == "BUY"; p = "Bid" if buy else "Ask"; sg = 1 if buy else -1
    t0 = pd.Timestamp(row.in_utc); x = m.loc[t0: t0 + pd.Timedelta(days=10)]
    ip, st, tg = row.in_price, row.stop, row.t2; armed = False; above = None
    for i, (t, b) in enumerate(x.iterrows()):
        hi, lo, cl = b[p + "High"], b[p + "Low"], b[p + "Close"]
        if (lo <= st) if buy else (hi >= st): return round((st - ip) * sg * 100, 1)
        if armed and ((hi >= ip) if not above else (lo <= ip)): return 0.0
        if (hi >= tg) if buy else (lo <= tg): return round((tg - ip) * sg * 100, 1)
        if i == 14:
            pr = (cl - ip) * sg * 100
            if pr < th: armed = True; above = cl > ip
    return None
bad = 0
for th, c in [(3, "be3_pips"), (0, "be0_pips")]:
    for _, row in s.merge(r[["name", "in_utc", c]], on="in_utc").iterrows():
        v = sim(row, th)
        if v is None or abs(v - row[c]) > 0.15: bad += 1; print("  ずれ", row["name"], c, v, row[c])
print(f"別の計算との違い(be3・be0、{len(s)*2} 個): {bad}")
d.to_csv(T + "dride79_trades.csv", index=False)
