"""6枚の素の絵。型と足の組ごとに1件、乱数 20261227 で選ぶ(選び直さない)。判断の足より後は描かない。"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager as fm

import data
import find as F
from run import LADDERS, NAMES, check

OUT = Path(__file__).resolve().parents[1]
fm.fontManager.addfont("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
TF = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足")
TITLE = dict(a="(a) 線を抜けて、戻って、2回目の接触で反発", b="(b) 上向きの25本の線に上から来て反発", c="(c) 帯の端を歩く+山と谷の向き")
SEED = 20261227


def choose(all_rows):
    rng = np.random.default_rng(SEED)
    return {k: int(rng.integers(len(v))) for k, v in all_rows.items() if v}


def candles(ax, d, a, b):
    for x, j in enumerate(range(a, b + 1)):
        r = d.iloc[j]
        col = "#2a9d62" if r.c >= r.o else "#d9534f"
        ax.plot([x, x], [r.l, r.h], color=col, lw=0.7)
        ax.add_patch(plt.Rectangle((x - 0.32, min(r.o, r.c)), 0.64, abs(r.c - r.o) or 1e-4, color=col))
    ax.set_xlim(-1, b - a + 14)


def label(ax, x, y, text, col):
    ax.text(x, y, text, color=col, fontsize=10, va="bottom", ha="left")


def draw(L, type_, r, path):
    s, i = r["_s"], r["_i"]
    E, H = L.E, L.H
    fig, (top, ax) = plt.subplots(2, 1, figsize=(13, 9.5), gridspec_kw=dict(height_ratios=[1, 2]))
    nh = int(np.searchsorted(H.end.values, E.end.values[i], side="right"))
    ha = max(0, min(r["_q"] - 8 if r.get("_target_tf") != "entry" else nh - 60, nh - 60))
    candles(top, H, ha, nh - 1)
    top.axhline(r["target"], color="#1f6fb2", lw=1.2)
    label(top, 0, r["target"], "利確の目標 = この山の高さ" if s > 0 else "利確の目標 = この谷の深さ", "#1f6fb2")
    top.plot(r["_q"] - ha, H.h.iloc[r["_q"]] if s > 0 else H.l.iloc[r["_q"]], "o", ms=9, mfc="none", color="#1f6fb2")
    top.set_title(f"上の足({TF[L.higher]}): 向きは{'上 → 買いだけ' if s > 0 else '下 → 売りだけ'}(判断の時までに閉じた足)")

    first = r["_first"]
    a = max(0, min(first - 15, i - 70))
    candles(ax, E, a, i)
    x = i - a
    c = E.c.values
    xs = np.arange(x + 1)
    if type_ == "a":
        ax.hlines(r["line"], first - a, x + 2, color="black", lw=1.6)
        label(ax, first - a, r["line"], f"水平の線(止められた山 {r['touches']}つ)", "black")
        off = (E.h.values[a:i + 1].max() - E.l.values[a:i + 1].min()) * 0.06
        for j, name in ((r["_brk"], "抜けた足"), (r["_touch1"], "接触1"), (r["_touch2"], "接触2")):
            if j >= 0:
                y = E.l.values[j] if s > 0 else E.h.values[j]
                ax.annotate(name, (j - a, y), (j - a, y - s * off), ha="center", va="top" if s > 0 else "bottom",
                            arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=10)
    if type_ == "b":
        ax.plot(xs, F.ema(c, F.P["ema"])[a:i + 1], color="#e08a00", lw=1.6)
        label(ax, 0, F.ema(c, F.P["ema"])[a], "25本の指数移動平均線", "#e08a00")
    if type_ == "c":
        mid = pd.Series(c).rolling(F.P["bb_n"]).mean().values
        sd = pd.Series(c).rolling(F.P["bb_n"]).std(ddof=0).values
        ax.plot(xs, mid[a:i + 1], color="#777", lw=1.2)
        for k in (-2, -1, 1, 2):
            ax.plot(xs, (mid + k * sd)[a:i + 1], color="#999", lw=0.7, ls="-" if abs(k) == 2 else ":")
        ax.axvspan(first - a - 0.5, x + 0.5, color="#ffe9a8", alpha=0.5, zorder=0)
        label(ax, first - a, (mid + s * F.P["bb_k"] * sd)[first], "帯の端を続けて5本", "#8a6d00")
    for y, name, col in ((r["price"], "入る", "black"), (r["stop"], "損切り", "#c0392b"), (r["target"], "利確", "#1f6fb2")):
        ax.hlines(y, x, x + 12, color=col, lw=1.8)
        label(ax, x + 3, y, f"{name} {y:.3f}", col)
    ax.plot(x, r["price"], marker="^" if s > 0 else "v", ms=12, color="black")
    low = r["_low"]
    if low >= a:
        ax.plot(low - a, E.l.values[low] if s > 0 else E.h.values[low], "o", ms=10, mfc="none", color="#c0392b")
    ax.axvline(x + 0.5, color="#aaa", ls="--", lw=0.8)
    ax.set_title(f"入る足({TF[L.entry]}): 点線より右は、判断の時にはまだ無い。赤い丸 = 損切りの根拠の{'谷' if s > 0 else '山'}")
    ticks = list(range(0, x + 1, max(1, x // 7)))
    ax.set_xticks(ticks, [pd.Timestamp(E.t.values[a + k]).strftime("%m-%d %H:%M") for k in ticks])
    top.set_xticks([])
    title = TITLE[type_] if s > 0 or type_ != "b" else "(b) 下向きの25本の線に下から来て反発(買いの③を上下逆にした物)"
    fig.suptitle(f"{title}\nドル円 {r['side']} 判断 {r['decision_time'][:16]}(世界標準時) 利益の幅は損の幅の {r['rr']} 倍", fontsize=13)
    fig.tight_layout()
    fig.savefig(path, dpi=95)
    plt.close(fig)


def main():
    bars = data.build("USDJPY", ["M5", "M15", "H1", "H4"])
    Ls = {n: F.Ladder(bars, *v) for n, v in LADDERS.items()}
    rows = {(t, n): Ls[n].run(t, F.P)[0] for t in "abc" for n in LADDERS}
    pick = choose(rows)
    chosen = []
    for num, ((t, n), k) in enumerate(pick.items(), 1):
        r = rows[t, n][k]
        name = f"chart{num}_{NAMES[t]}_{n}.png"
        draw(Ls[n], t, r, OUT / "charts" / name)
        chosen.append(dict(chart=name, ladder=n, type=t, index=k, of=len(rows[t, n]), side=r["side"],
                           decision_time=r["decision_time"], price=r["price"], stop=r["stop"], target=r["target"], rr=r["rr"]))
        print(chosen[-1])
    with open(OUT / "tables/chart_choice.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(chosen[0]))
        w.writeheader()
        w.writerows(chosen)


if __name__ == "__main__":
    main()
