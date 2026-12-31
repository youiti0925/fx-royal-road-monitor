"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
足を上げた形(h1)と同じ場面・同じ入る所で、損切りを 60 分足の山谷の外に置く 5 案(ma_h1_wide.py の w1〜w5)を比べる。AI 本人が 1 分足から出す。先に絵 24 枚の答え(LOOKED_ALT.csv の h1w_24)が要る。
買いは Ask で入って Bid で降りる、売りは逆。同じ足なら損切りが先。最長 72 時間。利確は tb(今までの)と tc(直近 120 時間の高値)。利確がその損切りの 2 倍以上の回だけ。重ならない数え方も出す。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("h1w_24")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(R + "research_pdca/v9_maride/tables/h1w_entries.csv", comment="#"); e["t"] = pd.to_datetime(e.entry_close_time)
e["h"] = np.select([e.t < "2022-08-01", e.t < "2023-02-01", e.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def run(q, st, tg):
    if not (st == st and tg == tg): return np.nan, np.nan
    sg = 1 if q.side == "BUY" else -1; i = np.searchsorted(T, np.datetime64(q.t)); j = np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(hours=72))); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100, (x - i) / 60
        if ((H[x] if sg == 1 else L[x]) - tg) * sg >= 0: return (tg - q.entry) * sg * 100, (x - i) / 60
    return (C[j - 1] - q.entry) * sg * 100, (j - i) / 60
for w in ("w1", "w2", "w3", "w4", "w5"):
    for g in ("tb", "tc"):
        r = [run(q, getattr(q, w), getattr(q, g)) for q in e.itertuples()]; e[f"res_{w}_{g}"] = [a for a, _ in r]; e[f"hrs_{w}_{g}"] = [b for _, b in r]
p = pd.read_csv(R + "research_pdca/v9_maride/tables/h1w_pics.csv", comment="#"); k = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); k = k[k["count"] == "h1w_24"].set_index("panel").enter
d = e.loc[p.row.values].reset_index(drop=True); d["pic"] = p.picture.str[:3].values; d["enter"] = d.pic.map(k).values
print(d[["pic", "side", "enter", "w1_pips", "w2_pips", "w3_pips", "w4_pips", "res_w1_tb", "res_w2_tb", "res_w3_tb", "res_w4_tb", "res_w5_tb", "res_w2_tc", "res_w4_tc"]].round(0).to_string(index=False))
for v, g in d.groupby("enter"): print(f"{v}: {len(g)} 枚 | " + " | ".join(f"{w} 勝 {(g['res_'+w+'_tb']>0).sum()} 負 {(g['res_'+w+'_tb']<=0).sum()} {g['res_'+w+'_tb'].sum():+.0f}" for w in ("w1", "w2", "w3", "w4")))
print("全部(利確がその損切りの 2 倍以上)")
for g in ("tb", "tc"):
    for w in ("w1", "w2", "w3", "w4", "w5"):
        n = f"res_{w}_{g}"; z = e[(e[f"ok2x_{w}_{g}"] == 1) & e[n].notna()].sort_values("t"); free = pd.Timestamp("2000-01-01"); keep = []
        for q in z.itertuples():
            if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, f"hrs_{w}_{g}"))
        y = z.loc[keep]
        print(f"  {g}・{w}: {len(z)} 回 勝率 {(z[n]>0).mean():.0%} " + " ".join(f"{a[n].sum():+.0f}" for _, a in z.groupby("h")) + f" = {z[n].sum():+.0f}(1 回 {z[n].mean():+.2f}、損切りの真ん中 {z[w+'_pips'].median():.0f})| 重ならない {len(y)} 回 勝率 {(y[n]>0).mean():.0%} " + " ".join(f"{a[n].sum():+.0f}" for _, a in y.groupby("h")) + f" = {y[n].sum():+.0f}")
e.drop(columns="t").to_csv(R + "research_pdca/v9_maride/tables/h1w_result.csv", index=False)
