"""別ルート dride83(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
前の回で分かった負けの原因(dride82):入り直しの損切りが遠い(まん中 37・最大 146 pips)。70 pips 以上の 10 回は 3 勝 7 敗 −367 pips。所有者の決まり 1・2(損切りは近く、5 分足の端)に反する。
今回それを直すために変える所:入り直しの損切りを「入り直す足までの 5 分足 12 本の端」に替える(形 b)。切られたら同じ合図でまた入る、3 回まで(形 c)。
場面は dride82 と同じ 152 回(a が損切りで終わった 89 回に入り直しを試す)。a だけ / dride82 / 形 b / 形 c を並べる。
入り直す所までの絵 91 枚を、結果を開く前に AI 本人が全部見て「入る・入らない」を先に書いた(LOOKED_ALT.csv の dride83_blind、コミット 1b68fa7 が先)。"""
import sys, glob, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride83_blind")
T = B + "research_pdca/v9_maride/tables/"
sc = pd.read_csv(T + "dride83_scenes.csv", comment="#"); rs = pd.read_csv(T + "dride83_result.csv", comment="#")
key = pd.read_csv(T + "dride83_key.csv", comment="#")
r = sc.merge(rs, on=["name", "src", "k"], how="left").merge(key, on=["name", "src", "k"], how="left")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride83_blind"].copy()
L["no"] = L.picture.str.extract(r"([XY]\d\d)\.png"); r = r.merge(L[["no", "enter", "note"]], on="no", how="left")
d = pd.read_csv(T + "dride82_trades.csv")  # 152 回。a_pips、dride82 の tot_pips(AI 本人が dride82_count.py で作った表)
e = r[r.state == "入り直し"].copy()
assert e.enter.notna().all() and len(e) == 91, (len(e), e.enter.isna().sum())
# ---- 係の数字を、自分の別の計算で確かめる(M615)----
fs = sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))
m = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True); m["DateTime"] = pd.to_datetime(m["DateTime"]); m = m[m.DateTime < "2024-02-01"].sort_values("DateTime").reset_index(drop=True)
t = m.DateTime.values
def sim(side, t_in, px, stop, t2):
    i0 = np.searchsorted(t, np.datetime64(pd.Timestamp(t_in))); end = np.datetime64(pd.Timestamp(t_in) + pd.Timedelta(days=10))
    hi = m.BidHigh.values if side == "BUY" else m.AskHigh.values; lo = m.BidLow.values if side == "BUY" else m.AskLow.values
    cl = m.BidClose.values if side == "BUY" else m.AskClose.values; sg = 1 if side == "BUY" else -1
    for i in range(i0, len(t)):
        if t[i] >= end: return "time", round(sg * (cl[i - 1] - px) * 100, 1)
        if (lo[i] <= stop) if sg == 1 else (hi[i] >= stop): return "stop", round(sg * (stop - px) * 100, 1)
        if (hi[i] >= t2) if sg == 1 else (lo[i] <= t2): return "target", round(sg * (t2 - px) * 100, 1)
    return "data_end", round(sg * (cl[-1] - px) * 100, 1)
bad = []
for _, x in e.iterrows():
    rr, pp = sim(x.side, x.r_in_utc, x.r_in_price, x.r_stop, x.r_t2)
    if rr != x.r_reason or abs(pp - x.r_pips) > 0.25: bad.append((x["name"], x.k, x.r_reason, x.r_pips, rr, pp))
print(f"自分の別の計算で入り直し {len(e)} 回を数え直した。係の表と合わない: {len(bad)} {bad[:6]}")
# 損切りの置き方も自分で確かめる:入り直す足までの 5 分足 12 本の端
m5 = m.set_index("DateTime").resample("5min").agg({"BidLow": "min", "AskHigh": "max", "BidClose": "last", "AskClose": "last"}).dropna()
bs = 0
for _, x in e.iterrows():
    w = m5.loc[:pd.Timestamp(x.r_in_utc) - pd.Timedelta(minutes=5)].iloc[-12:]
    ext = w.BidLow.min() if x.side == "BUY" else w.AskHigh.max()
    sp = (w.AskClose.iloc[-1] - w.BidClose.iloc[-1])
    mine = ext - sp if x.side == "BUY" else ext + sp
    if abs(mine - x.r_stop) > 0.0031: bs += 1
print(f"損切りの値段を自分で作り直した(5 分足 12 本の端 ± 開き)。0.3 pips より大きく違う: {bs} / {len(e)}")
dup = e[e.duplicated(["side", "r_in_utc"], keep=False)]
print(f"入った時刻が同じ入り直し(2 つの場面で同じ売買を 2 度数えている): {len(dup)} 行 {sorted(dup.no.tolist())}")
def line(tt, x, col="r_pips"):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[col] > 0).sum(); l = (x[col] < 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {l} 敗 勝率 {w / n * 100:.0f}% {x[col].sum():+.0f} pips(1 回 {x[col].mean():+.1f})")
k1 = e[e.k == 1].groupby(["name", "src"]).r_pips.sum().rename("b_re"); kc = e.groupby(["name", "src"]).r_pips.sum().rename("c_re")
d = d.merge(k1, on=["name", "src"], how="left").merge(kc, on=["name", "src"], how="left")
d["b_pips"] = d.a_pips + d.b_re.fillna(0); d["c_pips"] = d.a_pips + d.c_re.fillna(0)
print("=== 同じ 152 場面で並べる(1 場面ずつの合計)===")
for nm, col in [("元の形 a だけ", "a_pips"), ("dride82(遠い損切りで 1 回入り直し)", "tot_pips"), ("形 b(近い損切りで 1 回入り直し)", "b_pips"), ("形 c(近い損切りで 3 回まで)", "c_pips")]:
    print(f" {nm}: {d[col].sum():+.0f} pips(dride72 の 77 場面 {d[d.src == 72][col].sum():+.0f}・dride80 の 75 場面 {d[d.src == 80][col].sum():+.0f})")
print("=== 売買 1 回ずつ(a の 152 回 + 入り直し)===")
A = pd.DataFrame({"p": d.a_pips})
for nm, x in [("a だけ", A.p), ("a + 形 b", pd.concat([A.p, e[e.k == 1].r_pips])), ("a + 形 c", pd.concat([A.p, e.r_pips]))]:
    print(f" {nm}: {len(x)} 回 {(x > 0).sum()} 勝 {(x < 0).sum()} 敗 勝率 {(x > 0).mean() * 100:.0f}% {x.sum():+.0f} pips")
print("=== 入り直しだけ ===")
for k in [1, 2, 3]:
    x = e[e.k == k]; line(f" {k} 回目", x); print("    終わり方:", x.r_reason.value_counts().to_dict(), " 損切り幅のまん中", round(x.r_R_pips.median(), 1))
line(" 全部", e)
o = pd.read_csv(T + "dride82_result.csv", comment="#"); o = o[o.r_reason.notna()]
c = e[e.k == 1].merge(o[["name", "src", "r_reason", "r_pips"]], on=["name", "src"], suffixes=("", "_82"))
print(f" 1 回目 60 回を dride82 と 1 回ずつ比べる:勝ち→勝ち {int(((c.r_pips > 0) & (c.r_pips_82 > 0)).sum())}、負け→負け {int(((c.r_pips < 0) & (c.r_pips_82 < 0)).sum())}、dride82 は勝ち→今回負け {int(((c.r_pips < 0) & (c.r_pips_82 > 0)).sum())}、dride82 は負け→今回勝ち {int(((c.r_pips > 0) & (c.r_pips_82 < 0)).sum())}")
x = c[(c.r_pips < 0) & (c.r_pips_82 > 0)]; print(f"   勝ち→負けになった {len(x)} 回:今回 {x.r_pips.sum():+.0f}、dride82 は {x.r_pips_82.sum():+.0f} pips。絵 {x.no.tolist()}")
e["mfe_R"] = e.r_mfe_pips / e.r_R_pips; ls = e[e.r_pips < 0]
print(f" 負け {len(ls)} 回:一度も 0.5 倍進まなかった {int((ls.mfe_R < .5).sum())}、0.5〜1 倍 {int(((ls.mfe_R >= .5) & (ls.mfe_R < 1)).sum())}、1 倍以上 {int((ls.mfe_R >= 1).sum())}")
print("--- 結果を開く前に絵で書いた答え(先に書いた予想:損切りがはっきりした山谷の裏にあり、幅がおよそ 40 pips まで)---")
for en in ["yes", "no"]:
    line(f" {en}", e[e.enter == en])
    for k in [1, 2, 3]: line(f"    {k} 回目", e[(e.enter == en) & (e.k == k)])
print("--- 損切りの幅 ---")
for lo, hi in [(0, 10), (10, 20), (20, 30), (30, 40), (40, 999)]: line(f" {lo}〜{hi} pips", e[(e.r_R_pips >= lo) & (e.r_R_pips < hi)])
print("--- 前の損切りから戻るまでの時間 ---")
for lo, hi in [(0, 30), (30, 120), (120, 480), (480, 9999)]: line(f" {lo}〜{hi} 分", e[(e.wait_minutes >= lo) & (e.wait_minutes < hi)])
print("--- 入った値段が a の入った値段から何 pips 先か(追いかけ)---")
for lo, hi in [(-99, 2), (2, 5), (5, 10), (10, 999)]: line(f" {lo}〜{hi} pips", e[(e.past_a_in_pips >= lo) & (e.past_a_in_pips < hi)])
print("--- 入る足の実体(入る向きへ)---")
for lo, hi in [(-99, 3), (3, 8), (8, 999)]: line(f" {lo}〜{hi} pips", e[(e.body5_pips >= lo) & (e.body5_pips < hi)])
print("--- 向き・半年 ---")
for sd in ["BUY", "SELL"]: line(f" {sd}", e[e.side == sd])
e["half"] = e.r_in_utc.str[:4] + np.where(e.r_in_utc.str[5:7].astype(int) <= 6, "前半", "後半")
for h, x in e.groupby("half"): line(f" {h}", x)
d["half"] = d.in_utc.str[:4] + np.where(d.in_utc.str[5:7].astype(int) <= 6, "前半", "後半")
print("--- 半年ごと(152 場面:a → dride82 → 形 b → 形 c)---")
for h, x in d.groupby("half"): print(f" {h}: {len(x)} 場面 a {x.a_pips.sum():+.0f} → {x.tot_pips.sum():+.0f} → {x.b_pips.sum():+.0f} → {x.c_pips.sum():+.0f} pips")
u = e.drop_duplicates(["side", "r_in_utc"]); line("重なりを 1 回にした入り直し", u)
e.to_csv(T + "dride83_trades.csv", index=False)
