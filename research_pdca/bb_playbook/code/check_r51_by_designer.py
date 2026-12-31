"""ボリンジャーの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
r51:○ を問わない 74 合図(元の損切り 40 以上)で、近い損切りで入った後、損切りの幅の 1 倍進んでからの降り方を比べる(所有者の決まり 4・25「勢いが無ければ降りる」)。
絵 36 枚(1 倍以上進んだ回から選ばずに取った)を AI 本人が全部開いた後で数える(LOOK_R51_AFTER_BY_DESIGNER.csv)。1 回入るごとに 0.5 pips 引く。入った回の一覧は作業役の表(r51_exits.csv)の入り(元の形の入り)を使い、
降り方は、この中で計算し直して、作業役の表と比べる。1 回ごとに単独で数える(降り方を変えると次の入り直しも変わるはずだが、そこは追っていない)。
 base=そのまま / be1=1 倍進んだら損切りを入った値段へ / tr1=1 倍進んだら一番良い値段から 1 倍後ろを追う /
 band60=60 分足の終値が帯(20, 2σ)の勝ち側の外で終わったら降りる(1 倍を待たない)/ ma5・ma60=1 倍進んだ後、5 分足・60 分足の終値が 20 本平均の負け側で終わったら降りる / t2・t3=利確を損切りの 2 倍・3 倍の所に置く(損切りはそのまま)"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; V = R + "research_pdca/bb_playbook/tables/"
lk = pd.read_csv(V + "LOOK_R51_AFTER_BY_DESIGNER.csv"); assert len(lk) == 36 and lk.note.nunique() == 36
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t").reset_index(drop=True)
T = m1.t.values
def frames(pre):
    o = {}
    for nm, fr in (("5", "5min"), ("60", "60min")):
        c = m1.set_index("t")[pre + "Close"].resample(fr, label="left", closed="left").last().dropna(); ma = c.rolling(20).mean(); sd = c.rolling(20).std(ddof=0)
        o[nm] = (c.index.values + np.timedelta64(int(nm), "m"), c.values, ma.values, sd.values)      # 足が終わる時刻、終値、平均
    return o
FR = {1: frames("Bid"), -1: frames("Ask")}
ARR = {1: (m1.BidHigh.values, m1.BidLow.values, m1.BidClose.values), -1: (m1.AskHigh.values, m1.AskLow.values, m1.AskClose.values)}
d0 = pd.concat([pd.read_csv(V + "r33_late.csv", comment="#"), pd.read_csv(V + "r35_late.csv", comment="#")])[["row", "N", "signal_utc"]].rename(columns={"signal_utc": "time_utc"})
a = pd.read_csv(V + "r51_exits.csv", comment="#").merge(d0, on=["row", "N"]); a["sg"] = np.where(a.side.str.upper() == "BUY", 1, -1)
def run(q, rule):
    sg = q.sg; hi, lo, cl = ARR[sg]; e, st, tg, Rr = q.in_price, q.stop_price, q.target_price, abs(q.in_price - q.stop_price)
    if rule in ("t1", "t2", "t3"): tg = e + sg * Rr * int(rule[1])
    i0 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.in_utc))); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.time_utc) + pd.Timedelta(days=10)))
    best = e; armed = False; ends, cls, mas, sds = FR[sg][rule[2:] if rule.startswith("ma") else "60"] if rule.startswith(("ma", "band")) else (None, None, None, None); j = np.searchsorted(ends, T[i0], side="right") if ends is not None else 0
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]; fav = hi[i] if sg > 0 else lo[i]
        if (worst - st) * sg <= 0: return (st - e) * sg * 100
        if (fav - tg) * sg >= 0: return (tg - e) * sg * 100
        if (fav - best) * sg > 0: best = fav
        if (best - e) * sg >= Rr: armed = True
        if armed and rule == "be1": st = e if (e - st) * sg > 0 else st
        if armed and rule == "tr1": ns = best - sg * Rr; st = ns if (ns - st) * sg > 0 else st
        if ends is not None:
            tn = T[i] + np.timedelta64(1, "m")
            while j < len(ends) and ends[j] <= tn:
                if rule == "band60":
                    if not np.isnan(mas[j]) and (cls[j] - mas[j]) * sg > 2 * sds[j]: return (cls[j] - e) * sg * 100
                elif armed and not np.isnan(mas[j]) and (cls[j] - mas[j]) * sg < 0: return (cls[j] - e) * sg * 100
                j += 1
    return (cl[i1 - 1] - e) * sg * 100
RU = ["base", "be1", "tr1", "ma5", "ma60", "band60", "t2", "t3"]
for r in RU: a["p_" + r] = [run(q, r) for q in a.itertuples()]
a["p_half"] = (pd.Series([run(q, "t1") for q in a.itertuples()], index=a.index) + a.p_be1) / 2; a["p_half2"] = (a.p_t2 + pd.Series([run(q, "be1") for q in a.itertuples()], index=a.index)) / 2   # half=半分を 1 倍で利確し残りは建値に上げて利確まで / half2=半分を 2 倍で利確(残りは 1 倍で建値へ)
COST = 0.5
for r in RU[:6]:
    w = (a["out_price_" + r] - a.in_price) * a.sg * 100; df = (a["p_" + r] - w).abs(); print(f"作業役の表との差 {r:<5}: 最大 {df.max():.1f} pips、1 より大きい回 {(df > 1).sum()} / {len(a)}")
def show(z, title):
    print(title + f"({len(z)} 回、場面 {z.row.nunique()})")
    for r in RU + ["half", "half2"]:
        p = z["p_" + r] - COST; u = p / z.R_pips; win = p > 0.5; flat = p.abs() <= 0.5
        print(f"  {r:<5}: 得 {win.sum():>3} ±0 {flat.sum():>3} 損 {(p < -0.5).sum():>3} 得の割合 {win.mean():>4.0%}(±0 を除くと {win.sum() / max(1, (~flat).sum()):>4.0%}) {p.sum():>+6.0f} pips 金額をそろえて {u.sum():>+6.1f} 倍 得のまん中 {p[win].median() if win.any() else 0:>+5.0f}")
ok = a[a.target_price.sub(a.in_price).abs() >= 2 * a.R_pips / 100]
show(a, "入った回の全部"); show(ok, "利確が損切りの 2 倍以上ある回だけ"); show(ok[ok.attempt == 1], "  うち 1 回目"); show(ok[ok.attempt >= 2], "  うち入り直し")
ok = ok.assign(h=pd.to_datetime(ok.in_utc).map(lambda t: "22/2-7" if t < pd.Timestamp("2022-08-01") else "22/8-23/1" if t < pd.Timestamp("2023-02-01") else "23/2-7" if t < pd.Timestamp("2023-08-01") else "23/8-24/1"))
for h, z in ok.groupby("h"): print(f"  半年 {h}: " + " / ".join(f"{r} {z['p_' + r].sum():+.0f}・{(z['p_' + r] / z.R_pips).sum():+.1f} 倍" for r in RU + ["half", "half2"]))
