import json, pickle
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from algos import *
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf")
plt.rcParams.update({"font.family": "IPAPGothic", "axes.edgecolor": "#cccccc", "axes.labelcolor": "#666666", "xtick.color": "#666666",
                     "ytick.color": "#666666", "text.color": "#191919", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#eeeeee", "grid.linewidth": 0.6, "figure.facecolor": "white", "axes.facecolor": "white"})
BLUE, ORANGE, AQUA, VIOLET, RED = "#257de0", "#f47230", "#00b894", "#6a4ce2", "#ec4647"
B_L, B_M, B_D = "#84b9f3", "#257de0", "#0e3d7e"
OUT = "/tmp/claude-0/s/297670254253/scratchpad/wave_study/"
t, o, h, l, c = load(); n = len(c); atr = wilder_atr(h, l, c)
R = json.load(open("results.json"))["R"]

def candles(ax, a, b):
    for i in range(a, b):
        ax.plot([i, i], [l[i], h[i]], color="#9c9c9c", lw=0.8, zorder=1)
        up = c[i] >= o[i]
        y0, y1 = min(o[i], c[i]), max(o[i], c[i])
        if y1 - y0 < 1e-7: ax.plot([i - 0.3, i + 0.3], [y0, y0], color="#666666", lw=0.8, zorder=2)
        else: ax.add_patch(plt.Rectangle((i - 0.3, y0), 0.6, y1 - y0, facecolor="white" if up else "#666666", edgecolor="#666666", lw=0.6, zorder=2))
    ax.set_xlim(a - 1, b)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.4f}"))

def skel(ax, piv, a, b, color, lw=2, ms=36, label=None, connect=True, z=5):
    """piv: list of (idx, kind, price). Draw polyline + high(v)/low(^) markers inside [a,b)."""
    p = [x for x in piv if a - 40 <= x[0] < b + 40]
    if connect and p: ax.plot([x[0] for x in p], [x[2] for x in p], color=color, lw=lw, zorder=z, label=label, solid_joinstyle="round")
    hi = [x for x in p if x[1] > 0 and a <= x[0] < b]; lo = [x for x in p if x[1] < 0 and a <= x[0] < b]
    ax.scatter([x[0] for x in hi], [x[2] for x in hi], marker="v", s=ms, color=color, edgecolors="white", linewidths=0.8, zorder=z + 1)
    ax.scatter([x[0] for x in lo], [x[2] for x in lo], marker="^", s=ms, color=color, edgecolors="white", linewidths=0.8, zorder=z + 1)
    return len(hi) + len(lo)

E3 = lambda ev: [(e[1], e[2], e[3]) for e in ev]
repo_full = None
def repo_window(a, b):
    """what the app does: pivots on the visible window with window ATR"""
    win_atr = float(np.mean(atr[a:b]))
    return [(a + i, kd, p, sc) for (i, kd, p, sc) in repo_pivots(h[a:b], l[a:b], win_atr)]
zz2 = E3(zigzag_atr(h, l, c, atr, 2.0)[0])
fr3 = E3(fractal(h, l, 3, strict=False))
dc3 = E3(directional_change(c, 0.0003)[0])
pipk = pip_threshold(c, 2.0 * float(np.median(atr)))
pipv = [(i, 0, c[i]) for i in pipk]
H = hierarchical(h, l, c, atr, (1.5, 3.0, 6.0)); HE = [E3(x) for x in H]

WINS = [(190, 340, "205-325"), (395, 545, "410-530"), (600, 750, "615-735"), (805, 955, "820-940")]
paths = []
for k, (a, b, nm) in enumerate(WINS, 1):
    fig, axs = plt.subplots(6, 1, figsize=(15, 21), sharex=True)
    fig.suptitle(f"波形認識アルゴリズム比較  EUR/USD M5  バー番号 {a}–{b}（確認済み区間 {nm} 付近）  {t[a][:16]} → {t[b-1][:16]} UTC\n▼=高値ピボット ▲=安値ピボット　線=スケルトン", fontsize=13, y=0.995)
    ax = axs[0]; candles(ax, a, b)
    rp = repo_window(a, b)
    ax.plot([x[0] for x in rp], [x[2] for x in rp], color=ORANGE, lw=1.4, zorder=5)
    for sc, s in (("micro", 14), ("swing", 40), ("major", 80)):
        q = [x for x in rp if x[3] == sc]
        ax.scatter([x[0] for x in q if x[1] > 0], [x[2] for x in q if x[1] > 0], marker="v", s=s, color=ORANGE, edgecolors="white", linewidths=0.7, zorder=6)
        ax.scatter([x[0] for x in q if x[1] < 0], [x[2] for x in q if x[1] < 0], marker="^", s=s, color=ORANGE, edgecolors="white", linewidths=0.7, zorder=6)
    ax.set_title(f"(a) 現行リポジトリ方式  pivots_v2（±2/±5/±10本フラクタル, 同値OK）  ピボット {len(rp)}個（マーカー大=major, 中=swing, 小=micro）", loc="left", fontsize=11)
    ax = axs[1]; candles(ax, a, b); m = skel(ax, fr3, a, b, VIOLET, lw=1.4)
    ax.set_title(f"(d) フラクタル N=3（同値は先着）  ピボット {m}個  ※高値・安値が交互にならない", loc="left", fontsize=11)
    ax = axs[2]; candles(ax, a, b); m = skel(ax, zz2, a, b, BLUE)
    ax.set_title(f"(c) ATR適応ジグザグ  反転しきい値 = 2.0×ATR(14)  ピボット {m}個  （固定pipジグザグ(b)も同じ形の仲間）", loc="left", fontsize=11)
    ax = axs[3]; candles(ax, a, b); m = skel(ax, dc3, a, b, AQUA)
    ax.set_title(f"(e) Directional Change  θ=0.03%（終値ベース）  ピボット {m}個", loc="left", fontsize=11)
    ax = axs[4]; candles(ax, a, b)
    q = [x for x in pipv if a - 40 <= x[0] < b + 40]
    ax.plot([x[0] for x in q], [x[2] for x in q], color=RED, lw=1.8, zorder=5)
    q2 = [x for x in q if a <= x[0] < b]; ax.scatter([x[0] for x in q2], [x[2] for x in q2], marker="o", s=26, color=RED, edgecolors="white", linewidths=0.8, zorder=6)
    ax.set_title(f"(f) PIP / RDP（垂直距離, ε=2×ATR中央値, 終値）  点 {len(q2)}個  ※全データを見てから引く方式＝リアルタイムでは描き直しが発生", loc="left", fontsize=11)
    ax = axs[5]; candles(ax, a, b)
    m0 = skel(ax, HE[0], a, b, B_L, lw=1.0, ms=14, label="小波 k=1.5")
    m1 = skel(ax, HE[1], a, b, B_M, lw=2.0, ms=40, label="中波 k=3", z=7)
    m2 = skel(ax, HE[2], a, b, B_D, lw=3.2, ms=90, label="大波 k=6", z=9)
    ax.legend(loc="upper left", frameon=False, ncol=3, fontsize=10)
    ax.set_title(f"(g) 階層ジグザグ（推奨）  小 {m0} / 中 {m1} / 大 {m2}個  大波の点は必ず中波の点、中波の点は必ず小波の点", loc="left", fontsize=11)
    axs[-1].set_xlabel("バー番号（experiment_7day.json の通し番号）")
    fig.tight_layout(rect=(0, 0, 1, 0.975))
    p = OUT + f"0{k}_compare_window_{nm}.png"; fig.savefig(p, dpi=95); plt.close(fig); paths.append(p)

# 05: recommended with confirmation timing
fig, axs = plt.subplots(2, 2, figsize=(18, 11))
fig.suptitle("推奨: 階層ジグザグ（中波 k=3×ATR）と「確定した瞬間」  ▼▲=波の頂点・底、点線の先の◆=その頂点が確定したバー（ここで初めてアプリは使える）", fontsize=13)
for ax, (a, b, nm) in zip(axs.ravel(), WINS):
    a2, b2 = a + 15, b - 15
    candles(ax, a2, b2); skel(ax, HE[0], a2, b2, B_L, lw=1.0, ms=12); skel(ax, HE[1], a2, b2, B_M, lw=2.0, ms=46, z=7)
    for e in H[1]:
        if a2 <= e[1] < b2 and e[0] < b2:
            ax.plot([e[1], e[0]], [e[3], c[e[0]]], color=ORANGE, lw=1.0, ls=":", zorder=8)
            ax.scatter([e[0]], [c[e[0]]], marker="D", s=22, color=ORANGE, edgecolors="white", linewidths=0.7, zorder=9)
    ax.set_title(f"バー {a2}–{b2}", loc="left", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.96))
p = OUT + "05_recommended_confirmation_lag.png"; fig.savefig(p, dpi=95); plt.close(fig); paths.append(p)

# 06: overview full series
fig, axs = plt.subplots(2, 1, figsize=(18, 10))
half = n // 2
for ax, (a, b) in zip(axs, ((0, half), (half, n))):
    ax.plot(np.arange(a, b), c[a:b], color="#9c9c9c", lw=0.8, zorder=1)
    skel(ax, HE[1], a, b, B_M, lw=1.6, ms=14, label="中波 k=3"); skel(ax, HE[2], a, b, B_D, lw=3.0, ms=60, label="大波 k=6", z=8)
    ax.set_xlim(a, b); ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.4f}"))
    for (wa, wb, nm) in WINS:
        if wa >= a and wb <= b: ax.axvspan(wa + 15, wb - 15, color="#f4f4f4", zorder=0); ax.text(wa + 17, ax.get_ylim()[1], nm, va="top", fontsize=9, color="#666666")
    if a < 1283 < b: ax.axvline(1283, color="#666666", lw=0.8, ls="--"); ax.text(1284, ax.get_ylim()[0], " 週末ギャップ", fontsize=9, color="#666666", va="bottom")
axs[0].legend(loc="upper left", frameon=False, ncol=2)
axs[0].set_title("全1357本の俯瞰: 終値（灰）+ 階層ジグザグ 中波・大波   灰色帯=以前レビューした区間", loc="left", fontsize=12)
axs[1].set_xlabel("バー番号")
fig.tight_layout(); p = OUT + "06_overview_full_series_hierarchy.png"; fig.savefig(p, dpi=95); plt.close(fig); paths.append(p)

# 07: trade-off count vs lag
fig, ax = plt.subplots(figsize=(11, 7))
fam = [("c_zz_atr", "ATRジグザグ (k=1…6)", BLUE, "o"), ("b_zz_fixed", "固定pipジグザグ (3…12pip)", ORANGE, "s"), ("e_dc", "Directional Change", AQUA, "^"),
       ("d_fractal_N", "フラクタル (N=2…8)", VIOLET, "D"), ("f_", "PIP/RDP（実効ラグ）", RED, "X")]
for pre, lab, col, mk in fam:
    ks = [k for k in R if k.startswith(pre) and "lag_mean" in R[k] and not (pre == "d_fractal_N" and k.endswith("_tie"))]
    ks.sort(key=lambda k: -R[k]["per100"])
    ax.plot([R[k]["per100"] for k in ks], [R[k]["lag_mean"] for k in ks], color=col, lw=2, marker=mk, ms=8, markeredgecolor="white", label=lab)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("100本あたりのスイング点数（多い=細かい波まで拾う）"); ax.set_ylabel("確定までの平均遅れ（バー数）")
ax.set_title("トレードオフ: 細かく拾うほど確定は早いが、点が増える。どの方式もこの線から逃げられない\n（PIP/RDPだけ同じ細かさで遅れが大きい＝描き直しが収まるまで待つ必要がある）", loc="left", fontsize=12)
ax.legend(frameon=False); fig.tight_layout(); p = OUT + "07_tradeoff_count_vs_lag.png"; fig.savefig(p, dpi=95); plt.close(fig); paths.append(p)

# 08: 60-bar window as the app sees: repo vs recommended
fig, axs = plt.subplots(2, 2, figsize=(18, 10), sharex="col")
for col_, (a, b) in enumerate(((470, 530), (880, 940))):
    ax = axs[0, col_]; candles(ax, a, b); rp = repo_window(a, b)
    ax.plot([x[0] for x in rp], [x[2] for x in rp], color=ORANGE, lw=1.4, zorder=5)
    for sc, s in (("micro", 20), ("swing", 60), ("major", 120)):
        q = [x for x in rp if x[3] == sc]
        ax.scatter([x[0] for x in q if x[1] > 0], [x[2] for x in q if x[1] > 0], marker="v", s=s, color=ORANGE, edgecolors="white", linewidths=0.7, zorder=6)
        ax.scatter([x[0] for x in q if x[1] < 0], [x[2] for x in q if x[1] < 0], marker="^", s=s, color=ORANGE, edgecolors="white", linewidths=0.7, zorder=6)
    ax.set_title(f"現行方式（アプリが見ている60本窓 {a}–{b}）  ピボット {len(rp)}個", loc="left", fontsize=11)
    ax = axs[1, col_]; candles(ax, a, b)
    m0 = skel(ax, HE[0], a, b, B_L, lw=1.0, ms=20, label="小波 k=1.5"); m1 = skel(ax, HE[1], a, b, B_M, lw=2.2, ms=60, label="中波 k=3", z=7); m2 = skel(ax, HE[2], a, b, B_D, lw=3.4, ms=120, label="大波 k=6", z=9)
    ax.legend(loc="upper left", frameon=False, ncol=3)
    ax.set_title(f"階層ジグザグ（同じ60本）  小 {m0} / 中 {m1} / 大 {m2}個", loc="left", fontsize=11); ax.set_xlabel("バー番号")
fig.suptitle("60本窓の拡大: 現行方式は同じ値段の高値・安値が並ぶと全部ピボットになる（価格が約1.37pip刻みのため頻発）", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.96)); p = OUT + "08_zoom_60bar_repo_vs_hierarchy.png"; fig.savefig(p, dpi=95); plt.close(fig); paths.append(p)
print("\n".join(paths))
