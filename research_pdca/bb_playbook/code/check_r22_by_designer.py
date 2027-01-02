"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。資料に無い、AI の仮の形。
第 22 回:第 21 回の場面(日足の流れと同じ向き 290 回)で、損切りの置き場所 4 案(r22_stops.csv の s1〜s4)を比べる。AI 本人が 1 分足から出す。
先に LOOK_R22_BLIND_BY_DESIGNER.csv(絵 24 枚で選んだ損切り)が要る。買いは Ask で入り Bid で降りる、売りは逆。費用 0.5。最長 10 日。同じ足なら損切りが先。
利確がその損切りの 2 倍以上の回だけ。1 つ持っている間は入らない数え方。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R22_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 24 or set(k.pick) - {"s1", "s2", "s3", "s4"} or k.seen.nunique() != 24: sys.exit("先に絵 24 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r22_stops.csv", comment="#"); e["t"] = pd.to_datetime(e.entry_utc)
e["h"] = np.select([e.t < "2022-08-01", e.t < "2023-02-01", e.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def run(q, tg, st):
    sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(q.t)); j = np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(days=10))); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100 - .5, (x - i) / 60
        if ((H[x] if sg == 1 else L[x]) - tg) * sg >= 0: return (tg - q.entry) * sg * 100 - .5, (x - i) / 60
    return (C[j - 1] - q.entry) * sg * 100 - .5, (j - i) / 60
for s in ("s1", "s2", "s3", "s4"):
    for n in "bc":
        r = [run(q, getattr(q, "target_" + n), getattr(q, s)) for q in e.itertuples()]; e[f"res_{n}_{s}"] = [x[0] for x in r]; e[f"hrs_{n}_{s}"] = [x[1] for x in r]
p = pd.read_csv(R + "research_pdca/bb_playbook/tables/r22_pics.csv", comment="#").merge(e, on="row").merge(k, on="picture")
p["pick_c"] = [getattr(q, f"res_c_{q.pick}") for q in p.itertuples()]; p["pick_pips"] = [getattr(q, f"pips_{q.pick}") for q in p.itertuples()]
print(p[["picture", "side", "pick", "pick_pips", "res_c_s1", "res_c_s2", "res_c_s3", "res_c_s4", "pick_c"]].round(0).to_string(index=False))
print("24 枚(利確 c、重なりを見ない): " + " | ".join(f"{s} 勝 {(p['res_c_'+s]>0).sum()} 負 {(p['res_c_'+s]<=0).sum()} {p['res_c_'+s].sum():+.0f}" for s in ("s1", "s2", "s3", "s4")) + f" | 私が選んだ損切り 勝 {(p.pick_c>0).sum()} 負 {(p.pick_c<=0).sum()} {p.pick_c.sum():+.0f}(幅の真ん中 {p.pick_pips.median():.0f} pips)")
print("全部(重ならない数え方、利確がその損切りの 2 倍以上):")
for n in "bc":
    for s in ("s1", "s2", "s3", "s4"):
        z = e[e[f"ok2x_{n}_{s}"] == "○"].sort_values("t"); free = pd.Timestamp("2000-01-01"); keep = []
        for q in z.itertuples():
            if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, f"hrs_{n}_{s}"))
        z = z.loc[keep]; c = f"res_{n}_{s}"; cum = z[c].cumsum()
        print(f"  利確 {n}・{s}: {len(z)} 回 " + " | ".join(f"{h} {len(g)} 回 {(g[c]>0).mean():.0%} {g[c].sum():+.0f}" for h, g in z.groupby("h")) + f" | 合計 {z[c].sum():+.0f} 勝率 {(z[c]>0).mean():.0%} 1 回 {z[c].mean():+.1f} 損切りの真ん中 {z['pips_'+s].median():.0f} 続けて負けた最大 {(cum-cum.cummax()).min():.0f} 買い {z[c][z.side=='buy'].sum():+.0f} 売り {z[c][z.side=='sell'].sum():+.0f}")
e.drop(columns="t").to_csv(R + "research_pdca/bb_playbook/tables/r22_check_by_designer.csv", index=False)
