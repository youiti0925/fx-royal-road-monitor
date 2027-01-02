"""ボリンジャー第 41 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
後から 1 本ずつ列を選ぶのをやめる。4 つの半年のうち 3 つで「○ の時に勝つ列」を選び、残り 1 つの半年で当たるかを見る(4 通り回す)。
回:合図の N 時間後に入る・損切り A・2 倍以上(今までと同じ)。列:入る前の場面 16 本(r38)+ 待つ間の道のり 9 本(r36)+ 今の位置 pos_R。
選び方(AI の仮の決め方。先に決めて動かさない):選ぶ 3 つの半年で、列ごとにまん中で 2 つに分け、勝率の差が 15 点以上ある列だけ取り、勝つ側を ○ とする。
確かめる半年では、同じ境で ○ を数え、○ が取った列の半分より多い回を「入る」とする。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
d = pd.concat([pd.read_csv(B + "r33_late.csv", comment="#"), pd.read_csv(B + "r35_late.csv", comment="#")]).drop(columns=["mfe_R", "mae_R"], errors="ignore"); d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].copy()
c = pd.read_csv(B + "r38_context.csv", comment="#").drop(columns=["side", "signal_utc", "d_slope20"]); pth = pd.read_csv(B + "r36_path.csv", comment="#").drop(columns="pos_R")
d = d.merge(c, on="row", how="left").merge(pth, on=["row", "N"], how="left"); cols = [x for x in list(c.columns) + list(pth.columns) + ["pos_R"] if x not in ("row", "N") and pd.api.types.is_numeric_dtype(d[x])]
d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["p"] = (d.out_price_A - d.late_price) * d.sg * 100 - 0.5; d["w"] = d.p > 0; d["t"] = pd.to_datetime(d.late_utc)
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def f(a): return f"{len(a):>3} 回 {a.w.sum():>2} 勝 {(~a.w).sum():>2} 敗 {a.w.mean():>4.0%} {a.p.sum():>+6.0f}" if len(a) else "  0 回" + " " * 24
def no(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_A)
    return z.loc[k]
print(f"列 {len(cols)} 本: {' '.join(cols)}")
for N in (2, 4, 6, 12):
    z = d[d.N == N]; yes, non = [], []; print(f"\n=== {N} 時間後:全部 {f(z)} | 重ならない {f(no(z))} ===")
    for hold in HS:
        tr, te = z[z.h != hold], z[z.h == hold]; pick = []
        for k in cols:
            th = tr[k].median(); lo, hi = tr[tr[k] <= th], tr[tr[k] > th]
            if len(lo) >= 5 and len(hi) >= 5 and abs(hi.w.mean() - lo.w.mean()) >= 0.15: pick.append((k, th, hi.w.mean() > lo.w.mean()))
        sc = sum(((te[k] > th) == up).astype(int) for k, th, up in pick) if pick else pd.Series(0, index=te.index)
        a, b = te[sc > len(pick) / 2], te[sc <= len(pick) / 2]; yes.append(a); non.append(b)
        print(f"  確かめ {hold}(選んだ列 {len(pick)} 本: {' '.join(k for k, _, _ in pick)[:90]})| 入る {f(a)} | 入らない {f(b)}")
    Y, Nn = pd.concat(yes), pd.concat(non); print(f"  4 つ合わせて | 入る {f(Y)}(重ならない {f(no(Y))})| 入らない {f(Nn)}")
