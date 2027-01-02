"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 16 回(損切りの後の入り直し)の絵 24 枚の結果を、作業役のコードを使わずに 1 分足から出す(AI 本人の点検。M615)。
先に LOOK_R16_BLIND_BY_DESIGNER.csv が 24 行ある事を確かめてから開く。利確=反対側 2σ/真ん中の線(入り直しの時の値で固定)。最長 6 時間。費用 0.5。同じ足なら損切りが先。
最初の入りの損(損切り幅+0.5)も横に出す。その後、入り直しがある全部の回も、前半(〜2022-11)・後半で、2 倍以上とそれ以外に分けて出す(絵 24 枚を見た後)。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R16_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 24 or set(k.enter) - {"yes", "no"} or k.seen.nunique() != 24: sys.exit("先に絵 24 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc).reset_index(drop=True)
T, H, L, C = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r16_reentry.csv", comment="#"); e = e[e.re_entry.notna()].copy()
def run(q, tp):
    sg = 1 if q.side == "buy" else -1; i = np.searchsorted(T, np.datetime64(pd.Timestamp(q.re_entry_utc))); j = np.searchsorted(T, np.datetime64(pd.Timestamp(q.re_entry_utc) + pd.Timedelta(hours=6)))
    if (tp - q.re_entry) * sg <= 0: return "bad", np.nan
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - q.re_stop) * sg <= 0: return "STOP", (q.re_stop - q.re_entry) * sg * 100 - .5
        if ((H[x] if sg == 1 else L[x]) - tp) * sg >= 0: return "TARGET", (tp - q.re_entry) * sg * 100 - .5
    return "time", (C[j - 1] - q.re_entry) * sg * 100 - .5
a = [run(q, q.re_target) for q in e.itertuples()]; b = [run(q, q.re_target_centre) for q in e.itertuples()]
e["w2s"] = [x[0] for x in a]; e["p2s"] = [round(x[1], 1) for x in a]; e["wmid"] = [x[0] for x in b]; e["pmid"] = [round(x[1], 1) for x in b]
e["first_loss"] = -(abs(e.entry - e.stop) * 100 + .5).round(1)
p = pd.read_csv(R + "research_pdca/bb_playbook/tables/r16_pics.csv", comment="#").merge(e, on="row"); p["enter"] = p.picture.map(k.set_index("picture").enter)
print(p[["picture", "tactic", "side", "enter", "env_r14", "re_stop_pips", "w2s", "p2s", "wmid", "pmid", "first_loss"]].to_string(index=False))
for v, g in p.groupby("enter"): print(f"{v}: {len(g)} 枚 | 2σ まで 勝 {(g.p2s>0).sum()} 負 {(g.p2s<=0).sum()} 計 {g.p2s.sum():+.1f} | 真ん中の線まで 勝 {(g.pmid>0).sum()} 負 {(g.pmid<=0).sum()} 計 {g.pmid.sum():+.1f}")
F = e.entry_utc < "2022-12-01"
for lab, z in (("2 倍以上", e.ok2x.astype(str).isin(["True", "○"])), ("全部", e.re_entry.notna())):
    for h, zz in (("前", z & F), ("後", z & ~F)):
        g = e[zz]; print(f"{lab} {h}: {len(g)} 回 | 2σ まで 勝 {(g.p2s>0).mean():.0%} 計 {g.p2s.sum():+.0f}(最初の損も入れて {(g.p2s+g.first_loss).sum():+.0f}) | 真ん中の線まで 勝 {(g.pmid>0).mean():.0%} 計 {g.pmid.sum():+.0f}(同 {(g.pmid+g.first_loss).sum():+.0f})")
e.to_csv(R + "research_pdca/bb_playbook/tables/r16_check_by_designer.csv", index=False)
