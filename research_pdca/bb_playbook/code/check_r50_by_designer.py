"""ボリンジャーの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
r50:近い損切りで切られた後の「入り直す瞬間」までしか描いていない絵 48 枚を、AI 本人が先に読んで「入り直す・やめる」を書いた(LOOK_R50_BLIND_BY_DESIGNER.csv)。
読み方(結果を開く前に決めた):60 分足が入る向きへ切り替わっている(止まった後に真ん中の線を越えた・高値安値が入る向きに切り下がる/切り上がる・細い帯で止まっている)なら入り直す。
60 分足の流れに逆らう・横ばいの真ん中・下げの底で止まっただけ、は、やめる。
その後で、入り直した 1 回ごとの結果を開く。その回だけを数える(損切り=近い損切り、利確・期限は同じ、0.5 pips 引く)。"""
import glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; B = R + "research_pdca/bb_playbook/tables/"
lk = pd.read_csv(B + "LOOK_R50_BLIND_BY_DESIGNER.csv"); assert len(lk) == 48 and lk.note.nunique() == 48
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t")
T = m1.t.values; BH, BL, BC, AH, AL, AC = (m1[c].values for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
d = pd.concat([pd.read_csv(B + "r33_late.csv", comment="#"), pd.read_csv(B + "r35_late.csv", comment="#")])[["row", "N", "signal_utc", "stop_pips_A"]]
a = lk.merge(pd.read_csv(B + "r50_key.csv", comment="#"), on="name").merge(d, on=["row", "N"]); assert len(a) == 48
def one(q):
    sg = 1 if q.side.lower() == "buy" else -1; hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC)
    i0 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.in_utc))); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.signal_utc) + pd.Timedelta(days=10))); mf = 0.0
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]; fav = hi[i] if sg > 0 else lo[i]
        if (worst - q.stop_price) * sg <= 0: return (q.stop_price - q.in_price) * sg * 100 - 0.5, "stop", mf
        mf = max(mf, (fav - q.in_price) * sg * 100)
        if (fav - q.target_price) * sg >= 0: return (q.target_price - q.in_price) * sg * 100 - 0.5, "target", mf
    return (cl[i1 - 1] - q.in_price) * sg * 100 - 0.5, "life_end", mf
r = [one(q) for q in a.itertuples()]; a["p"] = [x[0] for x in r]; a["why"] = [x[1] for x in r]; a["mf"] = [x[2] for x in r]; a["sp"] = (a.in_price - a.stop_price).abs() * 100; a["u"] = a.p / a.sp; a["w"] = a.p > 0
print(a.sort_values("name")[["name", "side", "attempt", "enter", "sp", "why", "p", "mf"]].round(1).to_string(index=False))
def f(z): return f"{len(z):>3} 回 {z.w.sum():>2} 勝 {(~z.w).sum():>2} 敗 {z.w.mean() if len(z) else 0:>4.0%} {z.p.sum():>+6.0f} pips 金額をそろえて {z.u.sum():>+5.1f} 倍 場面の数 {z.row.nunique()}"
print("\n全部        : " + f(a))
for e in ("yes", "no"): print(f"目で {e:<3}    : {f(a[a.enter == e])}")
for k in (2, 3):
    for e in ("yes", "no"): print(f"  {k} 回目 × 目 {e}: {f(a[(a.attempt == k) & (a.enter == e)])}")
g = a.sort_values("in_utc").groupby(["row", "enter"]).head(1)
for e in ("yes", "no"): print(f"場面ごとに最初の 1 回、目で {e}: {f(g[g.enter == e])}")
print("やめた回のうち、損切りの前に近い損切りの幅の 2 倍以上進んだ回:", int(((a.enter == "no") & (a.mf >= 2 * a.sp)).sum()), "/", int((a.enter == "no").sum()))
print("\n損切りに掛かる前に、近い損切りの幅の何倍まで進んだか(48 回。絵を読んだ後で足した見方):")
for k in (1, 1.5, 2, 3, 4):
    hit = a.mf >= k * a.sp; print(f"  {k} 倍まで進んだ: {hit.sum():>2} / 48 = {hit.mean():.0%}  そこで利確したら 金額をそろえて {(hit * k - (~hit) * 1).sum() - 0:+.1f} 倍(期限で終わった回は負け扱い。費用は入れていない)")
