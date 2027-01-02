"""単純な絵: 灰色のローソク足、底に大きい点、底と底の間の本数。売買の成績は一切出さない。
期間は良い所を選ばない: データの最後(2025-06-30)から 8 個の底が入る分を切り出す。
再実行: python3 pics.py"""
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import measure as M

FP = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FP)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FP).get_name()
# 足, 名前, 底の左右の本数(AI の仮定), よく言われる本数の目安
SPEC = [("M5", "5分足", 16, (50, 100)), ("M15", "15分足", 20, None), ("H1", "1時間足", 26, (80, 120)),
        ("H4", "4時間足", 20, (60, 80)), ("D1", "日足", 11, (35, 45))]

m = M.load()
for i, (tf, name, n, claim) in enumerate(SPEC, 1):
    x = M.bars(m, tf)
    lows = M.pivots(np.log(x.Low.to_numpy()), n)
    use = lows[-8:]
    a, b = max(use[0] - n, 0), min(use[-1] + 2 * n, len(x))
    s, at = x.iloc[a:b], use - a
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
    j = np.arange(len(s))
    ax.vlines(j, s.Low, s.High, color="#999999", lw=1)
    ax.vlines(j, np.minimum(s.Open, s.Close), np.maximum(s.Open, s.Close), color="#999999", lw=max(1.5, 700 / len(s)))
    lo, hi = s.Low.min(), s.High.max()
    r = hi - lo
    ax.set_ylim(lo - r * 0.22, hi + r * 0.04)
    ax.plot(at, s.Low.to_numpy()[at] - r * 0.02, "o", ms=20, color="#1f5fd0")
    y = lo - r * 0.13
    gaps = np.diff(at)
    for p, q, g in zip(at[:-1], at[1:], gaps):
        ax.annotate("", (q, y - r * 0.04), (p, y - r * 0.04), arrowprops=dict(arrowstyle="<->", color="#1f5fd0"))
        ax.text((p + q) / 2, y, str(g), ha="center", va="bottom", fontsize=34, color="#000000")
    for p in at:
        ax.axvline(p, color="#1f5fd0", lw=0.8, ls=":", alpha=0.6)
    fig.suptitle(f"{name}：底と底の間の本数は {gaps.min()}〜{gaps.max()} とバラバラ", fontsize=36, y=0.975)
    sub = f"ドル円 {s.index[0]:%Y-%m-%d}〜{s.index[-1]:%Y-%m-%d}（データの最後の部分）。青い点＝底（前後{n}本で一番安い。AIの決め方）"
    if claim:
        k = int(((gaps >= claim[0]) & (gaps <= claim[1])).sum())
        sub += f"\nよく言われる {claim[0]}〜{claim[1]} 本に入ったのは {len(gaps)} 回中 {k} 回"
    ax.set_title(sub, fontsize=17)
    ax.set_xticks([]); ax.tick_params(axis="y", labelsize=14)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(M.OUT / "pics" / f"{i}_{tf}.png")
    plt.close(fig)
    print(tf, list(gaps))
