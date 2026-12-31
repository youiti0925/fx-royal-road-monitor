"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride24:近い損切り(元の半分)で入り、切られたら「5 分足が入った値段の向こうで終わってから」入り直す形(所有者の決まり 1・4・29)。
絵 39 枚(まだ見ていなかった場面)を AI 本人が全部開いた後で数える。絵で見えた悪い所:入り直しの足が大きく跳ねた足だと、終値が遠く、損切りまでが 50〜167 pips になる(追いかけ)。
入り直しの決まり(AI の仮定):
 touch  = 値段が入った値段 e に触れたら e で入る(dride23)
 conf   = 5 分足の終値が e の向こうなら、その終値で入る。損切りは元の近い損切りの値段のまま(絵の形)
 confcap= conf と同じ。ただし終値が e から近い損切りの幅の半分より遠い足では入らない(追いかけない。次の足を待つ)
 confmv = 5 分足の終値で入り、損切りはその終値から近い損切りの幅だけ離す
金額をそろえた数え方:1 回入るごとに、その時の損切りまでを 1 と数える。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride24_39"); pic_first.require("dride23_27")
V = R + "research_pdca/v9_maride/tables/"
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t")
T = m1.t.values; MIN = m1.t.dt.minute.values; BH, BL, BC, AH, AL, AC = (m1[c].values for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2)].copy()
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["t"] = pd.to_datetime(d.late_utc)
def sim(q, mode, K, k=0.5):
    sg, e, sp = q.sg, q.late_price, k * q.stop_pips_C / 100; stop = e - sg * sp; tgt = e + sg * q.target_pips_C / 100
    i0 = np.searchsorted(T, np.datetime64(q.t)); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.time_utc) + pd.Timedelta(days=10)))
    hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC); res = []; inpos = True; n = 1; ent = e; arm = False
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]; fav = hi[i] if sg > 0 else lo[i]
        if not inpos:
            if mode == "touch":
                if (fav - e) * sg >= 0: inpos = True; n += 1; ent = e; stop = e - sg * sp
                else: continue
            else:
                if arm:                                   # 前の 5 分足が向こうで終わった:この足の始まりで入る
                    arm = False; inpos = True; n += 1; ent = c5; stop = (c5 - sg * sp) if mode == "confmv" else (e - sg * sp)
                else:
                    if MIN[i] % 5 == 4 and i > istop:      # 5 分足の最後の 1 分
                        c5 = cl[i]; far = (c5 - e) * sg
                        if far > 0 and (c5 - tgt) * sg < 0 and not (mode == "confcap" and far > 0.5 * sp): arm = True
                    continue
        if (worst - stop) * sg <= 0:
            res.append(((stop - ent) * sg * 100, abs(ent - stop) * 100)); inpos = False; istop = i
            if n >= K: return res, T[i]
            continue
        if (fav - tgt) * sg >= 0: res.append(((tgt - ent) * sg * 100, abs(ent - stop) * 100)); return res, T[i]
    if inpos: res.append(((cl[i1 - 1] - ent) * sg * 100, abs(ent - stop) * 100))
    return res, T[i1 - 1]
def far1(q):
    r, o = sim(q, "touch", 1, k=1.0); return r, o
def run(z, title):
    print(title)
    for lab, fn in [("遠い損切り 1 回", far1)] + [(f"近い・{m}・最大 {K} 回", (lambda q, m=m, K=K: sim(q, m, K))) for m in ("touch", "conf", "confcap", "confmv") for K in (2, 3)]:
        rr = [fn(q) for q in z.itertuples()]
        zz = z.assign(p=[sum(x[0] for x in r[0]) for r in rr], u=[sum(x[0] / x[1] for x in r[0]) for r in rr], na=[len(r[0]) for r in rr], o=[r[1] for r in rr], ms=[max(x[1] for x in r[0]) for r in rr]).sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); kk = []
        for i, q in zz.iterrows():
            if q.t >= free: kk.append(i); free = pd.Timestamp(q.o)
        n = zz.loc[kk]
        print(f"  {lab:<18}: 全部 {len(zz):>3} 場面 得 {(zz.p > 0).sum():>3} {zz.p.sum():>+6.0f} pips {zz.u.sum():>+6.1f} 倍 | 重ならない {len(n):>3} 場面(入った {n.na.sum():>3} 回)得 {(n.p > 0).sum():>3} 損 {(n.p <= 0).sum():>3} 得の割合 {(n.p > 0).mean():>4.0%} {n.p.sum():>+6.0f} pips 金額をそろえて {n.u.sum():>+6.1f} 倍 一番遠い損切り {n.ms.max():.0f}")
a = d.merge(pd.read_csv(V + "dride24_rows.csv"), on=["row", "N"]); assert len(a) == 39
at = pd.read_csv(V + "dride24_attempts.csv", comment="#").groupby(["row", "N"]).pips.sum(); mine = pd.Series([sum(x[0] for x in sim(q, "conf", 3)[0]) for q in a.itertuples()], index=pd.MultiIndex.from_frame(a[["row", "N"]]))
df = (mine - at.reindex(mine.index)).abs(); print(f"作業役の表との差(conf・3 回、場面ごと): 最大 {df.max():.1f} pips、1 より大きい場面 {(df > 1).sum()}")
run(a, "まだ見ていなかった 39 場面(8・12 時間後の最初、元の損切り 30 pips 以上、dride21 の 27 回を除く。絵 39 枚を見た)")
b = d.merge(pd.read_csv(V + "dride21_rows.csv")[["row", "N"]], on=["row", "N"]); run(b, "dride21 の 27 場面(絵は touch の形で見た)")
f8 = d[d.N.isin([8, 12])].sort_values(["row", "N"]).groupby("row").head(1)
run(f8[f8.stop_pips_C >= 30], "8・12 時間後の最初の 1 回、元の損切り 30 pips 以上の全部")
run(f8[f8.stop_pips_C < 30], "同じく 30 pips 未満(この形の絵は見ていない)")
