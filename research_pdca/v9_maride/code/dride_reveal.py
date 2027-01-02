"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
流れは日足(20 日平均)、乗り降りは 60 分足の 20 本平均(ma_dride.py の表)。AI 本人が 1 分足から出す。先に絵 24 枚の答え(LOOKED_ALT.csv の dride_24)が要る。
買いは Ask で入って Bid で降りる、売りは逆。同じ足なら損切りが先。最長 10 日。損切り p1/p2/p3 × 利確 g1/g2。降り方 2 つ:hold=損切りか利確まで/ride=60 分足が 20 本平均の逆側で閉じたら降りる(損切り・利確が先なら、そちら)。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride_24")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(R + "research_pdca/v9_maride/tables/dride_entries.csv", comment="#"); e["t"] = pd.to_datetime(e.time_utc); e["off"] = pd.to_datetime(e.ride_off_time)
e["h"] = np.select([e.t < "2022-08-01", e.t < "2023-02-01", e.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def run(q, st, tg, ride):
    if not (st == st and tg == tg): return np.nan, np.nan
    sg = 1 if q.side == "BUY" else -1; i = np.searchsorted(T, np.datetime64(q.t)); end = q.t + pd.Timedelta(days=10)
    if ride and q.off == q.off: end = min(end, q.off)
    j = min(np.searchsorted(T, np.datetime64(end)), len(T)); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100, (T[x] - T[i]) / np.timedelta64(1, "h")
        if ((H[x] if sg == 1 else L[x]) - tg) * sg >= 0: return (tg - q.entry) * sg * 100, (T[x] - T[i]) / np.timedelta64(1, "h")
    return ((C[j - 1] - q.entry) * sg * 100, (T[j - 1] - T[i]) / np.timedelta64(1, "h")) if j > i else (0., 0.)
V = [(p, g, x) for g in ("g1", "g2") for p in ("p1", "p2", "p3") for x in ("hold", "ride")]
for p, g, x in V:
    r = [run(q, getattr(q, p), getattr(q, g), x == "ride") for q in e.itertuples()]; e[f"res_{p}_{g}_{x}"] = [a for a, _ in r]; e[f"hrs_{p}_{g}_{x}"] = [b for _, b in r]
pc = pd.read_csv(R + "research_pdca/v9_maride/tables/dride_pics.csv", comment="#"); k = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); k = k[k["count"] == "dride_24"].set_index("panel").enter
d = e.loc[pc.row.values].reset_index(drop=True); d["pic"] = pc.picture.str[:3].values; d["enter"] = d.pic.map(k).values
print(d[["pic", "side", "enter", "nth", "p1_pips", "g1_pips", "ok2x_p1_g1", "res_p1_g1_hold", "res_p1_g1_ride", "res_p1_g2_hold", "res_p2_g1_hold", "hrs_p1_g1_hold"]].round(0).to_string(index=False))
for v, g in d.groupby("enter"): print(f"{v}: {len(g)} 枚 | " + " | ".join(f"{n} 勝 {(g['res_'+n]>0).sum()} 負 {(g['res_'+n]<=0).sum()} {g['res_'+n].sum():+.0f}" for n in ("p1_g1_hold", "p1_g1_ride", "p2_g1_hold")))
def line(z, n):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); keep = []
    for q in z.itertuples():
        if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, n.replace("res", "hrs")))
    y = z.loc[keep]; f = lambda a: f"{len(a)} 回 勝率 {(a[n]>0).mean():.0%} " + " ".join(f"{b[n].sum():+.0f}" for _, b in a.groupby("h")) + f" = {a[n].sum():+.0f}"
    return f(z) + " | 重ならない " + f(y)
print("全部(利確がその損切りの 2 倍以上)")
for p, g, x in V:
    n = f"res_{p}_{g}_{x}"; z = e[(e[f"ok2x_{p}_{g}"] == 1) & e[n].notna()]; print(f"  {p}・{g}・{x}: " + line(z, n))
print("p1・g1・hold を ○× で分ける")
n = "res_p1_g1_hold"; z = e[(e.ok2x_p1_g1 == 1) & e[n].notna()].copy(); z["nth_le3"] = np.where(z.nth <= 3, "○", "×"); z["deep"] = np.where(z.pull_depth_pips >= z.pull_depth_pips.median(), "○", "×"); z["long_pull"] = np.where(z.pull_bars >= 5, "○", "×"); z["far_daily"] = np.where(z.daily_sma20_dist_pips.abs() >= 200, "○", "×")
for col in ("side", "above75", "nth_le3", "deep", "long_pull", "far_daily"):
    for v, a in z.groupby(col): print(f"  {col} {v}: {len(a)} 回 勝率 {(a[n]>0).mean():.0%} {a[n].sum():+.0f}(1 回 {a[n].mean():+.1f})")
e.drop(columns=["t", "off"]).to_csv(R + "research_pdca/v9_maride/tables/dride_result.csv", index=False)
