"""別ルートの実験(所有者 M630〜M633)。王道の検証ではない。門は通っていない。
入る時:抜けた後、d pips 以上逆に来て、1 分足が切り返した時(買いなら、終値が 1 本前の高値を上回った 1 分足の終値)。
損切り:そこまでの一番深い所の 0.5 pips 先(近い損切り)。利確:5 pips から。費用 0.5 pips を引く。
待つのは抜けから 120 分まで。先の足は使わない。同じ足で両方に届いたら損。"""
import glob, os, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"; COST = 0.5
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_" + os.environ.get("SRC", "5days") + ".csv", comment="#", dtype=str, keep_default_na=False)
rows = []
for _, r in s.iterrows():
    t = pd.Timestamp(r.time_utc); sg = -1 if r.side == "買い" else 1; e = float(r.close)
    w = m.loc[t:t + pd.Timedelta(minutes=360)]
    if len(w) < 60: continue
    H, L, C = (w.BidHigh.values, w.BidLow.values, w.BidClose.values) if sg == 1 else (-w.BidLow.values, -w.BidHigh.values, -w.BidClose.values)
    e2 = e * sg; grp = ("2/10" if r.time_jst.startswith("2023-02-10") else "4日") if os.environ.get("SRC", "5days") == "5days" else ("前3か月" if r.time_jst < "2022-12-01" else "後3か月")
    for d in (0, 3, 5, 10, 15, 20, 30):
        ent = None; low = e2
        for i in range(1, min(120, len(C) - 1)):
            low = min(low, L[i])
            if (e2 - low) * 100 >= d and C[i] > H[i - 1]: ent = i; break
        if ent is None: rows.append(dict(grp=grp, d=d, id=r.id, res="入れず")); continue
        p = C[ent]; stop = low - 0.005; risk = (p - stop) * 100
        h2, l2 = H[ent + 1:ent + 241], L[ent + 1:ent + 241]
        a = np.where(l2 <= stop)[0]; ai = a[0] if len(a) else 10**9
        o = dict(grp=grp, d=d, id=r.id, res="入った", wait=ent, risk=risk, from_break=(e2 - p) * 100, from_low=(p - low) * 100,
                 mfe=((h2[:ai].max() - p) * 100 if ai > 0 and len(h2) else 0.0))
        for T in (5, 10, 15, 20):
            f = np.where(h2 >= p + T / 100)[0]; fi = f[0] if len(f) else 10**9
            o[f"T{T}"] = "なし" if fi == ai == 10**9 else ("損" if ai <= fi else "利")
        rows.append(o)
o = pd.DataFrame(rows); o.to_csv(R + "research_pdca/v8_timing116/tables/turn_opposite_" + os.environ.get("SRC", "5days") + ".csv", index=False)
for d in sorted(o.d.unique()):
    print(f"{d} pips 以上逆に来て切り返したら入る")
    for g in sorted(o.grp.unique()):
        x = o[(o.d == d) & (o.grp == g)]; y = x[x.res == "入った"]; out = []
        for T in (5, 10, 15, 20):
            w_ = (y[f"T{T}"] == "利").sum(); l_ = y[y[f"T{T}"] == "損"]
            out.append(f"利{T}: {w_}勝{len(l_)}敗 {w_/max(w_+len(l_),1):.0%} 費用後 {w_*T - l_.risk.sum() - COST*(w_+len(l_)):+.0f}")
        print(f"  {g} 入れた {len(y)}/{len(x)} 損切りまで まん中 {y.risk.median():.1f}(4分の3 {y.risk.quantile(.75):.1f}) 待ち {y.wait.median():.0f} 分 | " + " | ".join(out))
