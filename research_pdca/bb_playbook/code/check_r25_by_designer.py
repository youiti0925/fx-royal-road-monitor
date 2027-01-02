"""実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
第 25 回:第 23 回の 39 回で「勢いが無ければ降りて、戻ったら入り直す」3 通り(r25_legs.csv、作業役)を AI 本人が数える。絵 12 枚(決まり A)は 12 枚とも見た。
作業役の値段は使わず、1 分足から取り直して照らす(合わなければ止まる)。費用は 1 回の出入りごとに 0.5。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; B = R + "research_pdca/bb_playbook/"
assert len(pd.read_csv(B + "LOOK_R23_BLIND_BY_DESIGNER.csv", comment="#")) == 39
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BC, AC = m[tc].values, m.BidClose.values, m.AskClose.values
g = pd.read_csv(B + "tables/r25_legs.csv", comment="#", parse_dates=["in_utc", "out_utc"]); p = pd.read_csv(B + "tables/r23_path.csv", comment="#")
def last_close(t, ask):  # t より前の最後の 1 分足の終値
    i = np.searchsorted(T, np.datetime64(t)) - 1; return (AC if ask else BC)[i]
bad = 0
for q in g.itertuples():
    buy = q.side == "buy"
    if q.leg_no > 1 and abs(last_close(q.in_utc, buy) - q.in_price) > 1e-6: bad += 1
    if q.out_reason == "rule" and abs(last_close(q.out_utc, not buy) - q.out_price) > 1e-6: bad += 1
print("値段が 1 分足と合わない行:", bad); assert bad == 0
g["pips"] = (g.out_price - g.in_price) * np.where(g.side == "buy", 1, -1) * 100 - .5
e = p.set_index("picture"); t0 = pd.to_datetime(e.entry_utc)
hf = pd.Series(np.select([t0 < "2022-08-01", t0 < "2023-02-01", t0 < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"), index=e.index)
base = g[g.rule == "A"].groupby("picture").first()  # 元の形の結果は check_r23 の表から
c = pd.read_csv(B + "tables/r23_check_by_designer.csv"); print("元の形(そのまま持つ): 第 23 回の記録 39 回 勝率 46% +2,355")
for r in ("A", "B", "C"):
    z = g[g.rule == r]; s = z.groupby("picture").pips.sum(); n = z.groupby("picture").size()
    print(f"決まり {r}: 出入り {len(z)} 回(勝ち {(z.pips>0).sum()}・負け {(z.pips<=0).sum()}、勝率 {(z.pips>0).mean():.0%})/ 39 回ごとの合計:勝ち {(s>0).sum()}・負け {(s<=0).sum()}(勝率 {(s>0).mean():.0%})" + " ".join(f" {s[hf[s.index] == h].sum():+.0f}" for h in ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")) + f" = {s.sum():+.0f} | 一番悪い 1 回 {s.min():+.0f}、出入りが 5 回以上 {int((n>=5).sum())} 回")
    print("    降りた理由: " + " ".join(f"{k} {len(a)} 回 {a.pips.sum():+.0f}" for k, a in z.groupby("out_reason")))
g.to_csv(B + "tables/r25_check_by_designer.csv", index=False)
