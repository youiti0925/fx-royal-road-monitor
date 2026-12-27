"""python -B picture.py : the one picture (C1 follow). Reads tables only."""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
HERE = Path(__file__).resolve().parents[1]
F = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
fm.fontManager.addfont(F); plt.rcParams["font.family"] = fm.FontProperties(fname=F).get_name(); plt.rcParams["axes.unicode_minus"] = False
R = pd.read_csv(HERE / "tables/results.csv"); R = R[R["item"] == "C1"]
fig, ax = plt.subplots(figsize=(11, 6.8))
for k, H in enumerate((1, 3, 5)):
    for y, dx, col in (("y1", -0.18, "#8ab4e8"), ("y2", 0.18, "#1f5fa8")):
        r = R[(R.cell == f"follow {H}d") & (R.year == y)].iloc[0]
        ax.bar(k + dx, r.real, 0.34, color=col, label=("1年目 2022/2〜2023/1" if y == "y1" else "2年目 2023/2〜2024/1") if k == 0 else None)
        ax.text(k + dx, r.real + 25, f"{r.real:+,.0f}", ha="center", fontsize=13)
        ax.plot([k + dx - 0.17, k + dx + 0.17], [r.rand_mean] * 2, color="black", lw=2.5, label="でたらめな時刻の平均" if k == 0 and y == "y1" else None)
        ax.plot([k + dx - 0.17, k + dx + 0.17], [r.rand_p95] * 2, color="#b00000", lw=2, ls="--", label="でたらめ100回中の上位5回の線" if k == 0 and y == "y1" else None)
ax.axhline(0, color="gray", lw=1)
ax.set_ylim(-250, 2000)
ax.set_xticks(range(3), ["1日持つ", "3日持つ", "5日持つ"], fontsize=13); ax.set_ylabel("1年の合計 pips(費用込み)")
ax.legend(fontsize=11, loc="upper left")
ax.set_title("大きな米指標(雇用統計・CPI・FOMC)の直後30分の向きに付いていく(実験)\n発表前の値段まで全部戻ったらやめる。1年に28〜32回。月の目安1,100pipsに対し 月46〜77pips", fontsize=13)
fig.text(0.5, 0.965, "観測専用 / READY通知不可 / 売買未使用", ha="center", fontsize=15, color="white", backgroundcolor="#b00000")
fig.text(0.01, 0.012, "実験(別のトレーダーの方法。王道ではない)。1年目は一番勝った1回を抜くと1日・3日はマイナス。勝ちは少なめ(27〜45%)。", fontsize=11)
fig.tight_layout(rect=(0, 0.04, 1, 0.94))
fig.savefig(HERE.parents[1] / "docs/research/round90/news_follow.png", dpi=120)
