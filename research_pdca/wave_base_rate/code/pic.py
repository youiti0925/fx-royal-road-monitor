"""One picture (../PREREG.md). Reads tables/cells.csv, events.csv and the price data. python -B pic.py"""
import sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from base import HERE, ROOT, LEVELS, m1_data, m5_bars, make_bars

F = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
fm.fontManager.addfont(F)
plt.rcParams.update({"font.family": fm.FontProperties(fname=F).get_name(), "font.size": 17})
T = pd.read_csv(HERE / "tables/cells.csv")
ev = pd.read_csv(HERE / "tables/events.csv")
T = T[(T.rule == "R3x") & (T.split == "main") & (T.outcome == "touch")]

fig = plt.figure(figsize=(16, 17), dpi=150)                  # 2400 px wide
fig.text(0.5, 0.978, "観測専用 / READY通知不可 / 売買未使用", ha="center", fontsize=26, color="white", bbox=dict(fc="#b00020", ec="none", pad=8))
fig.text(0.5, 0.944, "【実験】波は戻した後に続くか", ha="center", fontsize=36)
fig.text(0.5, 0.919, "ドル円 2022年2月〜2024年1月 / 4時間足の大きい波(R3x) / 売り買いはしていない。割合を数えただけ", ha="center", fontsize=19)

ax = fig.add_axes([0.08, 0.6, 0.89, 0.29])
for n, f in enumerate(LEVELS):
    for k, (p, col) in enumerate((("year1", "#2a78d6"), ("year2", "#e07b00"))):
        r = T[(T.level == f) & (T.period == p)].iloc[0]
        x = n + (-0.21 if k == 0 else 0.21)
        ax.bar(x - 0.09, r.share, 0.17, color=col, label=f"{k + 1}年目 実際" if n == 0 else None)
        ax.bar(x + 0.09, r.boot, 0.17, color="#c9c9c9", edgecolor=col, linewidth=2.5, label=f"{k + 1}年目 でたらめなら" if n == 0 else None)
        ax.text(x - 0.09, r.share + 1, f"{r.share:.0f}%", ha="center", fontsize=17)
        ax.text(x + 0.09, r.boot + 1, f"{r.boot:.0f}%", ha="center", fontsize=17, color="#555")
        ax.text(x, -13.5, f"{k + 1}年目\n{int(r.cont)}勝ち{int(r.back)}負け".replace("勝ち", "回続く\n").replace("負け", "回だめ"), ha="center", fontsize=15, color=col)
    ax.text(n, -27, f"{f}% 戻した時", ha="center", fontsize=23)
ax.set_xticks([]); ax.set_ylim(0, 100); ax.set_ylabel("元の向きの新しい高値・安値まで行った割合(%)")
ax.legend(ncol=4, loc="upper center", fontsize=17, frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.text(0.5, 0.455, "「だめ」= 先に78.6%まで戻った。灰色 = 同じ年の1日ごとの値動きを、でたらめに並べた時の割合。\n2年とも灰色をはっきり上回った所は、1つもない(偶然と区別できない)。", ha="center", fontsize=21)

# example: the middle resolved R3x 50% event
g = ev[(ev.rule == "R3x") & (ev.level == 50.0) & (ev.touch != 0)].reset_index(drop=True)
u = g.iloc[len(g) // 2]
m = m1_data(); m5 = m5_bars(m); h = make_bars(m)["H1"]
sg, S, E = int(u.side), float(u.start), float(u.end)
size = abs(E - S)
j = int(np.searchsorted(m5["start"], np.datetime64(u.touch_utc.replace(" ", "T"))))
back = E - sg * 0.786 * size
x = m5["h" if sg > 0 else "l"][j + 1:]; y = m5["l" if sg > 0 else "h"][j + 1:]
done = j + 1 + int(np.flatnonzero((sg * (x - E) > 0) | (sg * (y - back) < 0))[0])
i0 = int(np.searchsorted(h["start"], m5["start"][j] - np.timedelta64(45, "D")))
k = np.flatnonzero(np.isclose(h["l" if sg > 0 else "h"][i0:], S, atol=0.002))
a = i0 + int(k[0]) - 24
b = int(np.searchsorted(h["start"], m5["start"][done])) + 24
ax = fig.add_axes([0.08, 0.075, 0.74, 0.315])
for n, i in enumerate(range(a, b)):
    col = "#2e8b57" if h["c"][i] >= h["o"][i] else "#c0392b"
    ax.plot([n, n], [h["l"][i], h["h"][i]], color=col, lw=1)
    ax.plot([n, n], [h["o"][i], h["c"][i]], color=col, lw=3.5)
for val, name, col, ls in [(E, "波の終わり(0%)", "black", "-"), (S, "波の始まり(100%)", "black", "-")] + \
        [(E - sg * f / 100 * size, f"{f}%", "#2a78d6", "--") for f in LEVELS] + [(back, "78.6%(ここで だめ)", "#b00020", "-")]:
    ax.axhline(val, color=col, ls=ls, lw=1.6)
    ax.text(b - a + 2, val, name, va="center", fontsize=16, color=col)
ax.set_xlim(0, b - a)
for idx, label in ((j, "50%まで戻した"), (done, "結果")):
    n = int(np.searchsorted(h["start"], m5["start"][idx], side="right")) - 1 - a
    ax.axvline(n, color="#888", lw=1.5, ls=":")
    ax.text(n, ax.get_ylim()[1], label, ha="center", va="bottom", fontsize=17)
ticks = np.linspace(0, b - a - 1, 6).astype(int)
ax.set_xticks(ticks, [f"{pd.Timestamp(h['start'][a + t]) + pd.Timedelta('9h'):%m/%d %H時}" for t in ticks])
r = T[(T.level == 50.0) & (T.period == "both")].iloc[0]
res = "元の向きに続いた" if u.touch == 1 else "続かなかった(78.6%まで戻った)"
when = pd.Timestamp(u.touch_utc) + pd.Timedelta("9h")
fig.text(0.5, 0.42, f"例:{when:%Y年%m月%d日}の{'上げ' if sg > 0 else '下げ'}の波(時間順で真ん中の1件。良い例を選んでいない)→ この回は{res}", ha="center", fontsize=20)
fig.text(0.5, 0.028, f"ここまで(50%)戻した後、元の向きに続いた回 {int(r.cont)} / 続かなかった回 {int(r.back)}(2年分)", ha="center", fontsize=26)
out = ROOT / "docs/research/round147/base_rate.png"
fig.savefig(out)
print(out, u.touch_utc, res)
