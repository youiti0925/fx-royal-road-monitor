"""別ルートの実験(所有者 M630〜M632)。王道の検証ではない。門は通っていない。
1) 負けた回は、その後どうなったか(結局は伸びたのか)。
2) すぐ入らず、少し逆に来るのを待って入ったら(値段で待つ)どうなるか。待つ場所:抜けた足の終値から d pips 逆/線の値段。
先の足は使わない(待つ値段は入る前に決まる。届かなければ入らない)。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_5days.csv", comment="#", dtype=str, keep_default_na=False)
def race(hi, lo, p, sg, T, S):
    fav = (hi - p) * 100 if sg == 1 else (p - lo) * 100; adv = (p - lo) * 100 if sg == 1 else (hi - p) * 100
    f = np.where(fav >= T)[0]; a = np.where(adv >= S)[0]
    fi = f[0] if len(f) else 10**9; ai = a[0] if len(a) else 10**9
    return "なし" if fi == ai == 10**9 else ("損" if ai <= fi else "利")   # 同じ足は損と数える
rows = []; los = []
for _, r in s.iterrows():
    t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1; e = float(r.close)
    w = m.loc[t:t + pd.Timedelta(minutes=240)]
    if len(w) < 30: continue
    hi, lo = w.BidHigh.values, w.BidLow.values
    grp = "2/10" if r.time_jst.startswith("2023-02-10") else "4日"
    px = [float(x) for x in r.line_px.split(" / ") if x]; line = max(px) if sg == 1 else min(px)
    fav = (hi - e) * 100 if sg == 1 else (e - lo) * 100; adv = (e - lo) * 100 if sg == 1 else (hi - e) * 100
    base = race(hi, lo, e, sg, 10, 10)
    if base == "損":
        f = np.where(fav >= 10)[0]
        los.append(dict(grp=grp, later=len(f) > 0, deep=adv[:f[0] + 1].max() if len(f) else adv.max(), fav=fav.max()))
    for nm, d in [("すぐ", 0)] + [(f"{d} pips 逆で待つ", d) for d in (3, 5, 8, 10, 15, 20, 30)] + [("線の値段で待つ", (e - line) * sg * 100)]:
        i = 0 if d <= 0 and nm == "すぐ" else next(iter(np.where(adv >= d)[0]), None)
        if i is None: rows.append(dict(grp=grp, way=nm, res="入れず")); continue
        p = e - sg * d / 100
        for T, S in ((10, 10), (20, 10), (10, 5), (15, 5), (20, 5)):
            rows.append(dict(grp=grp, way=nm, TS=f"利{T}損{S}", res=race(hi[i + (nm != "すぐ"):], lo[i + (nm != "すぐ"):], p, sg, T, S), T=T, S=S))
L = pd.DataFrame(los)
for g, x in L.groupby("grp"):
    print(f"{g}: すぐ入って負けた {len(x)} 回のうち、4 時間以内に結局 +10 まで伸びた {x.later.sum()} 回({x.later.mean():.0%})。その前に逆へ行った深さ まん中 {x[x.later].deep.median():.1f} 4分の3 {x[x.later].deep.quantile(.75):.1f}")
o = pd.DataFrame(rows); o.to_csv(R + "research_pdca/v8_timing116/tables/path.csv", index=False)
n_all = o[o.way == "すぐ"].groupby("grp").size() // 5
for way in o.way.unique():
    print(way)
    for g in ("2/10", "4日"):
        x = o[(o.way == way) & (o.grp == g)]; out = []
        for ts, y in x[x.res != "入れず"].groupby("TS", sort=False):
            w_, l_ = (y.res == "利").sum(), (y.res == "損").sum(); out.append(f"{ts}: {w_}勝{l_}敗 {w_/max(w_+l_,1):.0%} {w_*y['T'].iloc[0]-l_*y.S.iloc[0]:+.0f}")
        print(f"  {g} 入れた {len(x[x.res!='入れず'])//5}/{n_all[g]}  " + " | ".join(out))
