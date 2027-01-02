"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride(流れは日足、乗り降りは 60 分足の 20 本平均)に、入る前に分かる列(dride2_cols.py)を足して ○× で比べる。AI 本人が数える。先に絵 24 枚の答え(LOOKED_ALT.csv の dride2_24)が要る。
結果は dride_reveal.py が 1 分足から出した表(dride_result.csv)と同じ行。損切り p4(6 時間の安値の外)だけ、ここで 1 分足から出す。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride2_24")
V = R + "research_pdca/v9_maride/tables/"
r = pd.read_csv(V + "dride_result.csv", comment="#"); c = pd.read_csv(V + "dride2_entries.csv", comment="#"); assert len(r) == len(c) == 578 and (r.time_utc == c.time_utc).all()
e = c.copy(); 
for n in r.columns:
    if n.startswith(("res_", "hrs_")): e[n] = r[n]
e["t"] = pd.to_datetime(e.time_utc); e["h"] = np.select([e.t < "2022-08-01", e.t < "2023-02-01", e.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
def run(q, st, tg):
    if not (st == st and tg == tg): return np.nan, np.nan
    sg = 1 if q.side == "BUY" else -1; i = np.searchsorted(T, np.datetime64(q.t)); j = min(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(days=10))), len(T)); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100, (T[x] - T[i]) / np.timedelta64(1, "h")
        if ((H[x] if sg == 1 else L[x]) - tg) * sg >= 0: return (tg - q.entry) * sg * 100, (T[x] - T[i]) / np.timedelta64(1, "h")
    return ((C[j - 1] - q.entry) * sg * 100, (T[j - 1] - T[i]) / np.timedelta64(1, "h")) if j > i else (0., 0.)
x = [run(q, q.p4, q.g1) for q in e.itertuples()]; e["res_p4_g1_hold"] = [a for a, _ in x]; e["hrs_p4_g1_hold"] = [b for _, b in x]
pc = pd.read_csv(V + "dride2_pics.csv", comment="#"); k = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); k = k[k["count"] == "dride2_24"].set_index("panel").enter
d = e.loc[pc.row.values].reset_index(drop=True); d["pic"] = pc.picture.str[:3].values; d["enter"] = d.pic.map(k).values
print(d[["pic", "side", "enter", "pull_bars", "pull_ret_pct", "p1_pips", "g1_pips", "res_p1_g1_hold", "res_p1_g1_ride", "res_p2_g1_hold", "hrs_p1_g1_hold"]].round(0).to_string(index=False))
for v, g in d.groupby("enter"): print(f"{v}: {len(g)} 枚 | " + " | ".join(f"{n} 勝 {(g['res_'+n]>0).sum()} 負 {(g['res_'+n]<=0).sum()} {g['res_'+n].sum():+.0f}" for n in ("p1_g1_hold", "p1_g1_ride", "p2_g1_hold")))
def line(z, n):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); keep = []
    for q in z.itertuples():
        if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, n.replace("res", "hrs")))
    y = z.loc[keep]; f = lambda a: f"{len(a)} 回 勝率 {(a[n]>0).mean():.0%} " + " ".join(f"{a[a.h == hh][n].sum():+.0f}" for hh in ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")) + f" = {a[n].sum():+.0f}"
    return f(z) + " | 重ならない " + f(y)
print("押しが 5 本以上の回(利確がその損切りの 2 倍以上)")
for p in ("p1", "p4", "p2", "p3"):
    for xx in ("hold", "ride"):
        n = f"res_{p}_g1_{xx}"
        if n not in e: continue
        z = e[(e.long_pull == 1) & (e[f"ok2x_{p}_g1"] == 1) & e[n].notna()]; print(f"  {p}・{xx}: " + line(z, n))
print("p1・hold(2 倍以上の 323 回)を、入る前に分かる列で分ける")
n = "res_p1_g1_hold"; z = e[(e.ok2x_p1_g1 == 1) & e[n].notna()].copy()
z["ret_bin"] = pd.cut(z.pull_ret_pct, [-1, 30, 50, 80, 1e9], labels=["〜30%", "30〜50%", "50〜80%", "80%〜"]); z["pull_bin"] = pd.cut(z.pull_bars, [0, 2, 4, 9, 19, 999], labels=["1〜2 本", "3〜4", "5〜9", "10〜19", "20〜"]); z["body_big"] = np.where(z.entry_bar_body_pct >= 60, "○", "×")
for col in ("pull_bin", "ret_bin", "touched75", "m5_hl", "body_big"):
    for v, a in z.groupby(col, observed=True): print(f"  {col} {v}: {len(a)} 回 勝率 {(a[n]>0).mean():.0%} {a[n].sum():+.0f}(1 回 {a[n].mean():+.1f})| 半年 " + " ".join(f"{a[a.h == hh][n].sum():+.0f}" for hh in ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")))
e.drop(columns="t").to_csv(V + "dride2_result.csv", index=False)
