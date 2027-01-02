"""ボリンジャー第 39 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
第 38 回で後から見つけた列「日足の平均(20 日)から、思った方へもう 1 日の値幅の何倍も離れている所で入ると負ける」を、
その列を探すのに使っていない別の回の集まり(第 28 回の細かい版の入り 。入り方・損切りは第 28 回のまま。結果は r28_check_by_designer.csv の res_s1 / res_s4)で確かめる。
境は第 38 回の 2 時間後のまん中 1.32 倍をそのまま使う(動かさない)。隣の 1.0・1.6 も並べる。日足は UTC の日付で切る(600 分未満の日は除く)。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
fs = sorted(glob.glob(R + "data/ohlc/fxcm_m1_old/USDJPY_m1_2021*.csv.gz")) + sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))
m = pd.concat([pd.read_csv(f, usecols=["DateTime", "BidHigh", "BidLow", "BidClose"]) for f in fs]); m["t"] = pd.to_datetime(m.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m = m[m.t < "2024-02-01"]
g = m.groupby(m.t.dt.floor("D")); D = pd.DataFrame({"h": g.BidHigh.max(), "l": g.BidLow.min(), "c": g.BidClose.last(), "n": g.size()}); D = D[D.n >= 600]
tr = np.maximum(D.h - D.l, np.maximum((D.h - D.c.shift()).abs(), (D.l - D.c.shift()).abs())); D["sma"] = D.c.rolling(20).mean(); D["atr"] = tr.rolling(14).mean()
D = D[["sma", "atr"]].shift(1).dropna()   # その日の朝に分かっている値(前の日まで)
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r28_check_by_designer.csv"); e["t"] = pd.to_datetime(e.entry_utc); e["day"] = e.t.dt.floor("D"); e = e.merge(D, left_on="day", right_index=True, how="left")
e["sg"] = np.where(e.side == "buy", 1, -1); e["d_atr"] = (e.entry - e.sma) * e.sg / e.atr; print(f"細かい版の入り {len(e)} 回(日足の値が無い {e.d_atr.isna().sum()} 回)。離れ方のまん中 {e.d_atr.median():.2f} 倍")
def f(a, c): r = a[c].dropna(); return f"{len(r):>3} 回 {(r>0).sum():>3} 勝 {(r<=0).sum():>3} 敗 {(r>0).mean():>4.0%} {r.sum():>+6.0f}" if len(r) else "  0 回"
for lab, c, ok in (("近い損切り(s1)・2 倍以上", "res_s1", "ok2x_b_s1"), ("遠い損切り(s4)・2 倍以上", "res_s4", "ok2x_b_s4"), ("近い損切り(s1)・全部", "res_s1", None), ("遠い損切り(s4)・全部", "res_s4", None)):
    z = e if ok is None else e[e[ok] == "○"]; print(f"\n{lab}:全部 {f(z, c)}")
    for th in (1.0, 1.32, 1.6):
        a, b = z[z.d_atr <= th], z[z.d_atr > th]
        print(f"  境 {th:.2f} 倍 | 近い {f(a, c)} | 遠い {f(b, c)} | 半年ごと 近い−遠いの勝率 " + " ".join(f"{(a[a.h==x][c]>0).mean()-(b[b.h==x][c]>0).mean():+.0%}" if len(a[a.h==x]) and len(b[b.h==x]) else "-" for x in HS))
