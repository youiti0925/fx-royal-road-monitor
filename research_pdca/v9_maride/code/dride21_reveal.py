"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride21:dride19 で後から見て良かった組(27 回)の、入った後の絵 27 枚を AI 本人が全部開いた後(LOOKED_ALT.csv の dride21_27。後から見た感想)で、降り方を並べる。
降り方(AI の仮定。数字は絵を見て決めた:負け 10 回のうち 7 回が 0.5 倍以上進んでから戻った):
 base = 損切り C と利確 C のまま / BEk = 損切りの k 倍進んだら、損切りを入った値段へ(次の足から) / Th = 入って h 時間たっても 0.5 倍進んでいなければ、その足の終値で降りる。期限は元の合図 + 10 日。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride21_27")
V = R + "research_pdca/v9_maride/tables/"
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t")
T = m1.t.values; BH, BL, BC, AH, AL, AC = (m1[c].values for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2)].copy()
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["t"] = pd.to_datetime(d.late_utc)
def sim(q, be=None, th=None):
    sg, e, sp = q.sg, q.late_price, q.stop_pips_C / 100; stop = e - sg * sp; tgt = e + sg * q.target_pips_C / 100
    i0 = np.searchsorted(T, np.datetime64(q.t)); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.time_utc) + pd.Timedelta(days=10)))
    hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC); best = 0.0; tl = np.datetime64(q.t + pd.Timedelta(hours=th)) if th else None
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]; fav = hi[i] if sg > 0 else lo[i]
        if (worst - stop) * sg <= 0: return (stop - e) * sg * 100, T[i]
        if (fav - tgt) * sg >= 0: return (tgt - e) * sg * 100, T[i]
        best = max(best, (fav - e) * sg / sp)
        if be and best >= be: stop = e
        if tl is not None and T[i] >= tl and best < 0.5: return (cl[i] - e) * sg * 100, T[i]
    return (cl[i1 - 1] - e) * sg * 100, T[i1 - 1]
VAR = [("base", {})] + [(f"BE{k}", {"be": k}) for k in (0.5, 0.75, 1.0, 1.5)] + [(f"T{h}", {"th": h}) for h in (8, 12, 24, 48)] + [("BE1.0+T24", {"be": 1.0, "th": 24})]
def run(z, title):
    print(title)
    for nm, kw in VAR:
        r = [sim(q, **kw) for q in z.itertuples()]; p = np.array([x[0] for x in r]); o = pd.Series([x[1] for x in r])
        zz = z.assign(p=p, o=o.values).sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
        for i, q in zz.iterrows():
            if q.t >= free: k.append(i); free = pd.Timestamp(q.o)
        n = zz.loc[k]; w = (n.p > 0.05).sum(); l = (n.p < -0.05).sum(); e = len(n) - w - l
        print(f"  {nm:<10} 全部 {len(p):>3} 回 {(p>0.05).sum():>3} 勝 {(p<-0.05).sum():>3} 敗 ±0 {(abs(p)<=0.05).sum():>3} {p.sum():>+7.0f} | 重ならない {len(n):>3} 回 {w:>3} 勝 {l:>3} 敗 ±0 {e:>2} 勝率 {w/len(n):>4.0%}(±0 を除くと {w/max(w+l,1):>4.0%}){n.p.sum():>+7.0f}")
a = d.merge(pd.read_csv(V + "dride21_rows.csv")[["row", "N"]], on=["row", "N"]); assert len(a) == 27
b0 = [sim(q)[0] for q in a.itertuples()]; assert np.allclose(b0, (a.out_price_C - a.late_price) * a.sg * 100, atol=0.06), "base が表と合わない"
run(a, "後から見て良かった組 27 回(絵 27 枚を見た)")
f8 = d[d.N.isin([8, 12])].sort_values(["row", "N"]).groupby("row").head(1)
run(f8, f"比べる相手:8・12 時間後に生きていて 2 倍以上ある回の最初の 1 回、全部({len(f8)} 回。絵はこの回の物ではない)")
