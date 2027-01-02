"""15分>1分の入り(反転+線、今の首、機会の最初の1回、しぼり無し)から、点検役のくじ(乱数2068)で12枚。判断の足まで。使い方: python pics.py 作業フォルダ"""
from build import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"); plt.rcParams.update({"font.family": "WenQuanYi Zen Hei", "font.size": 11, "axes.formatter.useoffset": False, "axes.unicode_minus": False})
m, F, ST = get(TMP); L, H = F["M1"], F["M15"]; d = pd.read_pickle(TMP / "M15-M1_now.pkl"); d = d[d.ok].sort_values(["time", "ladder", "method", "etype"], kind="stable").drop_duplicates(["side", "time"]).drop_duplicates(["side", "opp"]).reset_index(drop=True)
P = d.iloc[np.random.default_rng(2068).choice(len(d), 12, replace=False)]; print("母数", len(d), P[["side", "time", "etype", "pattern"]].to_string())
def bar(ax, b, u, x0): ax.vlines(u - x0, b.l[u], b.h[u], color="#444", lw=1); ax.hlines(b.c[u], u - x0, u - x0 + .45, color="#444", lw=.9)
for k in range(2):
    fig, axs = plt.subplots(2, 6, figsize=(30, 13), gridspec_kw=dict(height_ratios=[1, 2.2]))
    for c, x in enumerate(P.iloc[6 * k:6 * k + 6].itertuples()):
        s = 1 if x.side == "long" else -1; e = int(x.i); hi, lo = (L.h, L.l) if s > 0 else (L.l, L.h); j = int(np.searchsorted(H.end, L.end[e], side="right")) - 1; u = np.arange(j - 79, j + 1); bar(axs[0, c], H, u, u[0]); q = int(np.searchsorted(H.t, L.t[int(x.top)], side="right")) - 1
        axs[0, c].axvspan(max(0, min(q, j) - u[0]), 79.5, color="#f2d27a", alpha=.35); axs[0, c].set_title(f"{6 * k + c + 1}  15分足 向き {'上' if s > 0 else '下'}"); ax = axs[1, c]; A = int(x.brk if x.pattern == "LINE" and x.brk == x.brk else x.p_A) if x.pattern != "LINE" else int(x.top); a0 = max(0, A - 60); u = np.arange(a0, e + 1); bar(ax, L, u, a0)
        if x.pattern != "LINE":
            p = [int(x.p_A), int(x.p_N)] + ([int(x.p_Hd), int(x.p_N2)] if x.pattern == "IHS" else []) + [int(x.p_R)]; y = [hi[i] if w % 2 else lo[i] for w, i in enumerate(p)]; t = int(x.brk); g = (y[3] - y[1]) / (p[3] - p[1]) if len(p) == 5 else 0; z = np.array([p[0], t])
            ax.plot(z - a0, y[1] + g * (z - p[1]), color="#1f6fd0", lw=2); ax.plot(np.r_[p, t] - a0, y + [L.c[t]], color="#e08000", lw=1.7, marker="o", ms=4)
        n = e - a0
        for v, col, nm in ((x.entry, "#008a3a", "入る"), (x.stop, "#c00000", "損切り"), (x.target, "#6a3fb5", "利確")): ax.hlines(v, .93 * n, 1.05 * n, color=col, lw=2.5); ax.text(1.07 * n, v, nm, color=col, va="center")
        ax.set_xlim(-2, 1.22 * n); ax.set_title(f"{'買い' if s > 0 else '売り'} {dict(IHS='三尊・逆三尊', DB='二番底・天井', LINE='抜けた線に戻る')[x.pattern]} {'抜け' if x.etype == 'break' else '戻り'}\n{x.time + pd.Timedelta('9h'):%Y-%m-%d %H:%M} 損{x.stop_w * 100:.1f}pips 差の{x.stop_w / x.spread if x.spread > 1e-9 else 0:.0f}倍 利{x.rr:.1f}倍")
    fig.tight_layout(); fig.savefig(Path(__file__).resolve().parent / f"mine12_{k + 1}.png", dpi=62); plt.close(fig)
