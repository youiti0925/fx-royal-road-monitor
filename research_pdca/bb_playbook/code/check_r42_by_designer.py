"""ボリンジャー第 42 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
第 41 回の続き。「合図の後、条件がそろうまで待ち、そろった最初の時刻に入る」(所有者の決まり 29:切り替わった事を確かめてから入る、に当たる形)。
合図ごとに、1・2・3・4・6・8・12・24 時間後の順に見る。その時刻で、まだ切られておらず・2 倍以上あり・○ が半分より多ければ、そこで入る(1 合図 1 回)。
○ の列と境は、確かめる半年を除いた 3 つの半年で、その待ち時間ごとに選ぶ(第 41 回と同じ決め方:まん中で分けて勝率の差 15 点以上)。損切り A・費用 0.5。
比べる物:同じ合図に「最初に 2 倍以上ある時刻で、○ を見ずに入る」。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1"); NS = (1, 2, 3, 4, 6, 8, 12, 24)
d = pd.concat([pd.read_csv(B + "r33_late.csv", comment="#"), pd.read_csv(B + "r35_late.csv", comment="#")]).drop(columns=["mfe_R", "mae_R"], errors="ignore"); d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2) & d.N.isin(NS)].copy()
c = pd.read_csv(B + "r38_context.csv", comment="#").drop(columns=["side", "signal_utc", "d_slope20"]); pth = pd.read_csv(B + "r36_path.csv", comment="#").drop(columns="pos_R")
d = d.merge(c, on="row", how="left").merge(pth, on=["row", "N"], how="left"); cols = [x for x in list(c.columns) + list(pth.columns) + ["pos_R"] if x not in ("row", "N") and pd.api.types.is_numeric_dtype(d[x])]
d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["p"] = (d.out_price_A - d.late_price) * d.sg * 100 - 0.5; d["w"] = d.p > 0; d["t"] = pd.to_datetime(d.late_utc); d["ts"] = pd.to_datetime(d.signal_utc)
d["h"] = np.select([d.ts < "2022-08-01", d.ts < "2023-02-01", d.ts < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def f(a): return f"{len(a):>3} 回 {a.w.sum():>2} 勝 {(~a.w).sum():>2} 敗 {a.w.mean():>4.0%} {a.p.sum():>+6.0f}" if len(a) else "  0 回" + " " * 24
def no(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_A)
    return z.loc[k]
d["vote"] = False
for hold in HS:
    for N in NS:
        tr, te = d[(d.h != hold) & (d.N == N)], d[(d.h == hold) & (d.N == N)]; pick = []
        for k in cols:
            th = tr[k].median(); lo, hi = tr[tr[k] <= th], tr[tr[k] > th]
            if len(lo) >= 5 and len(hi) >= 5 and abs(hi.w.mean() - lo.w.mean()) >= 0.15: pick.append((k, th, hi.w.mean() > lo.w.mean()))
        if pick and len(te): d.loc[te.index, "vote"] = sum(((te[k] > th) == up).astype(int) for k, th, up in pick) > len(pick) / 2
first = d.sort_values("N").groupby("row").head(1); v = d[d.vote].sort_values("N").groupby("row").head(1)
print(f"合図 {d.row.nunique()} 個(どこかの時刻で 2 倍以上あった物)")
print("○ を見ずに最初の時刻で入る  : " + f(first) + " | 重ならない " + f(no(first)) + " | 半年(重ならない) " + " ".join(f"{no(first[first.h==x]).p.sum():+.0f}" for x in HS))
print("○ がそろった最初の時刻で入る: " + f(v) + " | 重ならない " + f(no(v)) + " | 半年(重ならない) " + " ".join(f"{no(v[v.h==x]).p.sum():+.0f}" if len(v[v.h==x]) else "0" for x in HS) + f" | 損切りのまん中 {v.stop_pips_A.median():.0f}")
print("  半年ごと(重ならない): " + " / ".join(f"{x} {f(no(v[v.h==x]))}" for x in HS))
print("  入った時刻の内訳: " + " ".join(f"{n}h:{(v.N==n).sum()}" for n in NS)); r = d[~d.row.isin(v.row)].sort_values("N").groupby("row").head(1); print("  一度もそろわなかった合図(最初の時刻で入ったとしたら): " + f(r))
# 次の回(第 43 回)で絵を先に読むための行の一覧。そろった 56 回から 30、そろわなかった 38 回から 18 を、時刻の順に等間隔で取る。結果は入れない。
def ev(z, n): z = z.sort_values("t").reset_index(drop=True); return z.iloc[np.unique(np.linspace(0, len(z) - 1, n).round().astype(int))]
o = pd.concat([ev(v, 30).assign(g="a"), ev(r, 18).assign(g="b")]).sort_values("t")[["row", "N", "g"]]; o.to_csv(B + "r43_rows.csv", index=False); print(f"r43_rows.csv {len(o)} 行")
