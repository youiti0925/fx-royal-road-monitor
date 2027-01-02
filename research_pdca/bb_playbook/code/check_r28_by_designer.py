"""ボリンジャー第 28 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
第 23・27 回の形を、足を全部 4 分の 1 にした細かい版。AI 本人が数える。先に LOOK_R28_BLIND_BY_DESIGNER.csv(絵 24 枚)が要る。
買いは Ask で入り Bid で降りる、売りは逆。費用 0.5。最長 2.5 日(10 日の 4 分の 1)。同じ足なら損切りが先。利確が損切りの 2 倍以上の回だけ。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; B = R + "research_pdca/bb_playbook/"
lk = pd.read_csv(B + "LOOK_R28_BLIND_BY_DESIGNER.csv", comment="#"); assert len(lk) == 24 and lk.note.nunique() == 24
d = pd.read_csv(B + "tables/r28_entries.csv", comment="#"); d["t"] = pd.to_datetime(d.entry_utc); d = d[d.t < "2024-02-01"].copy()
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BO, BH, BL, BC, AO, AH, AL, AC = m[tc].values, m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskOpen.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
def run(q, st):
    sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(q.t)); j = min(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(hours=60))), len(T)); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100 - 0.5, (T[x] - T[i]) / np.timedelta64(1, "h")
        if ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: return (q.target_b - q.entry) * sg * 100 - 0.5, (T[x] - T[i]) / np.timedelta64(1, "h")
    return (C[j - 1] - q.entry) * sg * 100 - 0.5, (T[j - 1] - T[i]) / np.timedelta64(1, "h")
ix = np.searchsorted(T, d.t.values); d["my_entry"] = np.where(d.side == "buy", AO[ix], BO[ix]); print(f"入る値段が 1 分足の始値(買い Ask・売り Bid)と 0.5 pips 以内: {((d.my_entry - d.entry).abs() < 0.0051).sum()} / {len(d)}")
for s in ("s1", "s4"):
    x = [run(q, getattr(q, s)) for q in d.itertuples()]; d[f"res_{s}"] = [a for a, _ in x]; d[f"hrs_{s}"] = [b for _, b in x]
def no(z, s):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for q in z.itertuples():
        if q.t >= free: k.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, f"hrs_{s}"))
    return z.loc[k]
def f(a, n): return (f"{len(a)} 回 {(a[n]>0).sum()} 勝 {(a[n]<=0).sum()} 敗 {(a[n]>0).mean():.0%} {a[n].sum():+.0f}(半年 " + " ".join(f"{a[a.h==x][n].sum():+.0f}" for x in HS) + ")") if len(a) else "0 回"
key = pd.read_csv(B + "tables/r28_key.csv"); p = lk.merge(key, on="micro").merge(d, on="row")
print("絵 24 枚(s4 が 2 倍以上の回から)"); [print(f"  追っている={v}: {len(a)} 枚 {(a.res_s4>0).sum()} 勝 {(a.res_s4<=0).sum()} 敗 {a.res_s4.sum():+.0f}") for v, a in p.groupby("chased")]
print(p.sort_values("micro")[["micro", "side", "chased", "move_60m", "pips_s4", "res_s4"]].round(0).to_string(index=False))
for s in ("s4", "s1"):
    n = f"res_{s}"; z = d[d[f"ok2x_b_{s}"] == "○"]
    print(f"\n損切り {s}(まん中 {z['pips_'+s].median():.0f} pips)全部: " + f(z, n)); print("  重ならない: " + f(no(z, s), n))
    for c in ("move_60m", "from_extreme_60m", "pos_in_range_60m", "move_15m", f"pips_{s}"):
        md = z[c].median(); a, b = z[z[c] > md], z[z[c] <= md]
        print(f"  {c} まん中 {md:.1f} | 大: " + f(a, n) + " | 小: " + f(b, n)); print(f"      重ならない | 大: " + f(no(a, s), n) + " | 小: " + f(no(b, s), n))
d.drop(columns="t").to_csv(B + "tables/r28_check_by_designer.csv", index=False)
