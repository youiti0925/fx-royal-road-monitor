"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride18(dride16_vote.py の前半をそのまま使う): dride15 の絵で見えた「指標などの急な動きで切られる」を列にして比べる(作業役の表 dride16_news.csv)。
(2) 後から 1 本ずつ列を選ぶのをやめ、4 つの半年のうち 3 つで列を選び、残り 1 つで確かめる(ボリンジャー第 41 回と同じ決め方。先に決めて動かさない):
    選ぶ半年で、列ごとにまん中で分け、勝率の差が 15 点以上の列だけ取り、勝つ側を ○。確かめる半年で ○ が半分より多い回を「入る」。
回:元の入りの N 時間後に、損切り幅の 4 分の 1 以上進んでいれば入る・損切り C・2 倍以上(今までと同じ)。止める条件は足していない(比べるだけ)。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride17_24")
V = R + "research_pdca/v9_maride/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
m1 = pd.concat([pd.read_csv(f, usecols=["DateTime", "BidHigh", "BidLow"]) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t").reset_index(drop=True)
T = m1.t.to_numpy(); H = m1.BidHigh.to_numpy(); L = m1.BidLow.to_numpy()
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2) & (d.pos_R >= 0.25)].copy()
nw = pd.read_csv(V + "dride16_news.csv", comment="#").drop(columns=["late_utc", "next_kinds", "last_kinds"], errors="ignore"); pth = pd.read_csv(V + "dride12_path.csv", comment="#")
pth = pth[[c for c in pth.columns if c in ("row", "N") or (c not in d.columns and pd.api.types.is_numeric_dtype(pth[c]))]]
d = d.merge(nw, on=["row", "N"], how="left").merge(pth, on=["row", "N"], how="left")
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["p"] = (d.out_price_C - d.late_price) * d.sg * 100; d["w"] = d.p > 0
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
A, Bc = [], []
for q in d.itertuples():
    i1 = np.searchsorted(T, np.datetime64(q.t)); i0 = max(i1 - 1440, 0); hi, lo = H[i0:i1].max(), L[i0:i1].min(); w = max(hi - lo, 1e-9)
    A.append(q.stop_pips_C / 100 / w); Bc.append((q.late_price - lo) / w if q.sg > 0 else (hi - q.late_price) / w)
d["stop_per_range24"], d["pos_in_range24"] = A, Bc
cols = [c for c in list(nw.columns) + list(pth.columns) + ["stop_per_range24", "pos_in_range24", "pos_R", "stop_pips_C"] if c not in ("row", "N") and pd.api.types.is_numeric_dtype(d[c])]
def f(a): return f"{len(a):>3} 回 {a.w.sum():>2} 勝 {(~a.w).sum():>2} 敗 {a.w.mean():>4.0%} {a.p.sum():>+6.0f}" if len(a) else "  0 回" + " " * 24
def no(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_C)
    return z.loc[k]

# dride18:ボリンジャー第 42 回と同じ形。元の入りごとに 4・6・8・12・24・48 時間後の順に見て、進んでいて・2 倍以上あり・○ が半分より多い最初の時刻で入る(1 つの入りに 1 回)。
# ○ の列と境は、確かめる半年を除いた 3 つの半年で、その待ち時間ごとに選ぶ(まん中で分けて勝率の差 15 点以上)。先に決めた形で、動かしていない。
NS = (4, 6, 8, 12, 24, 48); d = d[d.N.isin(NS)].copy(); d["ts"] = pd.to_datetime(d.time_utc); d["h"] = np.select([d.ts < "2022-08-01", d.ts < "2023-02-01", d.ts < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); d["vote"] = False
for hold in HS:
    for N in NS:
        tr, te = d[(d.h != hold) & (d.N == N)], d[(d.h == hold) & (d.N == N)]; pick = []
        for k in cols:
            th = tr[k].median(); lo, hi = tr[tr[k] <= th], tr[tr[k] > th]
            if len(lo) >= 5 and len(hi) >= 5 and abs(hi.w.mean() - lo.w.mean()) >= 0.15: pick.append((k, th, hi.w.mean() > lo.w.mean()))
        if pick and len(te): d.loc[te.index, "vote"] = sum(((te[k] > th) == up).astype(int) for k, th, up in pick) > len(pick) / 2
first = d.sort_values("N").groupby("row").head(1); v = d[d.vote].sort_values("N").groupby("row").head(1); r = d[~d.row.isin(v.row)].sort_values("N").groupby("row").head(1)
print(f"元の入り {d.row.nunique()} 個(どこかの時刻で、進んでいて 2 倍以上あった物)")
print("○ を見ずに最初の時刻で入る  : " + f(first) + " | 重ならない " + f(no(first)))
print("○ がそろった最初の時刻で入る: " + f(v) + " | 重ならない " + f(no(v)) + f" | 損切りのまん中 {v.stop_pips_C.median():.0f}")
print("  半年ごと(重ならない): " + " / ".join(f"{x} {f(no(v[v.h==x]))}" for x in HS))
print("  入った時刻の内訳: " + " ".join(f"{n}h:{(v.N==n).sum()}" for n in NS)); print("  一度もそろわなかった入り(最初の時刻で入ったとしたら): " + f(r))
def ev(z, n): z = z.sort_values("t").reset_index(drop=True); return z.iloc[np.unique(np.linspace(0, len(z) - 1, min(n, len(z))).round().astype(int))]
o = pd.concat([ev(v, 24).assign(g="a"), ev(r, 12).assign(g="b")]).sort_values("t")[["row", "N", "g"]]; o.to_csv(V + "dride18_rows.csv", index=False); print(f"dride18_rows.csv {len(o)} 行")
