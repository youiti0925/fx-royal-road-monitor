"""docs/research/round73/: 資料の決まりを「作った」と言うための見本(本筋の大きい波から。判断の足より後は描かない。勝ち負けなし)。
dow_swings.png(K13) 週・日・4時間・1時間・15分の山谷と HH/HL/LH/LL。
shapes.png(K33) 型の点・首の線・首を越えた足。 candles.png(K41) 認める足の形の名前を付けた例。

使い方: python pics73.py 5分→1分の出力(core_rows_lists.pkl がある所)"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd

import core_rows as C
import data as D
import ground as G
import mainline as ML
import pics70 as Q

OUT = HERE.parents[2] / "docs" / "research" / "round73"
BLUE, plt = "#1457c8", Q.plt


def candles(ax, b, a, e):
    for x, i in enumerate(range(a, e + 1)):
        up = b.c[i] >= b.o[i]
        col = "#999999" if up else "#333333"
        ax.plot([x, x], [b.l[i], b.h[i]], color=col, lw=0.8)
        ax.add_patch(plt.Rectangle((x - 0.35, min(b.o[i], b.c[i])), 0.7, abs(b.c[i] - b.o[i]) or 1e-4, color=col))
    ax.set_xlim(-1, e - a + 4)
    ax.set_xticks([])


def closed(mk, tf, T):
    return int(np.searchsorted(mk.bars(tf).end, T, side="right"))


def swings(mk, r, path):
    # CORE K13
    T = mk.bars(r.ladder.split(">")[1]).end[int(r.i)]
    fig, axes = plt.subplots(5, 1, figsize=(10, 14), dpi=110)
    for ax, (tf, name) in zip(axes, (("W", "週足"), ("D", "日足"), ("H4", "4時間足"), ("H1", "1時間足"), ("M15", "15分足"))):
        b, n = mk.bars(tf), closed(mk, tf, T)
        a = max(0, n - 120)
        candles(ax, b, a, n - 1)
        ph, pl = D.pivots(b.h, b.l, G.KD)
        for ids, v, hi in ((ph, b.h, True), (pl, b.l, False)):
            ids = ids[ids + G.KD <= n - 1]
            for k, i in enumerate(ids):
                if i < a or not k:
                    continue
                tag = ("HH" if v[i] > v[ids[k - 1]] else "LH") if hi else ("HL" if v[i] > v[ids[k - 1]] else "LL")
                ax.plot(i - a, v[i], "o", color=BLUE, ms=4)
                ax.annotate(tag, (i - a, v[i]), xytext=(0, 4 if hi else -13), textcoords="offset points", ha="center",
                            fontsize=8, color=BLUE)
        ph_, pl_ = D.pivots(b.h, b.l, G.KD)
        lab = G.label(b, ph_, pl_, n)[2]
        word = {1: "上昇", -1: "下降", 0: "レンジ", None: "不明"}[lab]
        ax.set_title(f"{name}：山 と 谷の形 = {word}(左右{G.KD}本の山谷。本数は未決)", fontsize=11, loc="left")
        ax.margins(y=0.12)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def shapes(mk, rows, path):
    # CORE K33
    fig, axes = plt.subplots(1, len(rows), figsize=(6 * len(rows), 5), dpi=110)
    for ax, (title, r) in zip(np.atleast_1d(axes), rows):
        s = 1 if r.side == "long" else -1
        b = mk.bars(r.ladder.split(">")[1])
        e, brk, n = int(r.i), int(r.break_i), int(r.p_N)
        first = int(r.triple_first) if r.triple else int(r.p_A)
        a = max(0, first - 15)
        candles(ax, b, a, e)
        neck, low = (b.h, b.l) if s > 0 else (b.l, b.h)
        if r.pattern == "IHS":
            n2 = int(r.p_N2)
            y = lambda i: neck[n] + (neck[n2] - neck[n]) / (n2 - n) * (i - n)
            ax.plot([n - a, brk - a], [y(n), y(brk)], color=BLUE, lw=2)
            pts = [(int(r.p_A), low, "肩"), (n, neck, "首"), (int(r.p_Hd), low, "頭"), (n2, neck, "首"), (int(r.p_R), low, "肩")]
        else:
            top = n
            if r.triple:
                top = first + int(np.argmax(neck[first:brk] * s))
            ax.plot([top - a, brk - a], [neck[top]] * 2, color=BLUE, lw=2)
            word = "底" if s > 0 else "天井"
            pts = [(int(r.p_A), low, word), (n, neck, "首"), (int(r.p_R), low, word)] + \
                  ([(first, low, word)] if r.triple else [])
        for i, v, tag in pts:
            ax.plot(i - a, v[i], "o", color=BLUE, ms=6)
            below = (v is low) == (s > 0)
            ax.annotate(tag, (i - a, v[i]), xytext=(0, -15 if below else 7), textcoords="offset points", ha="center",
                        fontsize=11, color=BLUE)
        ax.axvspan(brk - a - 0.6, brk - a + 0.6, color="#ffd54f", alpha=0.6, zorder=0)
        ax.set_title(f"{title}({'買い' if s > 0 else '売り'})　黄色=首を終値で越えた足。右端=入る時", fontsize=11, loc="left")
        ax.margins(y=0.1)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def candle_sheet(mk, d, path):
    # CORE K41
    names = ("ピンバー", "包み足", "はらみ足", "大陽線", "大陰線", "下ヒゲ", "上ヒゲ")
    fig, axes = plt.subplots(2, 4, figsize=(14, 7), dpi=110)
    for ax, name in zip(axes.flat, names):
        x = d[d.candle_types.str.split("/").map(lambda t: name in t)]
        r = x.loc[x.candle_types.str.count("/").idxmin()]           # 当てはまる形が一番少ない足
        b, e = mk.bars(r.ladder.split(">")[1]), int(r.i)
        candles(ax, b, e - 11, e)
        ax.axvspan(10.4, 11.6, color="#ffd54f", alpha=0.6, zorder=0)
        ax.set_title(f"{name}(黄色の足)", fontsize=13, loc="left")
        ax.set_yticks([])
    axes.flat[-1].axis("off")
    axes.flat[-1].text(0, 0.5, "ヒゲの長さの目安は\nピンバー=実体の2倍以上\nヒゲ=実体より長い\n大陽線=実体がATR×1以上\n"
                       "(数字はAIの仮定・未決)", fontsize=13, va="center")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main(m51):
    mk = D.Market()
    OUT.mkdir(parents=True, exist_ok=True)
    got = pd.read_pickle(Path(m51) / "core_rows_lists.pkl")
    d = got[ML.METHODS[0]]
    d = d[d.ladder.isin(C.BIG)].sort_values(["time", "ladder"], kind="stable").reset_index(drop=True)
    pick = lambda x: x.iloc[len(x) // 2]                          # 時刻順の真ん中の1件
    swings(mk, pick(d), OUT / "dow_swings.png")
    shapes(mk, [("三尊・逆三尊", pick(d[d.pattern == "IHS"])), ("二番底・二番天井", pick(d[(d.pattern == "DB") & (d.triple == 0)])),
                ("三尊底・三尊天井の型(3つ)", pick(d[d.triple == 1]))], OUT / "shapes.png")
    candle_sheet(mk, d, OUT / "candles.png")


if __name__ == "__main__":
    main(sys.argv[1])
