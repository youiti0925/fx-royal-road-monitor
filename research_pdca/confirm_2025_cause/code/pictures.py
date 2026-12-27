"""python -B pictures.py  (after describe.py)."""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
HERE = Path(__file__).resolve().parents[1]
OUT = HERE.parents[1] / "docs/research/round91"
fm.fontManager.addfont("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
plt.rcParams.update({"font.family": fm.FontProperties(fname="/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc").get_name(), "font.size": 13,
                     "axes.spines.top": False, "axes.unicode_minus": False, "axes.spines.right": False})
BUY, SELL, INK = "#2a78d6", "#e34948", "#111111"
BANNER = "観測専用 / READY通知不可 / 売買未使用"

d = pd.read_csv(HERE / "tables/daily.csv", parse_dates=["t"])
g = d[d.t >= "2025-07-01"].reset_index()
t = pd.read_csv(HERE / "tables/trades_A_X2_context.csv", parse_dates=["time"])
fig, ax = plt.subplots(figsize=(18, 8.5), dpi=100)
fig.suptitle(BANNER, fontsize=18, color=INK)
for i in range(1, len(g)):
    if (g.t[i] - g.t[i-1]).days > 7:
        ax.axvspan(g.t[i-1], g.t[i], color="#dddddd", zorder=0)
        ax.text(g.t[i-1] + (g.t[i] - g.t[i-1]) / 2, 0.97, "データなし", transform=ax.get_xaxis_transform(), ha="center", va="top", color="#555555")
        continue
    state = d.st[g["index"][i] - 1]          # position held into this day = yesterday's close vs its 20-day line
    ax.plot(g.t[i-1:i+1], g.c[i-1:i+1], color=BUY if state > 0 else SELL, lw=2.2)
for side, mk in ((1, "^"), (-1, "v")):
    for win in (True, False):
        x = t[(t.s == side) & ((t.pips > 0) == win)]
        ax.scatter(x.time, x.fill, marker=mk, s=80, facecolors=INK if win else "white", edgecolors=INK, linewidths=1.3, zorder=5,
                   label=f"A {'買い' if side > 0 else '売り'}・{'勝ち' if win else '負け'} {len(x)}回")
ax.plot([], [], color=BUY, lw=2.2, label="線が青: 20日平均の決まりは「買い」")
ax.plot([], [], color=SELL, lw=2.2, label="線が赤: 20日平均の決まりは「売り」")
ax.set_title("ドル円の日足の終値 2025-07〜2026-12 と、A の 60 回の入り(21勝39敗、-1767 pips)\n"
             "A の向きは 20 日平均ではなく、日足と4時間足の山・谷で決めている", fontsize=13)
ax.set_ylabel("円")
ax.grid(axis="y", color="#e8e8e8")
ax.legend(ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.07))
fig.tight_layout()
fig.savefig(OUT / "daily_2025-07_2026-12.png")
plt.close(fig)

q = pd.read_csv(HERE / "tables/quarters_market.csv")
fig, ax = plt.subplots(figsize=(17, 7.5), dpi=100)
fig.suptitle(BANNER, fontsize=18, color=INK)
x = np.arange(len(q))
# 2024Q1 is one bar: January is development, February-March is the first confirmation
for a, b, col, name in ((-0.5, 8 + 1/3 - 0.5, "#eeeeee", "探した期間\n2022-02〜2024-01"), (8 + 1/3 - 0.5, 13.5, "#dcebdc", "1回目の確かめ(合格)\n2024-02〜2025-06"),
                        (13.5, 19.5, "#f6dedd", "2回目の確かめ(不合格)\n2025-07〜2026-12")):
    ax.axvspan(a, b, color=col, zorder=0)
    ax.text((a + b) / 2, 0.205, name, ha="center", va="top")
ax.bar(x, q.efficiency, width=0.6, color=BUY, zorder=3)
for i, r in q.iterrows():
    ax.text(i, r.efficiency + 0.002, f"{r.efficiency:.2f}", ha="center", va="bottom", fontsize=11)
    if r.missing_weekdays >= 10:
        ax.text(i, 0.180, f"欠け\n{r.missing_weekdays}日", ha="center", va="top", fontsize=10, color="#555555")
ax.set_xticks(x, q.quarter, rotation=45)
ax.set_xlim(-0.5, 19.5)
ax.set_ylim(0, 0.21)
ax.set_title("四半期ごとの「一方向に進んだ度合い」= 期の上げ下げの幅 ÷ 毎日の値幅の合計(高いほど一方向)", fontsize=13)
fig.tight_layout()
fig.savefig(OUT / "quarter_efficiency.png")
