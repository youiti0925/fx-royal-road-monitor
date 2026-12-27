"""実験・後から分けただけ。One picture: daily candles, big legs as arrows, the 42 entries. python -B pic.py"""
import io, contextlib
from diag import *                                   # noqa: F401,F403
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
WHY = {"no_zone": "場所なし", "zone_never_reached": "届かず", "reached_no_m15_turn": "向き直りなし",
       "state_opposite": "向き逆", "zone_used_before_leg": "場所は使用済"}

with contextlib.redirect_stdout(io.StringIO()):
    W, d, T, L = main()
t = W.t
day = lambda mi: int(np.searchsorted(d["start"], t[mi], side="right") - 1)
date = pd.DatetimeIndex(d["end"]) + JST
o, h, l, c = (d[k] for k in "ohlc")
fig, axes = plt.subplots(4, 1, figsize=(24, 52), dpi=100)
fig.subplots_adjust(left=.045, right=.99, top=.915, bottom=.012, hspace=.11)
fig.text(.5, .998, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=34, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
fig.text(.5, .989, "実験・後から分けただけ　ドル円の大きい動きと、入った42回", ha="center", va="top", fontsize=40, weight="bold")
for n_, s_ in enumerate(['太い矢印＝大きい動き（後から見て分かる物）\u3000緑＝乗れた（取れた値幅がプラス）\u3000灰＝逃した', '矢印の文字＝「値幅 中 取れた分」か「値幅と逃した理由」\u3000（単位は pips。100pips＝1円）', '▲買いで入った\u3000▼売りで入った\u3000青＝勝ち\u3000赤＝負け', '場所なし＝待つ場所が作れていない\u3000届かず＝場所まで値が戻らない\u3000向き逆＝4時間足の向きが反対', '向き直りなし＝届いたが15分足で入る合図なし\u3000場所は使用済＝先に1回入って終わっていた', '損切り＝持っていたが取れなかった']):
    fig.text(.5, .9795 - .0085 * n_, s_, ha="center", va="top", fontsize=30)
edges = pd.to_datetime(["2022-02-11", "2022-08-01", "2023-02-01", "2023-08-01", "2024-02-02"])
for ax, s, e in zip(axes, edges[:-1], edges[1:]):
    i0, i1 = int(date.searchsorted(s)), int(date.searchsorted(e))
    k = np.arange(i0, i1)
    ax.vlines(k, l[i0:i1], h[i0:i1], color="#999", lw=1.5, zorder=1)
    ax.bar(k, np.maximum(np.abs(c - o), .03)[i0:i1], .65, np.minimum(o, c)[i0:i1],
           color=np.where(c[i0:i1] >= o[i0:i1], "white", "#bbbbbb"), edgecolor="#999", lw=1, zorder=2)
    lo, hi = l[i0:i1].min(), h[i0:i1].max(); R = hi - lo
    ax.set_xlim(i0 - 2, i1 + 2); ax.set_ylim(lo - .22 * R, hi + .22 * R)
    boxes = []
    fig.canvas.draw()
    for r in L.itertuples():
        a, b = day(r.i0), day(r.i1)
        mid = (a + b) / 2
        if not i0 <= mid < i1: continue
        got = r.captured_pips > 0
        col = "#0a8f3c" if got else "#777777"
        xa, xb = (a, b) if b > a else (a - .3, a + .3)
        ax.annotate("", xy=(xb, r.to_price), xytext=(xa, r.from_price), zorder=5,
                    arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.9", color=col, lw=6, alpha=.8, shrinkA=0, shrinkB=0))
        word = f"{r.pips}中{r.captured_pips}" if got else f"{r.pips} {'損切り' if r.trades_open else WHY[r.why_no_trade]}"
        sg = 1 if r.side == "up" else -1
        ym = (r.from_price + r.to_price) / 2
        # place the label above (up legs) or below (down legs) the arrow end, pushing away until free
        for step in range(40):
            direction_ = sg if step < 20 else -sg
            y = r.to_price + direction_ * R * (.03 + .033 * (step % 20))
            txt = ax.text(min(max(b, i0 + 4), i1 - 4), y, word, ha="center", va="center", fontsize=23, color=col, weight="bold",
                          bbox=dict(fc="white", ec=col, alpha=.93, pad=.25), zorder=8)
            bb = txt.get_window_extent(fig.canvas.get_renderer()).expanded(1.08, 1.2)
            inside = lo - .22 * R < y < hi + .22 * R
            if inside and not any(bb.overlaps(q) for q in boxes): break
            txt.remove()
        else:
            raise SystemExit("no room for label")
        boxes.append(bb)
        ax.plot([b, txt.get_position()[0]], [r.to_price, y], color=col, lw=1.2, alpha=.6, zorder=4)
    for x in T:
        a = day(x["i"])
        if i0 <= a < i1:
            ax.plot(a, x["entry"], "^" if x["side"] > 0 else "v", ms=19, color="#1560d0" if x["pips"] > 0 else "#e00000", mec="black", mew=1.5, zorder=10)
    first = [i for i in range(i0, i1) if i == i0 or date[i].month != date[i-1].month]
    ax.set_xticks(first, [f"{date[i].year}年{date[i].month}月" for i in first])
    ax.tick_params(labelsize=26); ax.grid(alpha=.25)
    ax.set_title(f"{date[i0]:%Y年%m月}〜{date[i1-1]:%Y年%m月}（日足）　縦は円", fontsize=32, loc="left")
fig.savefig(ROOT / "docs/research/round120/big_moves.png"); plt.close(fig)

n_in = {x[0] for x in enumerate(T, 1) if any(x[1]["side"] == (1 if r.side == "up" else -1) and x[1]["i"] < r.i1 and x[1]["j"] > r.i0 for r in L.itertuples())}
r = pd.read_csv(OUT / "tables/trades_with_columns.csv")
out = r[~r.no.isin(n_in)]
print("trades on a big leg", len(n_in), "not on any", len(out), round(out.pips.sum()))
g = r[(r.daily_vs_trade == "against") & (r.h4_swings_in_state == 1)]
print("against&swing1", len(g), int(g.win.sum()), round(g.pips.sum()), g.no.tolist())
print(r.groupby(["daily_vs_trade", "h4_swings_bin"]).pips.agg(["count", "sum"]))
print(r.sort_values("pips", ascending=False).head(6)[["no", "side", "pips", "daily_vs_trade", "h4_swings_in_state", "pos60", "chg20_vs_trade", "chg60_vs_trade"]].to_string(index=False))
nz = L[(L.trades_open == "") & (L.why_no_trade == "no_zone")]
print("no_zone: none>50", (nz.h4_none_pct > 50).sum(), "same>50", (nz.h4_same_pct > 50).sum(), "other", len(nz) - (nz.h4_none_pct > 50).sum() - (nz.h4_same_pct > 50).sum())
