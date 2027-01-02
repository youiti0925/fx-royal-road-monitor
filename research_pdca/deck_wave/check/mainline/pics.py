"""round71 と同じ母数(本筋・深さ78.6%以下・型20%以上・型の入りだけ)から、点検役のくじ(乱数2071)で12枚。1場面1枚。round71 に出た場面は除く。自分の描き方。判断の足まで。
使い方: python pics.py 作業フォルダ(count.py の後)"""
from part import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib import font_manager
font_manager.fontManager.addfont("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"); plt.rcParams.update({"font.family": "WenQuanYi Zen Hei", "font.size": 12, "axes.unicode_minus": False})
TMP = Path(sys.argv[1]); X = pickle.load(open(TMP / "x10.pkl", "rb")); W = M.World(str(TMP)); L0 = W.F["M15"]
d = main(pd.concat([X[k, l] for k in SRC for l in LADS[:2]])); pat = d[~d.method.isin(["line_htf", "slant_ret"])]; p = pat[(pat.hc <= .786) & (pat["size"] >= .2)].drop_duplicates(["side", "time"]).reset_index(drop=True); print("母数", len(p), "場面", len(p.drop_duplicates(["side", "opp"])))
def tilt(q):
    q = q[q.pattern == "IHS"]; r = []
    for x in q.itertuples(): b = W.V[1 if x.side == "long" else -1, "M15"]; P = b.h[int(x.top_i)] - b.l[int(x.low_i)]; r.append(abs(b.h[int(x.p_N2)] - b.h[int(x.p_N)]) / (x.size_text * P))
    return np.array(r)
for nm, q in (("本筋の三尊", pat.drop_duplicates(["side", "time"])), ("母数の三尊", p)): t = tilt(q); print(nm, len(t), "首の2点の高低差÷頭の高さ 真ん中", round(np.median(t), 2), "0.5超", round((t > .5).mean(), 2), "1超", round((t > 1).mean(), 2))
shown = [("long", "2024-10-16 08:45"), ("long", "2022-01-28 17:45"), ("short", "2025-04-23 06:45"), ("short", "2023-12-05 05:30"), ("short", "2025-04-14 22:30"), ("long", "2022-04-14 06:00"), ("short", "2023-07-18 04:45"), ("short", "2025-03-11 21:00"), ("short", "2023-02-08 06:45"), ("short", "2024-08-20 12:30")]
for s, t in shown:
    x = p[(p.side == s) & (p.time.astype(str).str[:16] == t)].iloc[0]; e = int(x.i); v = W.V[1 if s == "long" else -1, "M15"]; a = int(x.p_A if x.src == "元" else min(x.q_h1, x.q_l1)); sg = 1 if s == "long" else -1
    print(s, t, "入る=その足の終値", abs(x.entry - L0.c[e]) < 2e-5, "損切りは型の外", sg * x.stop < v.l[e], "利確=押しの始まり", abs(sg * x.target - v.h[int(x.top_i)]) < 2e-5, "| 首の傾き", tilt(pd.DataFrame([x])).round(2), "大きさ", round(x["size"], 2), "深さ", round(x.hc, 2))
opp = {(s, p[(p.side == s) & (p.time.astype(str).str[:16] == t)].opp.iloc[0]) for s, t in shown}; one = p.drop_duplicates(["side", "opp"]); one = one[[k not in opp for k in zip(one.side, one.opp)]].reset_index(drop=True); P = one.iloc[np.random.default_rng(2071).choice(len(one), 12, replace=False)].reset_index(drop=True); P["tilt"] = [t[0] if len(t := tilt(P.iloc[[i]])) else np.nan for i in range(12)]
print(P[["src", "lad", "side", "time", "etype", "pattern", "rr_top", "size", "hc", "wick", "D", "tilt"]].round(2).to_string())
def bars(ax, b, u): up = b.c[u] >= b.o[u]; ax.vlines(u, b.l[u], b.h[u], color="#777", lw=.8); ax.bar(u, np.abs(b.c[u] - b.o[u]), .7, np.minimum(b.o[u], b.c[u]), color=np.where(up, "#9cc", "#444"), edgecolor="#444", lw=.5)
for k in range(2):
    fig, axs = plt.subplots(3, 6, figsize=(30, 19), gridspec_kw=dict(height_ratios=[1, 1, 2.2]))
    for c in range(6):
        x = P.iloc[6 * k + c]; s = 1 if x.side == "long" else -1; e = int(x.i); T = L0.end[e]
        for r, tf in enumerate(("D", "H4")): b = W.F[tf]; j = int(np.searchsorted(b.end, T, side="right")); bars(axs[r, c], b, np.arange(max(0, j - 80), j)); axs[r, c].set_title(f"{6 * k + c + 1}番 {'日足' if tf == 'D' else '4時間足'} 向き {dict([(1, '同じ'), (0, '不明'), (-1, '逆')])[int(x[tf])]}")
        ax = axs[2, c]; hi, lo = (L0.h, L0.l) if s > 0 else (L0.l, L0.h); a = int(x.p_A if x.src == "元" else min(x.q_h1, x.q_l1)); f = max(0, min(int(x.top_i), a) - 10, e - 220); bars(ax, L0, np.arange(f, e + 1)); ln = lambda p_, q, v, i: v[p_] + (v[q] - v[p_]) / (q - p_) * (i - p_) if q != p_ else np.full(len(i), v[p_])
        if x.src == "元":
            n = int(x.p_N); n2 = int(x.p_N2) if x.pattern == "IHS" else n; z = np.array([a, e]); ax.plot(z, ln(n, n2, hi, z), color="#1458c8", lw=2.5); q = [a, int(x.p_Hd), int(x.p_R)] if x.pattern == "IHS" else [a, int(x.p_R)]; ax.plot(q, lo[q], "o", color="#e08000", ms=8)
        else:
            for u, w, v in ((int(x.q_h1), int(x.q_h2), hi), (int(x.q_l1), int(x.q_l2), lo)): z = np.array([u, e]); ax.plot(z, ln(u, w, v, z), color="#1458c8", lw=2.5)
        for v, col, nm in ((x.entry, "k", "入"), (x.stop, "#c00", "損"), (x.target, "#080", "利")): ax.hlines(v, e - (e - f) * .15, e + (e - f) * .06, color=col, lw=2, ls="--"); ax.text(e + (e - f) * .07, v, nm, color=col, va="center")
        ax.set_title(f"{'買い' if s > 0 else '売り'} {x.src} {x.pattern} {x.etype}\n{str(x.time)[:16]} UTC 利{x.rr_top:.1f}倍")
        for q in axs[:, c]: q.set_xticks([]); q.set_yticks([])
    fig.tight_layout(); fig.savefig(HERE / f"mine12_{k + 1}.png", dpi=62); plt.close(fig)
