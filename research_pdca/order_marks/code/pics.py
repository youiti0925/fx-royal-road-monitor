"""絵6枚(くじ seed 65。大きい波3・小さい波3)。判断の時までの足だけ。先に marks.py を動かす。"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import logging

import matplotlib
matplotlib.use("Agg")
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import marks as M

OUT = M.REPO / "docs/research/round65"
plt.rcParams.update({"font.family": "WenQuanYi Zen Hei", "axes.unicode_minus": False})
COL = dict(round="#7f7f7f", day="#e67e00", week="#8e24aa", tokyo="#00a5b5", swing4h="#1f4fd1", swing1h="#d6509b")
NAME = dict(round="キリのいい値段", day="前日", week="先週", tokyo="東京時間", swing4h="4時間の", swing1h="1時間の")


def label(kind, side):
    if kind == "round":
        return NAME[kind]
    if kind.startswith("swing"):
        return NAME[kind] + ("山" if side == "H" else "谷")
    return NAME[kind] + ("高値" if side == "H" else "安値")


def main():
    m1 = pd.read_pickle(M.CACHE / "m1.pkl")
    e = pd.read_pickle(M.CACHE / "entries.pkl")
    lv = M.Levels(m1)
    rng = np.random.default_rng(65)
    picks = [i for size in ("big", "small") for i in sorted(rng.choice(np.nonzero((e["size"] == size).values)[0], 3, replace=False))]
    log = []
    for n, i in enumerate(picks, 1):
        r = e.iloc[i]
        tf, count, tfja = ("H1", 100, "1時間足") if r["size"] == "big" else ("M15", 96, "15分足")
        b = M.D.make(m1[m1.t + pd.Timedelta("1min") <= r.time], tf)
        hi, lo = b.h[-count:], b.l[-count:]
        top = max(hi.max(), r.entry, r.stop, r.target) + 0.10
        bot = min(lo.min(), r.entry, r.stop, r.target) - 0.10
        levels = [x for x in lv.at(np.datetime64(r.time, "ns")) + M.rounds(bot, top) if bot <= x[2] <= top]
        fig, ax = plt.subplots(figsize=(9, 13), dpi=120)
        fig.subplots_adjust(left=0.11, right=0.68, top=0.875, bottom=0.07)
        N = len(hi)
        ax.vlines(np.arange(N), lo, hi, color="#222", lw=2)
        # 2種類以上が 5pips 以内に重なる所
        groups = []
        for x in sorted(levels, key=lambda x: x[2]):
            if groups and (x[2] - groups[-1][0][2]) / M.PIP <= M.NEAR + 1e-6:
                groups[-1].append(x)
            else:
                groups.append([x])
        for g in groups:
            if len({x[0] for x in g}) >= 2:
                ax.axhspan(g[0][2] - 0.012, g[-1][2] + 0.012, color="#ffe14d", alpha=0.55, lw=0, zorder=0)
            for kind, side, p in g:
                ax.hlines(p, 0, N + 2, color=COL[kind], lw=1.8, linestyles="--" if kind == "round" else "-", zorder=1)
        labels = []  # (値段, 文, 色, 太字)
        for g in groups:
            if all(k == "round" for k, _, _ in g):
                continue  # 灰色の点線は上の説明で足りる
            names = list(dict.fromkeys(label(k, s) for k, s, _ in g))
            kinds = [k for k, _, _ in g]
            top_kind = min(kinds, key=("week", "day", "swing4h", "tokyo", "swing1h", "round").index)
            text = "・".join(names[:2]) + ("\n" + "・".join(names[2:]) if len(names) > 2 else "")
            labels.append((float(np.mean([x[2] for x in g])), text, COL[top_kind], False))
        for name, p, c, style in (("入る", r.entry, "#000000", "-"), ("損切り", r.stop, "#d00000", "-"), ("利確", r.target, "#0a8a2a", "-")):
            ax.hlines(p, N - 14, N + 2, color=c, lw=6, linestyles=style, zorder=3)
            labels.append((p, f"{name} {p:.2f}", c, True))
        ax.axvline(N - 0.5, color="#000", lw=1, ls=":")
        ax.set_xlim(-1, N + 2)
        ax.set_ylim(bot, top)
        gap = (top - bot) * 0.027
        y_used = []
        labels.sort()
        ys = [x[0] for x in labels]
        for j in range(1, len(ys)):
            ys[j] = max(ys[j], ys[j - 1] + gap * (1.7 if "\n" in labels[j - 1][1] or "\n" in labels[j][1] else 1))
        over = ys[-1] - top
        if over > 0:
            ys[-1] = top
            for j in range(len(ys) - 2, -1, -1):
                ys[j] = min(ys[j], ys[j + 1] - gap)
        for (p, text, c, bold), y in zip(labels, ys):
            ax.annotate(text, xy=(N + 2, p), xytext=(N + 6, y), va="center", fontsize=17 if bold else 13, color=c,
                        fontweight="bold", annotation_clip=False, arrowprops=dict(arrowstyle="-", color=c, lw=0.8))
        t = pd.Timestamp(r.time) + pd.Timedelta("9h")
        step = max(N // 4, 1)
        ticks = list(range(0, N, step))
        ax.set_xticks(ticks, [(pd.Timestamp(b.t[-N:][k]) + pd.Timedelta("9h")).strftime("%m/%d\n%H時") for k in ticks], fontsize=13)
        ax.tick_params(axis="y", labelsize=13)
        way = "買い" if r.side == "long" else "売り"
        fig.text(0.03, 0.97, f"絵{n}　{'大きい波' if r['size'] == 'big' else '小さい波'}の{way}　{t:%Y/%m/%d %H:%M}（日本時間）", fontsize=20, fontweight="bold")
        fig.text(0.03, 0.944, f"ドル円・{tfja}。右端の点線が入る時。その後は描いていない。", fontsize=15)
        fig.text(0.03, 0.921, "色の線は AIの仮定（本物の予約データではない）。黄色は2種類以上が重なる所。", fontsize=14, color="#a00000")
        fig.text(0.03, 0.899, "灰色の点線＝キリのいい値段（50銭ごと）。時刻は日本時間。", fontsize=14, color="#555")
        fig.savefig(OUT / f"marks{n}.png")
        plt.close(fig)
        log.append(dict(picture=f"marks{n}.png", size=r["size"], ladder=r.ladder, side=r.side, source=r.source, time_utc=str(r.time),
                        entry=r.entry, stop=r.stop, target=r.target))
    pd.DataFrame(log).to_csv(OUT / "picked.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(log).to_string())


if __name__ == "__main__":
    main()
