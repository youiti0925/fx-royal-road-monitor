"""別ルートの実験。王道の検証ではない。門は通っていない。
半年分の場面で、すぐ入った時(利 10・損 10、費用 0.5)を、線の大きさ・上の足と同じ向きか・種類で分けて比べる。
分け目は前の 3 か月の 4 等分。前の 3 か月と後ろの 3 か月を並べる。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))])
tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
out = []
for r in s.itertuples():
    t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1; e = float(r.close)
    w = m.loc[t:t + pd.Timedelta(minutes=240)]
    if len(w) < 30: out.append((np.nan,) * 3); continue
    fav = ((w.BidHigh - e) if sg == 1 else (e - w.BidLow)).values * 100; adv = ((e - w.BidLow) if sg == 1 else (w.BidHigh - e)).values * 100
    res = []
    for T, S in ((10, 10), (20, 10), (30, 15)):
        f = np.where(fav >= T)[0]; a = np.where(adv >= S)[0]
        fi = f[0] if len(f) else 10**9; ai = a[0] if len(a) else 10**9
        res.append(0.0 if fi == ai == 10**9 else (-S - 0.5 if ai <= fi else T - 0.5))
    out.append(tuple(res))
s[["r10", "r20", "r30"]] = out; s = s.dropna(subset=["r10"])
for c in ["max_swing_atr", "max_swing_band_atr", "max_swing_pips", "min_nth", "n_lines"]: s[c] = pd.to_numeric(s[c], errors="coerce")
s.to_csv(R + "research_pdca/v8_timing116/tables/by_size_halfyear.csv", index=False, columns=["id", "time_jst", "side", "types", "max_tf", "max_swing_atr", "max_swing_band_atr", "h4_same", "d_same", "any_fresh", "has_type123", "min_nth", "r10", "r20", "r30"])
A = s[s.time_jst < "2022-12-01"]; B = s[s.time_jst >= "2022-12-01"]
def S(g, c="r10"):
    w = (g[c] > 0).sum(); l = (g[c] < 0).sum(); return f"{len(g)}回 {w/max(w+l,1):.0%} 1回{g[c].mean():+.2f}"
def show(name, fa, fb): print(f"  {name}: 前 利10損10 {S(fa)} 利20損10 {S(fa,'r20')} | 後 利10損10 {S(fb)} 利20損10 {S(fb,'r20')}")
show("全部", A, B)
for c in ["max_swing_atr", "max_swing_band_atr"]:
    q = A[c].quantile([.25, .5, .75, .9]).round(2).tolist(); b = [-1] + q + [1e9]; print(c, q)
    for lo, hi in zip(b[:-1], b[1:]): show(f"{lo}〜{hi}", A[(A[c] > lo) & (A[c] <= hi)], B[(B[c] > lo) & (B[c] <= hi)])
for c in ["max_tf", "h4_same", "d_same", "any_fresh", "has_type123", "any_fresh_level"]:
    print(c)
    for v in sorted(s[c].unique()): show(v or "空", A[A[c] == v], B[B[c] == v])
print("重ねた形")
f = lambda X: X[(X.h4_same == "○") & (X.d_same == "○")]; show("4時間足も日足も同じ向き", f(A), f(B))
f = lambda X: X[(X.h4_same == "○") & (X.d_same == "○") & (X.max_tf.isin(["H1", "H4"]))]; show("同じ向き + 1時間足以上の線", f(A), f(B))
f = lambda X: X[(X.h4_same == "○") & (X.d_same == "○") & (X.has_type123 == "○") & (X.min_nth == 1)]; show("同じ向き + 型 + 初めての抜け", f(A), f(B))
f = lambda X: X[(X.h4_same == "×") & (X.d_same == "×")]; show("4時間足も日足も逆", f(A), f(B))
