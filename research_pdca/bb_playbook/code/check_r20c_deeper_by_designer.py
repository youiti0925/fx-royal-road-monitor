"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。資料に無い、AI の仮の形。
第 20 回の続き:損切りの後で利確まで行った回が 304 回(損切り 1,147 回の 27%)あったので、同じ場面・同じ利確 b のまま、
A) 損切りだけ遠くする(幅の k 倍)、B) 入る値を深くする(元の損切りの値で待って入り、損切りはその先へ元の幅の c 倍)を比べる。
絵:土台の入り(第 17・18 回)は絵 24 枚+24 枚を見た。この B の入る所を描いた絵はまだ見ていない(数字は下調べ。良ければ絵を 24 枚見てから数え直す)。
買いは Bid、売りは Ask。費用 0.5。入ってから(B は元の入りから)最長 6 時間。同じ足なら損切りが先。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r20_after20.csv", comment="#")
t = pd.to_datetime(e.entry_utc); e["h"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def run(q, ent, st, wait):
    sg = 1 if q.side == "buy" else -1; t0 = pd.Timestamp(q.entry_utc); i = np.searchsorted(T, np.datetime64(t0)); j = np.searchsorted(T, np.datetime64(t0 + pd.Timedelta(hours=6)))
    H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC); inn = not wait
    for x in range(i, j):
        if not inn:
            if ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: return np.nan   # 入る前に利確の値まで行った:入れない
            if ((L[x] if sg == 1 else H[x]) - ent) * sg <= 0: inn = True
            else: continue
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - ent) * sg * 100 - .5
        if ((H[x] if sg == 1 else L[x]) - q.target_b) * sg >= 0: return (q.target_b - ent) * sg * 100 - .5
    return (C[j - 1] - ent) * sg * 100 - .5 if inn else np.nan
def show(lab, r):
    r = pd.Series(r); v = r.notna()
    print(f"{lab}: " + " | ".join(f"{h} {int(g.notna().sum())} 回 {(g>0).sum()/max(g.notna().sum(),1):.0%} {g.sum():+.0f}" for h, g in r.groupby(e.h.values)) + f" | 合計 {r.sum():+.0f}({int(v.sum())} 回、1 回 {r.mean():+.1f})")
sgn = np.where(e.side == "buy", 1, -1); w = (e.entry - e.stop).abs()
for k in (1, 1.5, 2, 3): show(f"A 損切り {k} 倍", [run(q, q.entry, q.entry - s * k * ww, False) for q, s, ww in zip(e.itertuples(), sgn, w)])
for c in (.5, 1, 1.5, 2): show(f"B 元の損切りの値で入る・損切りはその先 {c} 倍", [run(q, q.stop, q.stop - s * c * ww, True) for q, s, ww in zip(e.itertuples(), sgn, w)])
for d in (1, 2): show(f"B' 元の損切りの {d} 倍先で入る・損切りはその先 1 倍", [run(q, q.entry - s * (1 + d) * ww, q.entry - s * (2 + d) * ww, True) for q, s, ww in zip(e.itertuples(), sgn, w)])
