"""別ルート dride92(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
前の回で分かった負けの原因(dride90・91):戻りを待つ形は 319 回で −297 pips。2 回とも、抜けた先が 6 pips 以上の回と損切り幅 25 pips 以上の回が赤字で、抜けた先 6 pips 未満だけが黒字(100 回 +221)だった。
今回それを直すために変える所:形は同じまま、場面を「抜けた先 6 pips 未満・損切り幅 25 pips 未満」だけにして、見ていない新しい 111 回で黒字かを確かめる。
先に書いた予想(結果を開く前に台帳と引き継ぎに書いた):(1) 全体で黒字 (2) 4 時間足の流れに逆らって入る回(h4_with ○)の方が良い (3) 売りの方が買いより良い (4) 絵で「入る」× 箱の反対の端が利確より手前(far_edge_R < 2)は黒字。
似ている回:dride90・dride91(同じ形)。違いは場面だけ(絵にしていなかった残り 636 回のうち、浅い抜け 222 回から 1 つおきに 111 回)。
絵 111 枚(入る所まで。結果は描いていない)を AI 本人が全部開き、結果を開く前に「入る・入らない」を書いた(LOOKED_ALT.csv の dride92_blind。数える前にコミット 44bb400)。
数えるのは絵を開いた 111 回だけ。列は記録だけ。止める条件ではない。"""
import sys, glob, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride92_blind")
T = B + "research_pdca/v9_maride/tables/"
s = pd.read_csv(T + "dride92_pick.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride92_blind"].copy()
L["name"] = L.picture.str.extract(r"(Y\d\d\d)\.png"); s = s.merge(L[["name", "enter", "note"]], on="name", how="left")
assert len(s) == 111 and s.enter.notna().all() and len(L) == 111
fs = sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))
m = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True); m["DateTime"] = pd.to_datetime(m["DateTime"]); m = m[m.DateTime < "2024-02-01"].sort_values("DateTime").reset_index(drop=True)
t = m.DateTime.values
m5 = m.set_index("DateTime").resample("5min").agg({"BidLow": "min", "AskHigh": "max", "BidHigh": "max", "AskLow": "min", "BidClose": "last", "AskClose": "last"}).dropna()
def sim(side, t_in, px, stop, t2):
    i0 = np.searchsorted(t, np.datetime64(pd.Timestamp(t_in))); end = np.datetime64(pd.Timestamp(t_in) + pd.Timedelta(days=10))
    hi = m.BidHigh.values if side == "BUY" else m.AskHigh.values; lo = m.BidLow.values if side == "BUY" else m.AskLow.values
    cl = m.BidClose.values if side == "BUY" else m.AskClose.values; sg = 1 if side == "BUY" else -1; mfe = 0.0; mae = 0.0; mins = 0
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
# 入る値段・損切り・利確を自分で作り直して係の表と照らす
# 売り(上へ抜けた後)は Bid の終値で入る。買い(下へ抜けた後)は Ask の終値で入る。
# 損切り = 抜けの足の始まりから入る足までの、抜けた側の一番先(売り AskHigh・買い BidLow)から、入る足の開き(Ask−Bid)の分だけ外。
bad_in = bad_st = bad_t2 = bad_back = 0
for x in s.itertuples():
    b = m5.loc[pd.Timestamp(x.in_utc) - pd.Timedelta(minutes=5)]; px = b.BidClose if x.side == "SELL" else b.AskClose; sp = b.AskClose - b.BidClose
    if abs(px - x.in_price) > 0.0006: bad_in += 1
    w = m5.loc[pd.Timestamp(x.signal_utc) - pd.Timedelta(minutes=int(x.tf)):pd.Timestamp(x.in_utc) - pd.Timedelta(minutes=5)]   # signal_utc は抜けの足が閉じた時刻。足の始まりはその tf 分前(最初は閉じた時刻から数えて 70 回ずれた。数字は変わらない)
    ext = (w.AskHigh.max() + sp) if x.side == "SELL" else (w.BidLow.min() - sp)
    if abs(ext - x.stop) > 0.0006: bad_st += 1
    g = 1 if x.side == "BUY" else -1
    if abs((x.in_price + g * 2 * abs(x.in_price - x.stop)) - x.t2) > 0.0011: bad_t2 += 1
    inside = (b.BidClose < x.box_top) if x.side == "SELL" else (b.AskClose > x.box_bot)
    if not inside: bad_back += 1
print(f"係の表と自分の作り直し(111 回):入る値段が違う {bad_in}、損切りが違う {bad_st}、利確 2 倍が違う {bad_t2}、入る足の終値が箱の中へ戻っていない {bad_back}")
r = [sim(x.side, x.in_utc, x.in_price, x.stop, x.t2) for x in s.itertuples()]
s["reason"] = [a[0] for a in r]; s["pips"] = [a[1] for a in r]; s["mfe"] = [round(a[2], 1) for a in r]; s["mae"] = [round(a[3], 1) for a in r]; s["mins"] = [a[4] for a in r]
s["mfe_R"] = (s.mfe / s.R_pips).round(2)
s["loss_cat"] = np.where(s.pips >= 0, "", np.where(s.mfe_R < .5, "進まず", np.where(s.mfe_R < 1, "半分〜1倍", "1倍以上行って戻された")))
s["half"] = s.in_utc.str[:4] + np.where(s.in_utc.str[5:7].astype(int) <= 6, "前半", "後半")
s["hour"] = pd.to_datetime(s.in_utc).dt.hour; s["dow"] = pd.to_datetime(s.in_utc).dt.dayofweek
s["box"] = s.tf.astype(str) + "分x" + s.n_box.astype(str)
P = s[s.state == "置ける"].copy()
print(f"=== dride92:絵 111 枚(置ける {len(P)})。絵は 111 枚のうち 111 枚を、結果を開く前に開いた ===")
line(" 全部", P); print("    終わり方:", P.reason.value_counts().to_dict(), " 損切り幅のまん中", round(P.R_pips.median(), 1))
print("--- 予想の答え合わせ ---")
for en in ["yes", "no"]: line(f"  絵で {en}", P[P.enter == en])
line("  箱の反対の端が利確より手前(far_edge_R < 2)", P[P.far_edge_R < 2]); line("  箱の反対の端が利確より先(far_edge_R >= 2)", P[P.far_edge_R >= 2])
for en in ["yes", "no"]:
    for nm, y in [("far<2", P[P.far_edge_R < 2]), ("far>=2", P[P.far_edge_R >= 2])]: line(f"   絵で {en} × {nm}", y[y.enter == en])
print("--- 先に書いた予想 4 つ ---")
line("  (1) 全体(予想:黒字)", P)
line("  (2) 4 時間足の流れに逆らって入る h4_with ○(予想:こちらが良い)", P[P.h4_with == "○"]); line("      4 時間足の流れの向きに入る h4_with ×", P[P.h4_with == "×"])
line("  (3) 売り(予想:こちらが良い)", P[P.side == "SELL"]); line("      買い", P[P.side == "BUY"])
line("  (4) 絵で yes × far_edge_R < 2(予想:黒字)", P[(P.enter == "yes") & (P.far_edge_R < 2)])
line("  損切り幅 6 pips 未満", P[P.R_pips < 6]); line("  損切り幅 6 pips 以上", P[P.R_pips >= 6])
line("  入る時刻 21〜23 時(UTC)", P[P.hour >= 21]); line("  入る時刻 0〜20 時(UTC)", P[P.hour < 21])
print("--- 勝った時・負けた時の状況(記録だけの列)---")
for sd in ["BUY", "SELL"]: line(f"  {sd}", P[P.side == sd])
for bx, y in P.groupby("box"): line(f"  箱 {bx}", y)
for lo, hi in [(0, 6), (6, 10), (10, 15), (15, 25), (25, 99)]: line(f"  損切り幅 {lo}〜{hi}", P[(P.R_pips >= lo) & (P.R_pips < hi)])
for lo, hi in [(0, 3), (3, 6), (6, 12), (12, 999)]: line(f"  抜けた先 {lo}〜{hi} pips", P[(P.exc_pips >= lo) & (P.exc_pips < hi)])
for lo, hi in [(0, 2), (2, 4), (4, 9), (9, 99)]: line(f"  戻るまで 5 分足 {lo}〜{hi} 本", P[(P.bars_back >= lo) & (P.bars_back < hi)])
for c, nm in [("d1_with", "日足"), ("h4_with", "4 時間足"), ("h1_with", "60 分足")]:
    line(f"  抜けの向きが {nm} と同じ ○(入るのは逆らう向き)", P[P[c] == "○"]); line(f"  抜けの向きが {nm} と同じ ×(入るのは流れの向き)", P[P[c] != "○"])
P["n_against"] = (P.d1_with == "×").astype(int) + (P.h4_with == "×").astype(int) + (P.h1_with == "×").astype(int)
for k, y in P.groupby("n_against"): line(f"  入る向きが流れと同じ足の数 {k}/3", y)
for lo, hi, nm in [(0, 7, "0〜6 時"), (7, 12, "7〜11 時"), (12, 17, "12〜16 時"), (17, 24, "17〜23 時")]: line(f"  入った時刻 UTC {nm}", P[(P.hour >= lo) & (P.hour < hi)])
line("  週明け(日曜夜〜月曜 2 時 UTC まで)", P[(P.dow == 6) | ((P.dow == 0) & (P.hour < 2))])
line("  大台が利確より手前", P[P.round_pips < 2 * P.R_pips]); line("  大台が利確より先", P[P.round_pips >= 2 * P.R_pips])
for h, y in P.groupby("half"): line(f"  {h}", y)
ls = P[P.pips < 0]; w = P[P.pips > 0]
print("  負けの分け:", ls.loss_cat.value_counts().to_dict())
print(f"  勝ちが利確まで掛かった時間のまん中 {w.mins.median():.0f} 分、負けが損切りまで {ls.mins.median():.0f} 分")
print(f"  負けが入った向きに一番進んだ幅のまん中 {ls.mfe.median():.1f} pips(損切り幅の {ls.mfe_R.median():.2f} 倍)。勝ちが途中で逆に行った幅のまん中 {w.mae.median():.1f} pips")
for th in [0.5, 1.0, 1.5]: print(f"  損切り幅の {th} 倍まで進んだ回:{int((P.mfe_R >= th).sum())} / {len(P)}(うち最後は負け {int(((P.mfe_R >= th) & (P.pips < 0)).sum())})")
print("--- 絵で yes の回(1 回ずつ)---")
print(P[P.enter == "yes"][["name", "side", "in_utc", "box", "R_pips", "exc_pips", "bars_back", "far_edge_R", "reason", "pips", "mfe_R", "mins"]].to_string(index=False))
s.drop(columns=["note"]).to_csv(T + "dride92_trades.csv", index=False)
