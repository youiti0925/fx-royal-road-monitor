"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride23:「損切りを近くして、切られたら入った値段へ戻った所で入り直す」形(所有者の決まり 1・4)を、遠い損切り 1 回の形と並べる。
絵 27 枚(dride23、入り・近い損切り・入り直し・出口つき)を AI 本人が全部開いた後で数える。決まりは AI の仮定:
 近い損切り = 元の損切り C までの k 倍(k = 0.5, 0.33)。入り直しは最大 K 回目まで(K = 1, 2, 3, 5)。利確と期限は元のまま。
 金額をそろえた数え方:1 回入るごとに、その時の損切りまでを 1 と数える(近い損切りは枚数を増やせる)。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride23_27")
V = R + "research_pdca/v9_maride/tables/"
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t")
T = m1.t.values; BH, BL, BC, AH, AL, AC = (m1[c].values for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2)].copy()
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["t"] = pd.to_datetime(d.late_utc)
def sim(q, k, K):
    sg, e, sp = q.sg, q.late_price, k * q.stop_pips_C / 100; stop = e - sg * sp; tgt = e + sg * q.target_pips_C / 100
    i0 = np.searchsorted(T, np.datetime64(q.t)); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.time_utc) + pd.Timedelta(days=10)))
    hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC); res = []; inpos = True; n = 1
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]; fav = hi[i] if sg > 0 else lo[i]
        if not inpos:
            if (fav - e) * sg >= 0: inpos = True; n += 1
            else: continue
        if (worst - stop) * sg <= 0:
            res.append(-sp * 100); inpos = False; last = T[i]
            if n >= K: return res, last          # もう入り直さない:場面はここで終わり
            continue
        if (fav - tgt) * sg >= 0: res.append((tgt - e) * sg * 100); return res, T[i]
    if inpos: res.append((cl[i1 - 1] - e) * sg * 100); return res, T[i1 - 1]
    return res, T[i1 - 1]                        # 入り直しを待ったまま期限
def run(z, title):
    print(title)
    for k, K in ((1.0, 1), (0.5, 1), (0.5, 2), (0.5, 3), (0.5, 5), (0.33, 1), (0.33, 3), (0.33, 5)):
        rr = [sim(q, k, K) for q in z.itertuples()]
        zz = z.assign(p=[sum(x[0]) for x in rr], u=[sum(x[0]) / (k * s) for x, s in zip(rr, z.stop_pips_C)], na=[len(x[0]) for x in rr], o=[x[1] for x in rr]).sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); kk = []
        for i, q in zz.iterrows():
            if q.t >= free: kk.append(i); free = pd.Timestamp(q.o)
        n = zz.loc[kk]
        print(f"  損切り {k} 倍・最大 {K} 回: 全部 {len(zz):>3} 場面 得 {(zz.p > 0).sum():>3} 損 {(zz.p <= 0).sum():>3} {zz.p.sum():>+7.0f} pips | 重ならない {len(n):>3} 場面(入った回数 {n.na.sum():>3})得 {(n.p > 0).sum():>3} 損 {(n.p <= 0).sum():>3} 得の割合 {(n.p > 0).mean():>4.0%} {n.p.sum():>+7.0f} pips 金額をそろえて {n.u.sum():>+6.1f} 倍")
a = d.merge(pd.read_csv(V + "dride21_rows.csv")[["row", "N"]], on=["row", "N"]); assert len(a) == 27
at = pd.read_csv(V + "dride23_attempts.csv", comment="#").groupby(["row", "N"]).pips.sum(); mine = pd.Series([sum(sim(q, 0.5, 3)[0]) for q in a.itertuples()], index=pd.MultiIndex.from_frame(a[["row", "N"]]))
df = (mine - at.reindex(mine.index)).abs(); print(f"作業役の表との差(0.5 倍・3 回、場面ごと): 最大 {df.max():.1f} pips、0.1 より大きい場面 {(df > 0.1).sum()}")
run(a, "後から見て良かった組 27 回(絵 27 枚を見た)")
f8 = d[d.N.isin([8, 12])].sort_values(["row", "N"]).groupby("row").head(1)
run(f8, f"比べる相手:8・12 時間後の最初の 1 回、全部({len(f8)} 回。この回の絵は見ていない)")
run(f8[f8.stop_pips_C >= 40], "そのうち元の損切りが 40 pips 以上")
