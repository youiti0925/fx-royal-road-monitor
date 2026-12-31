"""別ルートの実験(所有者 M630・M631)。王道の検証ではない。門は通っていない。
抜けた足が閉じてから N 分待ち、その時の値段の場所で 3 つに分け、そこから抜けた向きに入ったとして ±10 pips を測る。
 進んだ = 抜けた足の終値より先 / 戻った = 線と終値の間 / 割った = 線の内側へ戻った
入る値段は N 分後の値段(先の足は使わない)。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["o", "h", "l", "c"]]
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_5days.csv", comment="#", dtype=str, keep_default_na=False)
rows = []
for _, r in s.iterrows():
    t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1; e = float(r.close)
    px = [float(x) for x in r.line_px.split(" / ") if x]
    line = max(px) if sg == 1 else min(px)          # 終値に一番近い側の線
    for N in (5, 10, 15, 30, 60):
        t2 = t + pd.Timedelta(minutes=N); w = m.loc[t2:t2 + pd.Timedelta(minutes=240)]
        if len(w) < 30 or (t2 - pd.Timedelta(minutes=1)) not in m.index: continue
        p = m.c[t2 - pd.Timedelta(minutes=1)]
        st = "進んだ" if (p - e) * sg > 0 else ("戻った" if (p - line) * sg >= 0 else "割った")
        for d2, nm in ((sg, "抜けた向き"), (-sg, "逆")):
            fav = ((w.h - p) if d2 == 1 else (p - w.l)).values * 100; adv = ((p - w.l) if d2 == 1 else (w.h - p)).values * 100
            f = np.where(fav >= 10)[0]; a = np.where(adv >= 10)[0]
            fi = f[0] if len(f) else 10**9; ai = a[0] if len(a) else 10**9
            if fi == ai: continue
            rows.append(dict(day=r.time_jst[:10], N=N, st=st, dir=nm, win=int(fi < ai), depth=(p - e) * sg * 100))
o = pd.DataFrame(rows); o.to_csv(R + "research_pdca/v8_timing116/tables/hints_after.csv", index=False)
o["grp"] = np.where(o.day == "2023-02-10", "2/10", "4日")
g = o[o.dir == "抜けた向き"].groupby(["N", "st", "grp"]).win.agg(["sum", "count", "mean"]).unstack("grp")
print(g.round(2).to_string())
