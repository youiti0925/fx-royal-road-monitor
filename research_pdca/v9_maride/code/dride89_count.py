"""別ルート dride89(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
前の回で分かった負けの原因(dride87・dride88):60 分足の短い箱(2・3 本)は 47 回 11 勝 36 敗。効いたのは箱の長さだけ(長い箱は 1 回 +6.0、短い箱は −12.1)。絵から作った「入らない」印は、別の場面では効かなかった。
今回それを直すために変える所:箱の足を 30 分・120 分に変え(本数 3・6・12)、152 回と重ならない場面で「箱が長いと良い」が本当かを見る。入り方・損切り・利確 2 倍の数字は dride72/80/85 のまま。
先に書いた予想:箱 6 本以上は黒字、3 本以下は赤字。
似ている回:dride87(同じ形で箱だけ変えた)。違い:箱の足が 30 分・120 分。
絵 145 枚(入る所まで。結果は描いていない)を AI 本人が全部開き、結果を開く前に「入る・入らない」を書いた(LOOKED_ALT.csv の dride89_blind、コミット 7b66343 が先)。
列は記録だけ。止める条件ではない。seen87=1 の 36 場面は前に近い場面を見ているので、見ていない場面とは別に出す。"""
import sys, glob, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride89_blind")
T = B + "research_pdca/v9_maride/tables/"
s = pd.read_csv(T + "dride89_scenes.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride89_blind"].copy()
L["name"] = L.picture.str.extract(r"(U\d\d\d)\.png"); s = s.merge(L[["name", "enter", "note"]], on="name", how="left")
assert len(s) == 145 and s.enter.notna().all() and len(L) == 145
fs = sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))
m = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True); m["DateTime"] = pd.to_datetime(m["DateTime"]); m = m[m.DateTime < "2024-02-01"].sort_values("DateTime").reset_index(drop=True)
t = m.DateTime.values
m5 = m.set_index("DateTime").resample("5min").agg({"BidLow": "min", "AskHigh": "max", "BidHigh": "max", "AskLow": "min", "BidClose": "last", "AskClose": "last"}).dropna()
def sim(side, t_in, px, stop, t2):
    i0 = np.searchsorted(t, np.datetime64(pd.Timestamp(t_in))); end = np.datetime64(pd.Timestamp(t_in) + pd.Timedelta(days=10))
    hi = m.BidHigh.values if side == "BUY" else m.AskHigh.values; lo = m.BidLow.values if side == "BUY" else m.AskLow.values
    cl = m.BidClose.values if side == "BUY" else m.AskClose.values; sg = 1 if side == "BUY" else -1; mfe = 0.0; mae = 0.0
    for i in range(i0, len(t)):
        mins = int((t[i] - t[i0]) / np.timedelta64(1, "m"))
        if t[i] >= end: return "time", round(sg * (cl[i - 1] - px) * 100, 1), mfe, mae, mins
        if (lo[i] <= stop) if sg == 1 else (hi[i] >= stop): return "stop", round(sg * (stop - px) * 100, 1), mfe, mae, mins
        if (hi[i] >= t2) if sg == 1 else (lo[i] <= t2): return "target", round(sg * (t2 - px) * 100, 1), mfe, mae, mins
        mfe = max(mfe, sg * ((hi[i] if sg == 1 else lo[i]) - px) * 100); mae = max(mae, -sg * ((lo[i] if sg == 1 else hi[i]) - px) * 100)
    return "data_end", round(sg * (cl[-1] - px) * 100, 1), mfe, mae, mins
def line(tt, x, col="pips"):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[col] > 0).sum(); l = (x[col] < 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {l} 敗 勝率 {w / n * 100:.0f}% {x[col].sum():+.0f} pips(1 回 {x[col].mean():+.1f})")
sg = np.where(s.side == "BUY", 1, -1)
s["t2"] = (s.in_price + sg * 2 * (s.in_price - s.stop).abs()).round(3)
# 入る値段と損切りを自分で作り直して係の表と照らす
bad_in = 0; bad_st = 0   # 買いは Ask の終値で入り、売りは Bid の終値で入る。損切りは、合図より前の 5 分足 12 本の端から、開き(Ask−Bid)の分だけ外。
for x in s.itertuples():
    b = m5.loc[pd.Timestamp(x.in_utc) - pd.Timedelta(minutes=5)]; px = b.AskClose if x.side == "BUY" else b.BidClose; sp = b.AskClose - b.BidClose
    if abs(px - x.in_price) > 0.0006: bad_in += 1
    w = m5.loc[:pd.Timestamp(x.signal_utc) - pd.Timedelta(minutes=5)].iloc[-12:]; ext = (w.BidLow.min() - sp) if x.side == "BUY" else (w.AskHigh.max() + sp)
    if abs(ext - x.stop) > 0.0006: bad_st += 1
print(f"係の表と自分の作り直し:入る値段が違う {bad_in} / 145、損切り(5 分足 12 本の端 ± 開き)が違う {bad_st} / 145")
r = [sim(x.side, x.in_utc, x.in_price, x.stop, x.t2) for x in s.itertuples()]
s["reason"] = [a[0] for a in r]; s["pips"] = [a[1] for a in r]; s["mfe"] = [round(a[2], 1) for a in r]; s["mae"] = [round(a[3], 1) for a in r]; s["mins"] = [a[4] for a in r]
s["mfe_R"] = (s.mfe / s.R_pips).round(2)
s["loss_cat"] = np.where(s.pips >= 0, "", np.where(s.mfe_R < .5, "進まず", np.where(s.mfe_R < 1, "半分〜1倍", "1倍以上行って戻された")))
# 記録だけの列:次の大台が、入る値段と利確の間にあるか / 損切り幅より近いか
nxt = np.where(s.side == "BUY", np.ceil(s.in_price), np.floor(s.in_price)); s["round_pips"] = ((nxt - s.in_price).abs() * 100).round(1)
s["round_before_t2"] = np.where(s.round_pips < 2 * s.R_pips, "○", "×"); s["round_in_1R"] = np.where(s.round_pips < s.R_pips, "○", "×")
s["half"] = s.in_utc.str[:4] + np.where(s.in_utc.str[5:7].astype(int) <= 6, "前半", "後半")
s["box_h"] = s.tf * s.n_box / 60
s["fset"] = s.fired.astype(str)
P = s[s.state == "置ける"].copy(); N = P[P.seen87 != 1]; S8 = P[P.seen87 == 1]
print(f"=== dride89:絵 145 枚(置ける {len(P)}・見送り {len(s) - len(P)})。絵は 145 枚のうち 145 枚を先に開いた ===")
line(" 全部(置ける回)", P); print("    終わり方:", P.reason.value_counts().to_dict(), " 損切り幅のまん中", round(P.R_pips.median(), 1))
line(" 見ていない場面(seen87 でない)", N); line(" 前に近い場面を見た(seen87=1)", S8)
for nm, x in [("全部", P), ("見ていない場面", N)]:
    print(f"--- {nm} ---")
    for en in ["yes", "no"]: line(f"  絵で {en}", x[x.enter == en])
    print("  予想の答え合わせ(箱の本数は、出た物のうち一番長い箱):")
    line("   箱 6 本以上", x[x.n_box >= 6]); line("   箱 3 本", x[x.n_box <= 3])
    for (tf, nb), y in x.groupby(["tf", "n_box"]): line(f"   {tf} 分足 {nb} 本(箱の長さ {tf * nb / 60:.1f} 時間)", y)
    for lo, hi in [(0, 2), (2, 4), (4, 7), (7, 99)]: line(f"   箱の長さ {lo}〜{hi} 時間", x[(x.box_h >= lo) & (x.box_h < hi)])
    for sd in ["BUY", "SELL"]: line(f"  {sd}", x[x.side == sd])
    for lo, hi in [(0, 10), (10, 20), (20, 30), (30, 40), (40, 999)]: line(f"  損切り幅 {lo}〜{hi}", x[(x.R_pips >= lo) & (x.R_pips < hi)])
    for lo, hi in [(-99, 0), (0, 5), (5, 15), (15, 999)]: line(f"  箱の端を越えた幅 {lo}〜{hi}", x[(x.past_pips > lo) & (x.past_pips <= hi)])
    line("  大台が利確より手前 ○", x[x.round_before_t2 == "○"]); line("  大台が利確より手前 ×", x[x.round_before_t2 != "○"])
    line("  大台が損切り幅より近い ○", x[x.round_in_1R == "○"]); line("  大台が損切り幅より近い ×", x[x.round_in_1R != "○"])
    line("  5 分足が 36 本そろっていない", x[x.bars5m < 36]); line("  近くに別の新しい場面あり(near_new)", x[x.near_new.notna()])
    for h, y in x.groupby("half"): line(f"  {h}", y)
    ls = x[x.pips < 0]; print("  負けの分け:", ls.loss_cat.value_counts().to_dict())
    w = x[x.pips > 0]; print(f"  勝ちが利確まで掛かった時間のまん中 {w.mins.median():.0f} 分、負けが損切りまで {ls.mins.median():.0f} 分")
print("--- 絵で yes の 20 回(1 回ずつ)---")
print(P[P.enter == "yes"][["name", "side", "in_utc", "tf", "n_box", "R_pips", "past_pips", "seen87", "reason", "pips", "mfe_R", "mins"]].to_string(index=False))
line(" 見送りの 2 回(もし入っていたら。記録だけ)", s[s.state != "置ける"])
# ---- 裏返しの記録(同じ時刻に反対向き。損切りは元の利確の幅 = 2R、利確は元の損切りの幅 = 1R)。
# 記録だけ。利確の方が損切りより近いので、所有者の決まり 33(2 倍)に合わない。入る形として出さない。絵は同じ 145 枚で、反対向きに入るかは絵で答えていない。
mr = []
for x in P.itertuples():
    b = m5.loc[pd.Timestamp(x.in_utc) - pd.Timedelta(minutes=5)]; o = "SELL" if x.side == "BUY" else "BUY"; g = 1 if o == "BUY" else -1
    px = b.AskClose if o == "BUY" else b.BidClose; R = x.R_pips / 100
    mr.append(sim(o, x.in_utc, px, px - g * 2 * R, px + g * R)[1])
P["mirror_pips"] = mr; s = s.merge(P[["name", "mirror_pips"]], on="name", how="left")
print("--- 裏返しの記録(決まり 33 に合わない。入る形ではない)---")
line(" 全部", P, "mirror_pips"); line(" 見ていない場面", P[P.seen87 != 1], "mirror_pips"); line(" 絵で yes(元の向き)", P[P.enter == "yes"], "mirror_pips")
for h, y in P.groupby("half"): line(f"  {h}", y, "mirror_pips")
ls = P[P.pips < 0]; print(f" 負け {len(ls)} 回が、抜けた向きに一番進んだ幅:まん中 {ls.mfe.median():.1f} pips(損切り幅の {ls.mfe_R.median():.2f} 倍)。10 pips 未満 {int((ls.mfe < 10).sum())} 回")
s.drop(columns=["note"]).to_csv(T + "dride89_trades.csv", index=False)
