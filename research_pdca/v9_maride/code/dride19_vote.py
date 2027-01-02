"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride19(dride18_first.py の前半をそのまま使い、作業役の dride19_context.csv の列を足す): dride15 の絵で見えた「指標などの急な動きで切られる」を列にして比べる(作業役の表 dride16_news.csv)。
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


# dride19:上の足の列(日足・4 時間足の平均からの距離と向き、60 分の帯の幅、静かな時間、24・72 時間の走り など)を足して、(1) 列ごとにまん中で分けて比べ、(2) dride18 と同じ投票をやり直す。
cx = pd.read_csv(V + "dride19_context.csv", comment="#").drop(columns=["side", "source", "late_utc", "late_price", "R_pips", "weekday", "hour_utc", "d_slope20"]); d = d.merge(cx, on=["row", "N"], how="left"); new = [c for c in cx.columns if c not in ("row", "N")]
d["ts"] = pd.to_datetime(d.time_utc); d["h"] = np.select([d.ts < "2022-08-01", d.ts < "2023-02-01", d.ts < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
print("(1) 足した列ごと(まん中で分ける。8 時間後と 12 時間後を合わせた回、重なりは数えたまま。4 つの半年のうち何個で同じ向きか)")
z = d[d.N.isin((8, 12))]
for k in new:
    th = z[k].median(); lo, hi = z[z[k] <= th], z[z[k] > th]; sm = sum(1 for x in HS if len(z[(z.h == x) & (z[k] <= th)]) and len(z[(z.h == x) & (z[k] > th)]) and (z[(z.h == x) & (z[k] > th)].w.mean() > z[(z.h == x) & (z[k] <= th)].w.mean()) == (hi.w.mean() > lo.w.mean()))
    print(f"  {k:<14} 境 {th:>7.2f} | 小さい側 {f(lo)} | 大きい側 {f(hi)} | 同じ向きの半年 {sm}/4")
def run(cols, NS, tag):
    x = d[d.N.isin(NS)].copy(); x["vote"] = False
    for hold in HS:
        for N in NS:
            tr, te = x[(x.h != hold) & (x.N == N)], x[(x.h == hold) & (x.N == N)]; pick = []
            for k in cols:
                th = tr[k].median(); lo, hi = tr[tr[k] <= th], tr[tr[k] > th]
                if len(lo) >= 5 and len(hi) >= 5 and abs(hi.w.mean() - lo.w.mean()) >= 0.15: pick.append((k, th, hi.w.mean() > lo.w.mean()))
            if pick and len(te): x.loc[te.index, "vote"] = sum(((te[k] > th) == up).astype(int) for k, th, up in pick) > len(pick) / 2
    v = x[x.vote].sort_values("N").groupby("row").head(1); r = x[~x.row.isin(v.row)].sort_values("N").groupby("row").head(1); nv = no(v)
    print(f"  {tag}: {f(v)} | 重ならない {f(nv)} | 損切りのまん中 {v.stop_pips_C.median():.0f} | 半年 " + " ".join(f"{no(v[v.h==q]).p.sum():+.0f}" for q in HS) + f" | そろわなかった {f(r)}")
    return v, r
print("(2) 投票(確かめる半年を除いた 3 つの半年で列を選ぶ。○ が半分より多い最初の時刻で入る)")
for NS in ((4, 6, 8, 12, 24, 48), (8, 12, 24, 48)):
    run(cols, NS, f"前の列だけ   {NS}"); run(new, NS, f"足した列だけ {NS}"); v, r = run(cols + new, NS, f"両方         {NS}")
print("(3) 後から見た組み合わせ(境は (1) のまん中のまま。4 つの半年とも同じ向きだった 2 列:72 時間の走りが小さい × 60 分の帯が広い)。8・12 時間後、1 つの入りに最初の 1 回")
z = d[d.N.isin((8, 12))]; a = z.run72_R <= z.run72_R.median(); b = z.bw60 > z.bw60.median()
for nm, m in (("両方 ○", a & b), ("走りだけ ○", a & ~b), ("帯だけ ○", ~a & b), ("両方 ×", ~a & ~b)):
    g = z[m].sort_values("N").groupby("row").head(1); n = no(g); print(f"  {nm:<8}: {f(g)} | 重ならない {f(n)} | 損切りのまん中 {g.stop_pips_C.median():.0f} | 半年 " + " ".join(f"{no(g[g.h==q]).p.sum():+.0f}" for q in HS))
g = z[a & b].sort_values("N").groupby("row").head(1); g2 = z[~(a & b) & ~z.row.isin(g.row)].sort_values("N").groupby("row").head(1)
def ev(q, n): q = q.sort_values("t").reset_index(drop=True); return q.iloc[np.unique(np.linspace(0, len(q) - 1, min(n, len(q))).round().astype(int))]
o = pd.concat([ev(g, 24).assign(g="a"), ev(g2, 12).assign(g="b")]).sort_values("t")[["row", "N", "g"]]; o.to_csv(V + "dride20_rows.csv", index=False); print(f"dride20_rows.csv {len(o)} 行(次の回で先に絵を読む行。結果は入れない)")
g[["row", "N"]].sort_values(["row"]).to_csv(V + "dride21_rows.csv", index=False); print(f"dride21_rows.csv {len(g)} 行(両方 ○ の全部。入った後の絵で負けを 4 つに分ける用。結果は入れない)")
print(f"確かめ:組 b の元(両方 ○ ではなく、両方 ○ の入りでもない。最初の 1 回): {f(g2)} | 絵に選んだ 12 回: {f(g2.merge(o[o.g=='b'][['row','N']], on=['row','N']))} | 組 a の絵 24 回: {f(g.merge(o[o.g=='a'][['row','N']], on=['row','N']))}")
print("確かめ(dride21 の後で足した):境を、確かめる半年を除いた 3 つの半年のまん中で決め直す(8・12 時間後、最初に両方 ○ になった N)")
al = []; z8 = d[d.N.isin((8, 12))]
for k in HS:
    tr = z8[z8.h != k]; a, b = tr.run72_R.median(), tr.bw60.median(); te = z8[(z8.h == k) & (z8.run72_R <= a) & (z8.bw60 > b)].sort_values(["row", "N"]).groupby("row").head(1); al.append(te)
    print(f"  確かめる半年 {k}: 境 走り {a:.2f}・帯 {b:.0f} → {f(te)}")
al = pd.concat(al); print(f"  合わせて: {f(al)} | 重ならない {f(no(al))}")
