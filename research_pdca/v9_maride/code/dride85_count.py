"""別ルート dride85(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
前の回で分かった負けの原因(dride83・dride84):入り直しの負け 52 回のうち 18 回は損切りが近すぎ(切られた後に進んだ)、13 回は入る価値がない場面(幅が広い・発表の直後)。
今回それを直すために変える所:損切りを 5 pips(p5)・10 pips(p10)遠くに置く。元の幅が 40 pips 以上の入り直しは見送る。入る合図は dride83 の形 c と同じ。
場面は同じ 152 回。a だけ / dride82 / dride83 形 b・c / p5 / p10 を並べる。5・10・40 は dride84 で見た絵から決めた数字なので、結果が良くても「見た期間での記録」。
入り直す所までの絵 90 枚を、結果を開く前に AI 本人が全部見て「入る・入らない」を先に書いた(LOOKED_ALT.csv の dride85_blind、コミット b245cbc が先)。"""
import sys, glob, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride85_blind")
T = B + "research_pdca/v9_maride/tables/"
sc = pd.read_csv(T + "dride85_scenes.csv", comment="#"); rs = pd.read_csv(T + "dride85_result.csv", comment="#"); key = pd.read_csv(T + "dride85_key.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride85_blind"].copy()
L["no"] = L.picture.str.extract(r"(P\d\d)\.png"); key = key.merge(L[["no", "enter", "note"]], on="no", how="left")
assert key.enter.notna().all() and len(key) == 90
s = sc[sc.state.isin(["入り直し", "見送り40"])].merge(key, on=["name", "src", "k", "form", "state"], how="left")
print(f"絵 90 枚と表の行:入り直し・見送りの行 {len(s)}、絵の番号が付いた行 {int(s.no.notna().sum())}、付かない行 {int(s.no.isna().sum())}")
# 1 つの行を p5・p10 の 2 つの売買に開く
rows = []
for _, x in s.iterrows():
    for f in (["p5", "p10"] if x.form == "both" else [x.form]):
        y = x.to_dict(); y["f"] = f; y["stop"] = x["stop_" + f]; y["R"] = x["R_" + f]; y["t2"] = x["t2_" + f]; rows.append(y)
e = pd.DataFrame(rows).merge(rs.rename(columns={"form": "f"}), on=["f", "name", "src", "k"], how="left")
fs = sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))
m = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True); m["DateTime"] = pd.to_datetime(m["DateTime"]); m = m[m.DateTime < "2024-02-01"].sort_values("DateTime").reset_index(drop=True)
t = m.DateTime.values
def sim(side, t_in, px, stop, t2):
    i0 = np.searchsorted(t, np.datetime64(pd.Timestamp(t_in))); end = np.datetime64(pd.Timestamp(t_in) + pd.Timedelta(days=10))
    hi = m.BidHigh.values if side == "BUY" else m.AskHigh.values; lo = m.BidLow.values if side == "BUY" else m.AskLow.values
    cl = m.BidClose.values if side == "BUY" else m.AskClose.values; sg = 1 if side == "BUY" else -1; mfe = 0.0
    for i in range(i0, len(t)):
        if t[i] >= end: return "time", round(sg * (cl[i - 1] - px) * 100, 1), mfe
        if (lo[i] <= stop) if sg == 1 else (hi[i] >= stop): return "stop", round(sg * (stop - px) * 100, 1), mfe
        if (hi[i] >= t2) if sg == 1 else (lo[i] <= t2): return "target", round(sg * (t2 - px) * 100, 1), mfe
        mfe = max(mfe, sg * ((hi[i] if sg == 1 else lo[i]) - px) * 100)
    return "data_end", round(sg * (cl[-1] - px) * 100, 1), mfe
# ---- 係の数字を、自分の別の計算で確かめる(M615)。見送りの行は「もし入っていたら」を自分で数える(記録の列)----
m5 = m.set_index("DateTime").resample("5min").agg({"BidLow": "min", "AskHigh": "max", "BidClose": "last", "AskClose": "last"}).dropna()
bad = []; bs = 0; my = []
for _, x in e.iterrows():
    rr, pp, mf = sim(x.side, x.r_in_utc, x.r_in_price, x.stop, x.t2); my.append((rr, pp, round(mf, 1)))
    if x.state == "入り直し" and (rr != x.r_reason or abs(pp - x.r_pips) > 0.25): bad.append((x["name"], x.k, x.f, x.r_reason, x.r_pips, rr, pp))
    w = m5.loc[:pd.Timestamp(x.r_in_utc) - pd.Timedelta(minutes=5)].iloc[-12:]
    ext = w.BidLow.min() if x.side == "BUY" else w.AskHigh.max(); sp = w.AskClose.iloc[-1] - w.BidClose.iloc[-1]; bf = 0.05 if x.f == "p5" else 0.10
    mine = ext - sp - bf if x.side == "BUY" else ext + sp + bf
    if abs(mine - x.stop) > 0.0031 or abs(abs(x.t2 - x.r_in_price) - 2 * abs(x.r_in_price - x.stop)) > 0.0021: bs += 1
e["my_reason"] = [a for a, _, _ in my]; e["my_pips"] = [b for _, b, _ in my]; e["my_mfe"] = [c for _, _, c in my]
E = e[e.state == "入り直し"].copy(); S = e[e.state == "見送り40"].copy()
print(f"自分の別の計算で入り直し {len(E)} 行(p5 {int((E.f == 'p5').sum())}・p10 {int((E.f == 'p10').sum())})を数え直した。係の表と合わない: {len(bad)} {bad[:6]}")
print(f"損切り(5 分足 12 本の端 ± 開き ± 5/10 pips)と利確(2 倍)を自分で作り直した。違う: {bs} / {len(e)}")
print(f"結果が空の入り直し: {int(E.r_pips.isna().sum())}")
def line(tt, x, col="my_pips"):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[col] > 0).sum(); l = (x[col] < 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {l} 敗 勝率 {w / n * 100:.0f}% {x[col].sum():+.0f} pips(1 回 {x[col].mean():+.1f})")
d = pd.read_csv(T + "dride82_trades.csv"); o = pd.read_csv(T + "dride83_trades.csv")
d = d.merge(o[o.k == 1].groupby(["name", "src"]).r_pips.sum().rename("b_re"), on=["name", "src"], how="left").merge(o.groupby(["name", "src"]).r_pips.sum().rename("c_re"), on=["name", "src"], how="left")
for f in ["p5", "p10"]: d = d.merge(E[E.f == f].groupby(["name", "src"]).my_pips.sum().rename(f + "_re"), on=["name", "src"], how="left")
for c in ["b", "c", "p5", "p10"]: d[c + "_pips"] = d.a_pips + d[c + "_re"].fillna(0)
print("=== 同じ 152 場面で並べる(1 場面ずつの合計)===")
for nm, col in [("元の形 a だけ", "a_pips"), ("dride82(遠い損切りで 1 回)", "tot_pips"), ("dride83 形 b(近い損切りで 1 回)", "b_pips"), ("dride83 形 c(近い損切りで 3 回まで)", "c_pips"), ("dride85 p5(5 pips 遠く・40 以上は見送り)", "p5_pips"), ("dride85 p10(10 pips 遠く・40 以上は見送り)", "p10_pips")]:
    print(f" {nm}: {d[col].sum():+.0f} pips(dride72 の 77 場面 {d[d.src == 72][col].sum():+.0f}・dride80 の 75 場面 {d[d.src == 80][col].sum():+.0f})")
print("=== 入り直しだけ ===")
line(" dride83 形 c(比べる元)", o, "r_pips")
for f in ["p5", "p10"]:
    x = E[E.f == f]; line(f" {f} 全部", x); print("    終わり方:", x.my_reason.value_counts().to_dict(), " 損切り幅のまん中", round(x.R.median(), 1), "最大", round(x.R.max(), 1))
    for k in [1, 2, 3]: line(f"    {k} 回目", x[x.k == k])
    line(f"    足した後の幅が 40 pips 以上(見送りをすり抜けた回)", x[x.R >= 40]); line(f"    足した後の幅が 40 pips 未満", x[x.R < 40])
    for lo, hi in [(0, 20), (20, 30), (30, 40), (40, 999)]: line(f"    幅 {lo}〜{hi}", x[(x.R >= lo) & (x.R < hi)])
    ls = x[x.my_pips < 0]; r_ = ls.my_mfe / ls.R
    print(f"    負け {len(ls)} 回:0.5 倍も進まなかった {int((r_ < .5).sum())}、0.5〜1 倍 {int(((r_ >= .5) & (r_ < 1)).sum())}、1 倍以上進んで戻された {int((r_ >= 1).sum())}")
    u = x.drop_duplicates(["side", "r_in_utc"]); line(f"    同じ時刻の重なりを 1 回にすると", u)
    print("   --- 結果を開く前に絵で書いた答え ---")
    for en in ["yes", "no"]: line(f"    絵で {en}", x[x.enter == en])
    for sd in ["BUY", "SELL"]: line(f"    {sd}", x[x.side == sd])
    x = x.assign(half=x.r_in_utc.str[:4] + np.where(x.r_in_utc.str[5:7].astype(int) <= 6, "前半", "後半"))
    for h, y in x.groupby("half"): line(f"    {h}", y)
print("=== 見送った行(もし入っていたら。記録だけ)===")
for f in ["p5", "p10"]: line(f" {f}", S[S.f == f])
print("=== 絵で「入る」と書いた回だけ入った時の 152 場面の合計(後から決めた分け方ではなく、先に書いた答え)===")
for f in ["p5", "p10"]:
    y = E[(E.f == f) & (E.enter == "yes")].groupby(["name", "src"]).my_pips.sum().rename("y"); z = d.merge(y, on=["name", "src"], how="left")
    print(f" {f}: a {z.a_pips.sum():+.0f} + 入る回 {z.y.fillna(0).sum():+.0f} = {(z.a_pips + z.y.fillna(0)).sum():+.0f} pips")
    print("   注意:入らなかった回の後の入り直し(2・3 回目)は、実際には形が変わる。ここは 1 回ずつの足し算")
d["half"] = d.in_utc.str[:4] + np.where(d.in_utc.str[5:7].astype(int) <= 6, "前半", "後半")
print("--- 半年ごと(152 場面:a → 形 c → p5 → p10)---")
for h, x in d.groupby("half"): print(f" {h}: {len(x)} 場面 a {x.a_pips.sum():+.0f} → {x.c_pips.sum():+.0f} → {x.p5_pips.sum():+.0f} → {x.p10_pips.sum():+.0f} pips")
e.to_csv(T + "dride85_trades.csv", index=False)
