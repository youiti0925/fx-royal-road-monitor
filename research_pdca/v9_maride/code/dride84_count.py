"""別ルート dride84(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
前の回で分かった負けの原因(dride83):損切りを近くしたら、dride82 で勝っていた 12 回が負けになった。40 pips 以上の損切りは 3 勝 12 敗。
今回やる事:新しい形は作らない。dride83 の入り直し 91 回を、入った後まで描いた絵 91 枚で全部見て、負けを 1 回ずつ分ける(所有者 M681)。
絵は結果が見える絵。ここで言う事は全部「後から見た感想」。下の「もし〜なら」の列は、見た 91 回での記録で、成績ではない(次の回 dride85 で、結果を隠した絵を先に見てから数える)。"""
import sys, glob, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride84_look")
T = B + "research_pdca/v9_maride/tables/"
e = pd.read_csv(T + "dride83_trades.csv"); a = pd.read_csv(T + "dride84_after.csv", comment="#"); lk = pd.read_csv(T + "dride84_look.csv")
e = e.merge(a.drop(columns=["name", "src", "k", "side"]), on="no").merge(lk[["no", "z", "cat", "cat_text", "flags"]], on="no")
e["flags"] = e["flags"].fillna(""); assert len(e) == 91
fs = sorted(glob.glob(B + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))
m = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True); m["DateTime"] = pd.to_datetime(m["DateTime"]); m = m[m.DateTime < "2024-02-01"].sort_values("DateTime").reset_index(drop=True)
t = m.DateTime.values
def arr(side): return ((m.BidHigh.values, m.BidLow.values, m.BidClose.values, 1) if side == "BUY" else (m.AskHigh.values, m.AskLow.values, m.AskClose.values, -1))
# ---- 係の表を自分で確かめる(M615):入ってから 24 時間の、進んだ幅と逆へ行った幅 ----
bad = 0
for _, x in e.iterrows():
    hi, lo, cl, sg = arr(x.side); i0 = np.searchsorted(t, np.datetime64(pd.Timestamp(x.r_in_utc))); i1 = np.searchsorted(t, np.datetime64(pd.Timestamp(x.r_in_utc) + pd.Timedelta(hours=24)))
    f = (hi[i0:i1].max() - x.r_in_price) * 100 if sg == 1 else (x.r_in_price - lo[i0:i1].min()) * 100
    ad = (x.r_in_price - lo[i0:i1].min()) * 100 if sg == 1 else (hi[i0:i1].max() - x.r_in_price) * 100
    if abs(f - x.d24_fwd_pips) > 0.25 or abs(ad - x.d24_adv_pips) > 0.25: bad += 1
print(f"係の表(24 時間で進んだ幅・逆へ行った幅)を自分で数え直した。合わない: {bad} / 91")
def sim(side, t_in, px, stop, t2, be=None, days=10):
    hi, lo, cl, sg = arr(side); i0 = np.searchsorted(t, np.datetime64(pd.Timestamp(t_in))); end = np.datetime64(pd.Timestamp(t_in) + pd.Timedelta(days=days)); s = stop
    for i in range(i0, len(t)):
        if t[i] >= end: return round(sg * (cl[i - 1] - px) * 100, 1)
        if (lo[i] <= s) if sg == 1 else (hi[i] >= s): return round(sg * (s - px) * 100, 1)
        if (hi[i] >= t2) if sg == 1 else (lo[i] <= t2): return round(sg * (t2 - px) * 100, 1)
        if be is not None and s != px and ((hi[i] >= be) if sg == 1 else (lo[i] <= be)): s = px
    return round(sg * (cl[-1] - px) * 100, 1)
def line(tt, x, col="r_pips"):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[col] > 0).sum(); l = (x[col] < 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {l} 敗 勝率 {w / n * 100:.0f}% {x[col].sum():+.0f} pips")
print("=== dride83 の入り直し 91 回(見た絵 91 枚のうち 91 枚)==="); line("全部", e)
print("=== 負け 52 回を絵で分けた(後から見た感想)===")
for c in ["S", "M", "N", "T"]:
    x = e[e.cat == c]; print(f" {x.cat_text.iloc[0]}: {len(x)} 回 {x.r_pips.sum():+.0f} pips  {' '.join(x.z)}")
S = e[e.cat == "S"]
print(f" 「損切りが近すぎ」18 回のうち、dride82 の遠い損切りなら 24 時間切られなかった: {(S.d24_old_stop_hit == 'no').sum()} 回。24 時間のうちに利確の高さまで行った: {(S.d24_t2_hit == 'yes').sum()} 回")
print(f" 「損切りが近すぎ」で、損切りを何 pips 抜かれたか(24 時間で逆へ行った幅 − 損切り幅)まん中 {(S.d24_adv_pips - S.r_R_pips).median():.1f} 最小 {(S.d24_adv_pips - S.r_R_pips).min():.1f} 最大 {(S.d24_adv_pips - S.r_R_pips).max():.1f} pips")
print("=== 絵で付けた印ごと(1 回に複数の印あり)===")
for fl, nm in [("wall150", "150 円の手前(2023 年 10 月)"), ("wall", "何度も止められた天井・床のすぐ手前で入った"), ("big", "大きい足・指標の直後"), ("news", "発表の直前"), ("late", "急に動いた後の端で入った"), ("mid", "もみ合いの真ん中・端"), ("noise", "損切りが細かい上下の中"), ("reach1R", "損切り幅と同じだけ進んでから戻された")]:
    line(" " + nm, e[e["flags"].str.split().apply(lambda v: fl in v)])
line(" 印なし", e[e["flags"] == ""])
print("=== 損切りの幅ごと ===")
for lo_, hi_ in [(0, 8), (8, 20), (20, 40), (40, 999)]: line(f" {lo_}〜{hi_} pips", e[(e.r_R_pips >= lo_) & (e.r_R_pips < hi_)])
print("=== もし〜なら(同じ 91 回。見た絵から思い付いた事の記録。成績ではない)===")
for buf in [0, 3, 5, 10]:
    v = []
    for _, x in e.iterrows():
        sg = 1 if x.side == "BUY" else -1; st = x.r_stop - sg * buf / 100; R = abs(x.r_in_price - st); v.append(sim(x.side, x.r_in_utc, x.r_in_price, st, x.r_in_price + sg * 2 * R))
    e[f"buf{buf}"] = v; line(f" 損切りを {buf} pips 遠くに(利確は新しい幅の 2 倍)", e, f"buf{buf}")
v = []
for _, x in e.iterrows():
    sg = 1 if x.side == "BUY" else -1; v.append(sim(x.side, x.r_in_utc, x.r_in_price, x.r_stop, x.r_t2, be=x.r_in_price + sg * x.r_R_pips / 100))
e["be1"] = v; line(" 損切り幅と同じだけ進んだら、損切りを入った値段へ", e, "be1")
ok = e[(e.r_R_pips >= 8) & (e.r_R_pips < 40)]
for c in ["r_pips", "buf3", "buf5", "be1"]: line(f" 損切り 8〜40 pips の回だけ・{c}", ok, c)
line(" 損切り 8〜40 pips・印 wall150/big/news/late/mid なし・buf5", ok[~ok["flags"].str.contains("wall150|big|news|late|mid")], "buf5")
e.to_csv(T + "dride84_trades.csv", index=False)
