"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 17 回(60 分足が 2σ に沿って動く向きへ付いて行く入り)の絵 24 枚の結果を、作業役のコードを使わずに 1 分足から出す(AI 本人の点検。M615)。
先に LOOK_R17_BLIND_BY_DESIGNER.csv が 24 行ある事を確かめてから開く。入る値・損切り・利確は表の値で固定。利確 a=60 分足 2σ、b=直近 24 本の高安、c=3σ。
買いはビッドの安値で損切り・ビッドの高値で利確、売りはアスクの高値で損切り・アスクの安値で利確。最長 6 時間。費用 0.5。同じ足なら損切りが先。
絵 24 枚の後、流れに付いて行く全部の回を、前半(〜2022-11)・後半で、2 倍以上とそれ以外に分けて出す。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R17_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 24 or set(k.enter) - {"yes", "no"} or k.seen.nunique() != 24: sys.exit("先に絵 24 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r17_entries.csv", comment="#")
def run(q, tp):
    sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(pd.Timestamp(q.entry_utc))); j = np.searchsorted(T, np.datetime64(pd.Timestamp(q.entry_utc) + pd.Timedelta(hours=6)))
    if not (tp - q.entry) * sg > 0: return "bad", np.nan
    Hs, Ls, Cs = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((Ls[x] if sg == 1 else Hs[x]) - q.stop) * sg <= 0: return "STOP", (q.stop - q.entry) * sg * 100 - .5
        if ((Hs[x] if sg == 1 else Ls[x]) - tp) * sg >= 0: return "TARGET", (tp - q.entry) * sg * 100 - .5
    return "time", (Cs[j - 1] - q.entry) * sg * 100 - .5
for n in "abc":
    a = [run(q, getattr(q, "target_" + n)) for q in e.itertuples()]; e["w" + n] = [x[0] for x in a]; e["p" + n] = [round(x[1], 1) for x in a]
p = pd.read_csv(R + "research_pdca/bb_playbook/tables/r17_pics.csv", comment="#").merge(e, on="row"); p["enter"] = p.picture.map(k.set_index("picture").enter)
print(p[["picture", "side", "enter", "entry_utc", "stop_pips", "pips_b", "walk_h1_close_1s", "depth_m5", "wa", "pa", "wb", "pb", "wc", "pc"]].to_string(index=False))
for v, g in p.groupby("enter"):
    print(f"{v}: {len(g)} 枚 | " + " | ".join(f"利確 {n}: 勝 {(g['p'+n]>0).sum()} 負 {(g['p'+n]<=0).sum()} 数えられない {g['p'+n].isna().sum()} 計 {g['p'+n].sum():+.1f}" for n in "abc"))
F = e.entry_utc < "2022-12-01"; W = e.with_trend.astype(str).isin(["True", "1", "○"])
for lab, z in (("付いて行く・b が 2 倍以上", W & e.ok2x_b.astype(str).isin(["True", "○"])), ("付いて行く・全部", W), ("流れなし・逆(比べる用)", ~W)):
    for h, zz in (("前", z & F), ("後", z & ~F)):
        g = e[zz]; print(f"{lab} {h}: {len(g)} 回 | " + " | ".join(f"{n}: 勝 {(g['p'+n]>0).mean():.0%} 計 {g['p'+n].sum():+.0f} 1回 {g['p'+n].mean():+.1f}" for n in "abc") + f" | 損切り幅の真ん中 {g.stop_pips.median():.1f}")
e.to_csv(R + "research_pdca/bb_playbook/tables/r17_check_by_designer.csv", index=False)
