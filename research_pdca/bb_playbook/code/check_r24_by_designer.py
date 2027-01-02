"""実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
第 24 回(60 分足の切り上げ・切り下げを確かめてから入る)を AI 本人が 1 分足から数える。先に LOOK_R24_BLIND_BY_DESIGNER.csv(絵 14 枚の答え)が要る。
買いは Ask で入り Bid で降りる、売りは逆。費用 0.5。最長 10 日。同じ足なら損切りが先。損切り t1/t2/t3 × 利確 b/c。利確がその損切りの 2 倍以上の回だけ。重ならない数え方も出す。"""
import glob, os, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; B = R + "research_pdca/bb_playbook/"
k = pd.read_csv(B + "LOOK_R24_BLIND_BY_DESIGNER.csv", comment="#"); assert len(k) == 14 and k.seen.nunique() == 14
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(B + "tables/r24_entries.csv", comment="#"); e["t"] = pd.to_datetime(e.entry_utc)
e["h"] = np.select([e.t < "2022-08-01", e.t < "2023-02-01", e.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def run(q, st, tg):
    if not (st == st and tg == tg): return np.nan, np.nan
    sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(q.t)); j = min(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(days=10))), len(T)); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100 - .5, (T[x] - T[i]) / np.timedelta64(1, "h")
        if ((H[x] if sg == 1 else L[x]) - tg) * sg >= 0: return (tg - q.entry) * sg * 100 - .5, (T[x] - T[i]) / np.timedelta64(1, "h")
    return (C[j - 1] - q.entry) * sg * 100 - .5, 240.
for s in ("t1", "t2", "t3"):
    for g in ("b", "c"):
        r = [run(q, getattr(q, s), getattr(q, "target_" + g)) for q in e.itertuples()]; e[f"res_{g}_{s}"] = [a for a, _ in r]; e[f"hrs_{g}_{s}"] = [b for _, b in r]
p = pd.read_csv(B + "tables/r24_pics.csv", comment="#"); d = e.set_index("row").loc[p.row.values].reset_index(); d["pic"] = p.picture.values; d["enter"] = d.pic.map(k.set_index("picture").enter).values
print(d[["pic", "side", "enter", "pips_t1", "pips_t2", "res_b_t1", "res_b_t2", "res_b_t3", "hrs_b_t2", "above_h1mid"]].round(0).to_string(index=False))
for v, g in d.groupby("enter"): print(f"{v}: {len(g)} 枚 | " + " | ".join(f"{s} 勝 {(g['res_b_'+s]>0).sum()} 負 {(g['res_b_'+s]<=0).sum()} {g['res_b_'+s].sum():+.0f}" for s in ("t1", "t2", "t3")))
def line(z, n, s, g):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); keep = []
    for q in z.itertuples():
        if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, f"hrs_{g}_{s}"))
    y = z.loc[keep]; f = lambda a: f"{len(a)} 回 勝率 {(a[n]>0).mean():.0%} " + " ".join(f"{b[n].sum():+.0f}" for _, b in a.groupby("h")) + f" = {a[n].sum():+.0f}"
    return f(z) + f"(損切りの真ん中 {z['pips_'+s].median():.0f})| 重ならない " + f(y) if len(z) else "0 回"
print("全部(利確がその損切りの 2 倍以上)")
for g in ("b", "c"):
    for s in ("t1", "t2", "t3"):
        n = f"res_{g}_{s}"; z = e[(e[f"ok2x_{g}_{s}"] == "○") & e[n].notna()]; print(f"  {g}・{s}: " + line(z, n, s, g))
        for col in ("above_h1mid", "early_break", "with_trend", "outside_d_2s"):
            for v in ("○", "×"):
                zz = z[z[col] == v]
                if len(zz) >= 5: print(f"      {col} {v}: {len(zz)} 回 勝率 {(zz[n]>0).mean():.0%} {zz[n].sum():+.0f}")
print("2 倍の決まりなし(参考)"); 
for s in ("t1", "t2"): n = f"res_b_{s}"; z = e[e[n].notna()]; print(f"  b・{s}: " + line(z, n, s, "b"))
e.drop(columns="t").to_csv(B + "tables/r24_check_by_designer.csv", index=False)
