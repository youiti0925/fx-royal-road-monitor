"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
足を上げた形(ma_h1.py の表。60 分足の 20 本・75 本平均の流れ、5 分足で入る。way=first/hl)の結果を、AI 本人が 1 分足から出す。先に絵 24 枚の答え(LOOKED_ALT.csv の h1_24)が要る。
買いは Ask で入って Bid で降りる、売りは逆(費用は値段の差に入っている)。同じ足なら損切りが先。入るのは entry_close_time の次の 1 分足から。
降り方:b=損切りか利確 b か時間切れ(72 時間)。a=閉じた 60 分足の終値が 20 本平均を逆へ越えたら降りる(1 回流れ側で閉じた後)。重ならない数え方も出す。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("h1_24")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
f60 = m.set_index(tc).BidClose.resample("60min", label="right", closed="left").last().dropna(); A60 = pd.Series(np.sign(f60 - f60.rolling(20).mean()).values, index=f60.index)
e = pd.read_csv(R + "research_pdca/v9_maride/tables/h1_entries.csv"); e["t"] = pd.to_datetime(e.entry_close_time)
def run(q, use_a):
    sg = 1 if q.side == "BUY" else -1; i = np.searchsorted(T, np.datetime64(q.t)); j = np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(hours=72))); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC); ok = False
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - q.stop) * sg <= 0: return (q.stop - q.entry) * sg * 100, (x - i) / 60
        if ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: return (q.target_b - q.entry) * sg * 100, (x - i) / 60
        ts = pd.Timestamp(T[x]) + pd.Timedelta(minutes=1)
        if use_a and ts.minute == 0 and ts in A60.index:
            a = A60[ts] * sg
            if a > 0: ok = True
            elif ok and a < 0: return (C[x] - q.entry) * sg * 100, (x - i) / 60
    return (C[j - 1] - q.entry) * sg * 100, (j - i) / 60
for n, a in (("b", 0), ("b_a", 1)):
    r = [run(q, a) for q in e.itertuples()]; e[n] = [x[0] for x in r]; e["hrs_" + n] = [x[1] for x in r]
p = pd.read_csv(R + "research_pdca/v9_maride/tables/h1_pics.csv", comment="#"); k = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); k = k[k["count"] == "h1_24"].set_index("panel").enter
d = e.loc[p.row.values].reset_index(drop=True); d["pic"] = p.picture.str[:3].values; d["enter"] = d.pic.map(k).values
print(d[["pic", "entry_close_time", "side", "way", "enter", "risk_pips", "gain_b_pips", "b", "hrs_b", "b_a"]].round(1).to_string(index=False))
for v, g in d.groupby("enter"): print(f"{v}: {len(g)} 枚 | b 勝 {(g.b>0).sum()} 負 {(g.b<=0).sum()} {g.b.sum():+.1f} | b_a {g.b_a.sum():+.1f}")
e["h"] = np.select([e.t < "2022-08-01", e.t < "2023-02-01", e.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); B = (e.ok2x_b == 1) & (e.dup == 0)
def show(lab, z):
    print(f"{lab}({int(z.sum())} 回)")
    for n in ("b", "b_a"):
        g0 = e[z]; print(f"  {n}: " + " | ".join(f"{h} {len(g)} 回 {(g[n]>0).mean():.0%} {g[n].sum():+.0f}" for h, g in g0.groupby("h")) + f" | 合計 {g0[n].sum():+.0f} 1 回 {g0[n].mean():+.2f} 勝率 {(g0[n]>0).mean():.0%}")
        zz = g0.sort_values("t"); free = pd.Timestamp("2000-01-01"); keep = []
        for q in zz.itertuples():
            if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, "hrs_" + n))
        zz = zz.loc[keep]; print(f"     重ならない: {len(zz)} 回 " + " | ".join(f"{h} {g[n].sum():+.0f}" for h, g in zz.groupby("h")) + f" | 合計 {zz[n].sum():+.0f} 勝率 {(zz[n]>0).mean():.0%}")
for w in ("first", "hl"):
    W = e.way == w; show(f"{w}:2 倍以上", W & B); show(f"{w}:2 倍以上・4 時間足も同じ向き", W & B & (e.same_4h == 1)); show(f"{w}:2 倍以上・日足も同じ向き", W & B & (e.same_daily == 1)); show(f"{w}:2 倍以上・4 時間足も日足も同じ", W & B & (e.same_4h == 1) & (e.same_daily == 1)); show(f"{w}:2 倍以上・戻りが 1〜2 回目", W & B & (e.nth_pull <= 2))
e.drop(columns="t").to_csv(R + "research_pdca/v9_maride/tables/h1_result.csv", index=False)
