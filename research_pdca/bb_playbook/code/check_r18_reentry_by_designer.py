"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 18 回の入り直し(流れに付いて行く入りが損切りに掛かった後、5 分足の終値が最初の入る値を越えたら入り直す)の結果を、作業役のコードを使わずに 1 分足から出す(AI 本人。M615)。
先に LOOK_R18_BLIND_BY_DESIGNER.csv が 24 行ある事を確かめる。利確 b(60 分足 24 本の高安)。最長 6 時間。費用 0.5。同じ足なら損切りが先。最初の損(損切り幅+0.5)も横に出す。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R18_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 24 or set(k.enter) - {"yes", "no"} or k.seen.nunique() != 24: sys.exit("先に絵 24 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r18_reentry.csv", comment="#"); e = e[e.re_entry.notna()].copy()
def run(q, tp):
    sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(pd.Timestamp(q.re_entry_utc))); j = np.searchsorted(T, np.datetime64(pd.Timestamp(q.re_entry_utc) + pd.Timedelta(hours=6)))
    if not (tp - q.re_entry) * sg > 0: return "bad", np.nan
    Hs, Ls, Cs = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((Ls[x] if sg == 1 else Hs[x]) - q.re_stop) * sg <= 0: return "STOP", (q.re_stop - q.re_entry) * sg * 100 - .5
        if ((Hs[x] if sg == 1 else Ls[x]) - tp) * sg >= 0: return "TARGET", (tp - q.re_entry) * sg * 100 - .5
    return "time", (Cs[j - 1] - q.re_entry) * sg * 100 - .5
a = [run(q, q.target_b) for q in e.itertuples()]; e["wb"] = [x[0] for x in a]; e["pb"] = [round(x[1], 1) for x in a]; e["first_loss"] = -(e.stop_pips + .5)
p = pd.read_csv(R + "research_pdca/bb_playbook/tables/r18_pics.csv", comment="#").merge(e, on="row"); p["enter"] = p.picture.map(k.set_index("picture").enter)
print(p[["picture", "side", "enter", "re_stop_pips", "re_pips_b", "still_trend", "mins_stop_to_reentry", "wb", "pb", "first_loss"]].to_string(index=False))
for v, g in p.groupby("enter"): print(f"{v}: {len(g)} 枚 | 勝 {(g.pb>0).sum()} 負 {(g.pb<=0).sum()} 入り直しだけ {g.pb.sum():+.1f} 最初の損も入れて {(g.pb+g.first_loss).sum():+.1f}")
F = e.entry_utc < "2022-12-01"; B = e.ok2x_b.astype(str).isin(["True", "○"])
for lab, z in (("2 倍以上", B), ("全部", e.re_entry.notna()), ("2 倍以上・損切りから 5 分より後", B & (e.mins_stop_to_reentry > 5))):
    print(lab + ": " + " | ".join(f"{h} {len(g)} 回 勝 {(g.pb>0).mean():.0%} 入り直しだけ {g.pb.sum():+.0f} 最初の損も入れて {(g.pb+g.first_loss).sum():+.0f}" for h, g in (("前", e[z & F]), ("後", e[z & ~F]))))
e.to_csv(R + "research_pdca/bb_playbook/tables/r18_reentry_check_by_designer.csv", index=False)
