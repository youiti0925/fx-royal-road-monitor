"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride29 / r53:損切りを「入った値段から、60 分足の平均の値幅(直前 14 本)の 1・1.5・2・3 倍」に置く形(AI の仮定)を、元の損切りと並べる。
入る所と利確は元のまま。絵(値幅を描いた物)を全部開いた後で数える。損切りと降り方は、この中で計算し直して作業役の表と比べる。引数 bb でボリンジャー(0.5 pips 引く)。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; ALT = "bb" not in sys.argv
if ALT:
    sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first; pic_first.require("dride29_36")
    a = pd.read_csv(R + "research_pdca/v9_maride/tables/dride29_stops.csv", comment="#"); cost, tg, t0 = 0.0, "g1", "time_utc"
else:
    lk = pd.read_csv(R + "research_pdca/bb_playbook/tables/LOOK_R53_AFTER_BY_DESIGNER.csv"); assert len(lk) >= 24 and lk.note.nunique() == len(lk)
    a = pd.read_csv(R + "research_pdca/bb_playbook/tables/r53_stops.csv", comment="#"); cost, tg, t0 = 0.5, "target", "signal_utc"
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t").reset_index(drop=True)
T = m1.t.values; ARR = {1: (m1.BidHigh.values, m1.BidLow.values, m1.BidClose.values), -1: (m1.AskHigh.values, m1.AskLow.values, m1.AskClose.values)}
h = m1.set_index("t").resample("60min", label="left", closed="left").agg({"BidHigh": "max", "BidLow": "min"}).dropna(); rng = (h.BidHigh - h.BidLow).rolling(14).mean().values; ends = h.index.values + np.timedelta64(60, "m")
a["sg"] = np.where(a.side.str.upper() == "BUY", 1, -1); a["a60"] = [rng[np.searchsorted(ends, np.datetime64(pd.Timestamp(t)), side="right") - 1] * 100 for t in a.late_utc]
print(f"60 分足の値幅:作業役の表との差 最大 {(a.a60 - a.a60_pips).abs().max():.2f} pips")
def run(q, sp):
    sg = q.sg; hi, lo, cl = ARR[sg]; e = q.late_price; st = e - sg * sp / 100; g = getattr(q, tg)
    i0 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.late_utc))); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(getattr(q, t0)) + pd.Timedelta(days=10)))
    for i in range(i0, i1):
        if ((lo[i] if sg > 0 else hi[i]) - st) * sg <= 0: return -sp
        if ((hi[i] if sg > 0 else lo[i]) - g) * sg >= 0: return (g - e) * sg * 100
    return (cl[i1 - 1] - e) * sg * 100
a["tp"] = (a[tg] - a.late_price) * a.sg * 100
K = {"orig": None, "k1": 1.0, "k15": 1.5, "k2": 2.0, "k3": 3.0}
for x, k in K.items():
    a["sp_" + x] = a["stop_pips_orig"] if k is None else a.a60 * k; a["p_" + x] = [run(q, getattr(q, "sp_" + x)) for q in a.itertuples()]
    w = (a["out_price_" + x] - a.late_price) * a.sg * 100; print(f"作業役の表との差 {x:<4}: 最大 {(a['p_' + x] - w).abs().max():.1f} pips")
a["sp_wide"] = np.maximum(a.sp_orig, a.sp_k2); a["p_wide"] = [run(q, q.sp_wide) for q in a.itertuples()]     # 元の損切りと 2 倍の、広い方
a["sp_wide15"] = np.maximum(a.sp_orig, a.sp_k15); a["p_wide15"] = [run(q, q.sp_wide15) for q in a.itertuples()]
a["h"] = pd.to_datetime(a.late_utc).map(lambda t: 0 if t < pd.Timestamp("2022-08-01") else 1 if t < pd.Timestamp("2023-02-01") else 2 if t < pd.Timestamp("2023-08-01") else 3)
def show(z, t):
    print(t + f"({len(z)} 場面)")
    for x in list(K) + ["wide15", "wide"]:
        y = z[z.tp >= 2 * z["sp_" + x]].sort_values("late_utc"); p = y["p_" + x] - cost; u = p / y["sp_" + x]; w = p > 0
        hh = " ".join(f"{(p[y.h == i] > 0).mean() if (y.h == i).any() else 0:.0%}/{u[y.h == i].sum():+.0f}" for i in range(4))
        print(f"  {x:<6}: 2 倍ある {len(y):>3} 回 得 {w.sum():>2} 損 {(~w).sum():>3} 得の割合 {w.mean():>4.0%} {p.sum():>+6.0f} pips 金額をそろえて {u.sum():>+6.1f} 倍 損切りのまん中 {y['sp_' + x].median():>3.0f} 最大 {y['sp_' + x].max():>3.0f} | 半年ごと 得/倍 {hh}")
show(a, "全部"); c = 30 if ALT else 40; show(a[a.sp_orig < c], f"元の損切り {c} 未満"); show(a[a.sp_orig >= c], f"元の損切り {c} 以上")
