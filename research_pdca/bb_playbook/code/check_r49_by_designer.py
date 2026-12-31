"""ボリンジャーの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
r49:○ がそろった形(r44 の 33 回)で、損切りを元(A)の半分にして、切られたら入り直す形(所有者の決まり 1・4・29)。
絵 33 枚を AI 本人が全部開いた後で数える(LOOK_R49_AFTER_BY_DESIGNER.csv。後から見た感想)。
入り直し(AI の仮定): touch=値段が入った値段に戻ったらそこで入る / conf=5 分足の終値が入った値段の向こうなら終値で入る(損切りの値段は同じ)/
 confcap=conf、ただし終値が入った値段から近い損切りの幅の半分より遠い足では入らない。買いは Ask で入り Bid で出る。1 回入るごとに 0.5 pips 引く。期限は合図から 10 日。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; B = R + "research_pdca/bb_playbook/tables/"
lk = pd.read_csv(B + "LOOK_R49_AFTER_BY_DESIGNER.csv"); assert len(lk) == 33 and lk.note.nunique() == 33
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t")
T = m1.t.values; MIN = m1.t.dt.minute.values; BH, BL, BC, AH, AL, AC = (m1[c].values for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
d = pd.concat([pd.read_csv(B + "r33_late.csv", comment="#"), pd.read_csv(B + "r35_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].copy()
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["t"] = pd.to_datetime(d.late_utc)
def sim(q, mode, K, k=0.5):
    sg, e, sp = q.sg, q.late_price, k * q.stop_pips_A / 100; stop = e - sg * sp; tgt = e + sg * q.target_pips_A / 100
    i0 = np.searchsorted(T, np.datetime64(q.t)); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10)))
    hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC); ecl = AC if sg > 0 else BC; res = []; inpos = True; n = 1; ent = e; arm = False
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]; fav = hi[i] if sg > 0 else lo[i]
        if not inpos:
            if mode == "touch":
                if (fav - e) * sg >= 0: inpos = True; n += 1; ent = e
                else: continue
            else:
                if arm: arm = False; inpos = True; n += 1; ent = c5
                else:
                    if MIN[i] % 5 == 4 and i > istop:
                        c5 = ecl[i]; far = (cl[i] - e) * sg
                        if far > 0 and (cl[i] - tgt) * sg < 0 and not (mode == "confcap" and far > 0.5 * sp): arm = True
                    continue
        if (worst - stop) * sg <= 0:
            res.append(((stop - ent) * sg * 100 - 0.5, abs(ent - stop) * 100)); inpos = False; istop = i
            if n >= K: return res, T[i]
            continue
        if (fav - tgt) * sg >= 0: res.append(((tgt - ent) * sg * 100 - 0.5, abs(ent - stop) * 100)); return res, T[i]
    if inpos: res.append(((cl[i1 - 1] - ent) * sg * 100 - 0.5, abs(ent - stop) * 100))
    return res, T[i1 - 1]
def run(z, title):
    print(title)
    for lab, fn in [("遠い損切り 1 回", lambda q: sim(q, "touch", 1, 1.0))] + [(f"近い・{m}・最大 {K} 回", (lambda q, m=m, K=K: sim(q, m, K))) for m in ("touch", "conf", "confcap") for K in (2, 3)]:
        rr = [fn(q) for q in z.itertuples()]
        zz = z.assign(p=[sum(x[0] for x in r[0]) for r in rr], u=[sum(x[0] / x[1] for x in r[0]) for r in rr], na=[len(r[0]) for r in rr], o=[r[1] for r in rr], ms=[max(x[1] for x in r[0]) for r in rr]).sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); kk = []
        for i, q in zz.iterrows():
            if q.t >= free: kk.append(i); free = pd.Timestamp(q.o)
        n = zz.loc[kk]
        print(f"  {lab:<18}: 全部 {len(zz):>3} 場面 得 {(zz.p > 0).sum():>3} {zz.p.sum():>+6.0f} pips {zz.u.sum():>+6.1f} 倍 | 重ならない {len(n):>3} 場面(入った {n.na.sum():>3} 回)得 {(n.p > 0).sum():>3} 損 {(n.p <= 0).sum():>3} 得の割合 {(n.p > 0).mean():>4.0%} {n.p.sum():>+6.0f} pips 金額をそろえて {n.u.sum():>+6.1f} 倍 一番遠い損切り {n.ms.max():.0f}")
a = d.merge(pd.read_csv(B + "r44_rows.csv")[["row", "N"]], on=["row", "N"]); assert len(a) == 33
at = pd.read_csv(B + "r49_attempts.csv", comment="#").groupby(["row", "N"]).pips.sum(); mine = pd.Series([sum(x[0] for x in sim(q, "touch", 3)[0]) for q in a.itertuples()], index=pd.MultiIndex.from_frame(a[["row", "N"]]))
df = (mine - at.reindex(mine.index)).abs(); print(f"作業役の表との差(touch・3 回、場面ごと): 最大 {df.max():.1f} pips、1 より大きい場面 {(df > 1).sum()}")
far = [sum(x[0] for x in sim(q, 'touch', 1, 1.0)[0]) for q in a.itertuples()]; tab = (a.out_price_A - a.late_price) * a.sg * 100 - 0.5; print(f"遠い損切り 1 回と元の表の差: 最大 {(pd.Series(far) - tab.values).abs().max():.1f} pips")
run(a, "○ がそろった形の 33 回(絵 33 枚を見た)")
f1 = d.sort_values(["row", "N"]).groupby("row").head(1)
run(f1, "2 倍以上の全部(合図ごとに最初の N。この組の絵は 33 回と重なる分だけ見た)")
for lab, m in (("損切り 40 未満", f1.stop_pips_A < 40), ("40〜60", (f1.stop_pips_A >= 40) & (f1.stop_pips_A < 60)), ("60 以上", f1.stop_pips_A >= 60)): run(f1[m], "  同じ、元の" + lab)
