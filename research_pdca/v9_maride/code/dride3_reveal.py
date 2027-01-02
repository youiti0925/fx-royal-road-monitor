"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride3:1 回目の合図(S1)では入らず、平均線まで押し直して、1 回目の山を終値で越えた足で入る。AI 本人が数える。先に絵 24 枚の答え(LOOKED_ALT.csv の dride3_24)が要る。
買いは Ask で入り Bid で降りる(売りは逆)。同じ 1 分足なら損切りが先。最長 10 日。利確が損切りの 2 倍以上の回だけ数える。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride3_24")
V = R + "research_pdca/v9_maride/tables/"
e = pd.read_csv(V + "dride3_entries.csv", comment="#"); e = e[(e.status == "entered") & (e.unique == 1)].copy()
e["t"] = pd.to_datetime(e.entry_time_utc); e["h"] = np.select([e.t < "2022-08-01", e.t < "2023-02-01", e.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
def run(q, st, tg):
    if not (st == st and tg == tg): return np.nan, np.nan
    sg = 1 if q.side.upper() == "BUY" else -1; i = np.searchsorted(T, np.datetime64(q.t)); j = min(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(days=10))), len(T)); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100, (T[x] - T[i]) / np.timedelta64(1, "h")
        if ((H[x] if sg == 1 else L[x]) - tg) * sg >= 0: return (tg - q.entry) * sg * 100, (T[x] - T[i]) / np.timedelta64(1, "h")
    return ((C[j - 1] - q.entry) * sg * 100, (T[j - 1] - T[i]) / np.timedelta64(1, "h")) if j > i else (0., 0.)
for p in ("q1", "q2", "q3"):
    x = [run(q, getattr(q, p), q.g1) if q.g1_passed != 1 else (np.nan, np.nan) for q in e.itertuples()]; e[f"res_{p}"] = [a for a, _ in x]; e[f"hrs_{p}"] = [b for _, b in x]
HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def line(z, n):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); keep = []
    for q in z.itertuples():
        if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, n.replace("res", "hrs")))
    f = lambda a: f"{len(a)} 回 勝率 {(a[n]>0).mean():.0%} " + " ".join(f"{a[a.h == hh][n].sum():+.0f}" for hh in HS) + f" = {a[n].sum():+.0f}"
    return f(z) + " | 重ならない " + f(z.loc[keep])
pc = pd.read_csv(V + "dride3_pics.csv", comment="#"); full = pd.read_csv(V + "dride3_entries.csv", comment="#")
k = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); k = k[k["count"] == "dride3_24"].set_index("panel").enter
d = e[e.row.isin(full.iloc[pc.row.values].row.values if pc.row.max() < len(full) else pc.row.values)].copy()
mp = dict(zip(full.iloc[pc.row.values].row.values, pc.picture.str[:3])); d["pic"] = d.row.map(mp); d["enter"] = d.pic.map(k)
print(d.sort_values("pic")[["pic", "side", "enter", "q1_pips", "g1_pips", "res_q1", "hrs_q1", "res_q2", "res_q3"]].round(0).to_string(index=False))
for v, g in d.groupby("enter"): print(f"{v}: {len(g)} 枚 | " + " | ".join(f"{n} 勝 {(g['res_'+n]>0).sum()} 負 {(g['res_'+n]<=0).sum()} {g['res_'+n].sum():+.0f}" for n in ("q1", "q2", "q3")))
for p in ("q1", "q2", "q3"):
    z = e[(e[f"ok2x_{p}_g1"].astype(str).isin(["1", "1.0", "True", "○"])) & e[f"res_{p}"].notna()]
    print(f"{p}(損切りのまん中 {z[p+'_pips'].median():.0f} pips)全部: " + line(z, f"res_{p}")); print(f"   押しが長い回だけ: " + line(z[z.long_pull == 1], f"res_{p}"))
z = e[(e.ok2x_q1_g1.astype(str).isin(["1", "1.0", "True", "○"])) & e.res_q1.notna()].copy(); n = "res_q1"
z["wait"] = pd.cut(z.hours_from_s1, [0, 3, 8, 24, 99], labels=["〜3 時間", "4〜8", "9〜24", "25〜"]); z["stopw"] = pd.cut(z.q1_pips, [0, 25, 40, 60, 999], labels=["〜25 pips", "25〜40", "40〜60", "60〜"])
for col in ("wait", "stopw", "retest_held_above_PL", "entry_beyond_sma75", "long_pull"):
    for v, a in z.groupby(col, observed=True): print(f"  {col} {v}: {len(a)} 回 勝率 {(a[n]>0).mean():.0%} {a[n].sum():+.0f}(1 回 {a[n].mean():+.1f})| 半年 " + " ".join(f"{a[a.h == hh][n].sum():+.0f}" for hh in HS))
e.drop(columns="t").to_csv(V + "dride3_result.csv", index=False)
