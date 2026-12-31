"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。資料に入る値の数字は無く、AI の仮の形。
第 21 回:足を上げた形(日足の流れ・60 分足の押し。r21_follow_daily.py の表)の結果を AI 本人が 1 分足から出す(M615)。
先に LOOK_R21_BLIND_BY_DESIGNER.csv が 24 行ある事を確かめる。買いは Ask で入り Bid で降りる、売りは Bid で入り Ask で降りる。さらに費用 0.5 を引く。
同じ足なら損切りが先。最長 10 日(暦)。データの穴(週末を除く 12 時間以上の空き)に掛かった回は hole=○ の列。"""
import glob, sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"
k = pd.read_csv(R + "research_pdca/bb_playbook/LOOK_R21_BLIND_BY_DESIGNER.csv", comment="#")
if len(k) != 24 or set(k.enter) - {"yes", "no"} or k.seen.nunique() != 24: sys.exit("先に絵 24 枚の答えを書く")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m[m[tc] < "2024-02-01"].sort_values(tc).reset_index(drop=True)
T, BH, BL, BC, AH, AL, AC = m[tc].values, m.BidHigh.values, m.BidLow.values, m.BidClose.values, m.AskHigh.values, m.AskLow.values, m.AskClose.values
gap = np.diff(T).astype("timedelta64[m]").astype(int); wd = pd.DatetimeIndex(T[:-1]).dayofweek; HOLE = np.where((gap > 720) & ~((wd == 4) & (gap < 3200)))[0]
e = pd.read_csv(R + "research_pdca/bb_playbook/tables/r21_entries.csv", comment="#")
def run(q, tg):
    sg = 1 if q.side == "buy" else -1; t0 = pd.Timestamp(q.entry_utc); i = np.searchsorted(T, np.datetime64(t0)); j = np.searchsorted(T, np.datetime64(t0 + pd.Timedelta(days=10)))
    H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC); hole = "○" if ((HOLE >= i) & (HOLE < j)).any() else "×"
    if (tg - q.entry) * sg <= 0: return np.nan, 0, hole
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - q.stop) * sg <= 0: return (q.stop - q.entry) * sg * 100 - .5, (x - i) / 60, hole
        if ((H[x] if sg == 1 else L[x]) - tg) * sg >= 0: return (tg - q.entry) * sg * 100 - .5, (x - i) / 60, hole
    return (C[j - 1] - q.entry) * sg * 100 - .5, (j - i) / 60, hole
for n in "abc":
    r = [run(q, getattr(q, "target_" + n)) for q in e.itertuples()]; e["res_" + n] = [x[0] for x in r]; e["hours_" + n] = [x[1] for x in r]; e["hole"] = [x[2] for x in r]
p = pd.read_csv(R + "research_pdca/bb_playbook/tables/r21_pics.csv", comment="#").merge(e, on="row"); p["enter"] = p.picture.map(k.set_index("picture").enter)
print(p[["picture", "entry_jst", "side", "enter", "stop_pips", "pips_b", "res_b", "hours_b", "res_a", "res_c", "hole"]].round(1).to_string(index=False))
for v, g in p.groupby("enter"): print(f"{v}: {len(g)} 枚 | b 勝 {(g.res_b>0).sum()} 負 {(g.res_b<=0).sum()} {g.res_b.sum():+.0f} | a {g.res_a.sum():+.0f} | c {g.res_c.sum():+.0f}")
t = pd.to_datetime(e.entry_utc); e["h"] = np.select([t < "2022-08-01", t < "2023-02-01", t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def show(lab, z):
    print(f"{lab}({int(z.sum())} 回)")
    for n in "abc":
        ok = z & (e["ok2x_" + n] == "○") & e["res_" + n].notna(); c = "res_" + n
        print(f"  利確 {n} が 2 倍以上 {int(ok.sum())} 回: " + " | ".join(f"{h} {len(g)} 回 {(g[c]>0).mean():.0%} {g[c].sum():+.0f}" for h, g in e[ok].groupby("h")) + f" | 合計 {e[ok][c].sum():+.0f} 1 回 {e[ok][c].mean():+.1f} 勝率 {(e[ok][c]>0).mean():.0%}")
W = e.with_trend == "○"; NH = e.hole == "×"
show("全部", e.row > 0); show("流れと同じ向き", W); show("流れと同じ向き・穴に掛からない", W & NH); show("流れと同じ向き・買い", W & (e.side == "buy")); show("流れと同じ向き・売り", W & (e.side == "sell"))
show("流れと同じ向き・4 時間足の平均も同じ", W & (e.h4_ma21_same == "○")); show("流れと同じ向き・週足も同じ", W & (e.week_ma20_same == "○")); show("流れと同じ向き・入る値が 60 分足の真ん中の線の流れ側", W & (e.entry_from_h1mid_pips > 0)); show("流れと同じ向き・日足 2σ の外", W & (e.outside_d_2s == "○"))
show("流れと同じ(閉じた足だけの版)", e.with_trend_closed == "○"); show("それ以外(流れ無し・逆)", ~W)
e.to_csv(R + "research_pdca/bb_playbook/tables/r21_check_by_designer.csv", index=False)
# 重ならない数え方:1 つ持っている間は次に入らない(時刻の順)。流れと同じ向きだけ。
print("重ならない数え方(流れと同じ向き、1 つ持っている間は入らない):")
for n in "abc":
    c = "res_" + n; z = e[W & (e["ok2x_" + n] == "○") & e[c].notna()].copy(); z["t"] = pd.to_datetime(z.entry_utc); z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); keep = []
    for q in z.itertuples():
        if q.t >= free: keep.append(q.Index); free = q.t + pd.Timedelta(hours=getattr(q, "hours_" + n))
    z = z.loc[keep]; cum = z[c].cumsum(); dd = (cum - cum.cummax()).min()
    print(f"  利確 {n}: {len(z)} 回 " + " | ".join(f"{h} {len(g)} 回 {(g[c]>0).mean():.0%} {g[c].sum():+.0f}" for h, g in z.groupby("h")) + f" | 合計 {z[c].sum():+.0f} 勝率 {(z[c]>0).mean():.0%} 1 回 {z[c].mean():+.1f} 続けて負けた最大 {dd:.0f} pips 損切りの真ん中 {z.stop_pips.median():.0f} 持つ時間の真ん中 {z['hours_'+n].median():.0f} 時間")
# 後から足した下調べ(結果の絵 8 枚を見た後。D02・D03・D04・D21 は損切りに数 pips 掛かってから利確の向きへ大きく動いた):損切りの幅だけ k 倍にする。利確は同じ。
# この損切りを描いた絵は見ていない。利確が新しい損切りの 2 倍以上の回だけ。重ならない数え方。
def run2(q, tg, st):
    sg = 1 if q.side == "buy" else -1; t0 = pd.Timestamp(q.entry_utc); i = np.searchsorted(T, np.datetime64(t0)); j = np.searchsorted(T, np.datetime64(t0 + pd.Timedelta(days=10))); H, L, C = (BH, BL, BC) if sg == 1 else (AH, AL, AC)
    for x in range(i, j):
        if ((L[x] if sg == 1 else H[x]) - st) * sg <= 0: return (st - q.entry) * sg * 100 - .5, (x - i) / 60
        if ((H[x] if sg == 1 else L[x]) - tg) * sg >= 0: return (tg - q.entry) * sg * 100 - .5, (x - i) / 60
    return (C[j - 1] - q.entry) * sg * 100 - .5, (j - i) / 60
print("損切りの幅を k 倍(流れと同じ向き、重ならない数え方、利確が新しい損切りの 2 倍以上):")
for n in "bc":
    for kk in (1, 2, 3, 4):
        z = e[W].copy(); sgn = np.where(z.side == "buy", 1, -1); z["st2"] = z.entry - sgn * kk * (z.entry - z.stop).abs(); tg = z["target_" + n]; z = z[((tg - z.entry) * sgn * 100) >= 2 * kk * z.stop_pips]
        z["t"] = pd.to_datetime(z.entry_utc); z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); out = []
        for q in z.itertuples():
            if q.t < free: continue
            r, hh = run2(q, getattr(q, "target_" + n), q.st2); out.append((q.h, r)); free = q.t + pd.Timedelta(hours=hh)
        o = pd.DataFrame(out, columns=["h", "r"]); cum = o.r.cumsum()
        print(f"  利確 {n}・損切り {kk} 倍: {len(o)} 回 " + " | ".join(f"{h} {len(g)} 回 {(g.r>0).mean():.0%} {g.r.sum():+.0f}" for h, g in o.groupby("h")) + f" | 合計 {o.r.sum():+.0f} 勝率 {(o.r>0).mean():.0%} 続けて負けた最大 {(cum-cum.cummax()).min():.0f}")
