"""Chart pack for the owner: 12 random H1 queries (library = 5 pairs pooled, horizon 24), 6 bias-right and 6 wrong."""
import pickle

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402

import wm  # noqa: E402
from wm import PAIRS, W  # noqa: E402
from analyze import queries  # noqa: E402

DIR = wm.ROOT / "docs" / "research" / "waveform_check"
H, HI = 24, 2
COL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
INK, SUB = "#191919", "#666666"
jp = any(f.name == "IPAGothic" for f in font_manager.fontManager.ttflist)
if jp:
    plt.rcParams["font.family"] = "IPAGothic"


def jst(t):
    return (pd.Timestamp(t) + pd.Timedelta(hours=10)).strftime("%Y-%m-%d %H:00")  # bar open + 1h (close) + 9h


with open(wm.OUT / "run_H1.pkl", "rb") as f:
    res = pickle.load(f)
q = queries(res, "H1", "B", HI, H)
q = q[q.grid & (q.side1 >= 0.6 - 1e-9) & (q.dir != 0) & (q.act != 0)].reset_index(drop=True)
right = np.sign(q.act) == q.dir
rng = np.random.default_rng(wm.SEED)
pick = np.r_[rng.choice(np.flatnonzero(right), 6, replace=False), rng.choice(np.flatnonzero(~right), 6, replace=False)]
pick = rng.permutation(pick)
DIR.mkdir(parents=True, exist_ok=True)


def shape(pair, e):
    c = res["bars"][pair]["c"]
    w = c[e - W + 1:e + 1]
    return (w - w.mean()) / w.std(), (c[e:e + H + 1] - w.mean()) / w.std()


past, fut = np.arange(-W + 1, 1), np.arange(0, H + 1)
readme, key = [], []
for k, i in enumerate(pick, 1):
    row = q.loc[i]
    pair, t = PAIRS[row.pair], int(row.t)
    r = res["q"]["B", pair]
    j = int(np.flatnonzero(r["t"] == t)[0])
    fig, ax = plt.subplots(figsize=(13, 6.2), dpi=110)
    ax.axvspan(0, H + 9, color="#e9e9e7", zorder=0)
    ax.axvline(0, color=SUB, lw=1, ls=":")
    ends = []
    for n in range(5):
        idx, sc = r["nb"][j, n], r["score"][j, n]
        p2, e = PAIRS[res["lib_pair"][idx]], int(res["lib_e"][idx])
        a, b = shape(p2, e)
        label = (f"{n + 1}: {p2} {jst(res['bars'][p2]['ts'][e])} まで (類似度 {sc:.2f})" if jp
                 else f"{n + 1}: {p2} to {jst(res['bars'][p2]['ts'][e])} (score {sc:.2f})")
        ax.plot(past, a, color=COL[n], lw=1.2, alpha=0.9, label=label)
        ax.plot(fut, b, color=COL[n], lw=1.2, alpha=0.9)
        ends.append((b[-1], n))
    a, b = shape(pair, t)
    ax.plot(past, a, color=INK, lw=3.2, label="今の形 (太い黒)" if jp else "query (bold)", zorder=5)
    ax.plot(fut, b, color=INK, lw=3.2, zorder=5)
    # end-of-line numbers, pushed apart so they do not overprint
    lo, hi = ax.get_ylim()
    gap, prev = (hi - lo) * 0.04, -np.inf
    for y, n in sorted(ends):
        prev = max(y, prev + gap)
        ax.text(H + 0.8, prev, str(n + 1), color=INK, fontsize=10, va="center")
        ax.plot([H + 3], [prev], marker="s", ms=6, color=COL[n])
    ax.text(H + 4.5, b[-1], "今" if jp else "query", color=INK, fontsize=11, va="center", fontweight="bold")
    n30 = int(r["n"][j])
    up, dn = int(round(r["up"][j, HI] * n30)), int(round(r["dn"][j, HI] * n30))
    title = (f"図{k:02d}  {pair} 1時間足  判断時点 {jst(res['bars'][pair]['ts'][t])} (日本時間)\n"
             f"似た過去30件の24本後: 上 {up} 件 / 下 {dn} 件" if jp else
             f"#{k:02d} {pair} H1, decision {jst(res['bars'][pair]['ts'][t])} JST\n30 neighbours after 24 bars: up {up} / down {dn}")
    ax.set_title(title, color=INK, fontsize=13, loc="left")
    ax.text(H / 2 + 2, ax.get_ylim()[1], "判断時点では分からない部分" if jp else "not known at decision time",
            ha="center", va="top", color=SUB, fontsize=11)
    ax.set_xlim(-W, H + 9)
    ax.set_xlabel("判断時点からの本数 (1本 = 1時間、週末は詰めてある)" if jp else "bars from decision", color=SUB)
    ax.set_ylabel("形の高さ (各期間の60本の平均=0、標準偏差=1)" if jp else "z-score of the 60-bar window", color=SUB)
    ax.grid(axis="y", color="#dddddd", lw=0.6)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.11), ncol=2, frameon=False, fontsize=10)
    fig.tight_layout()
    name = f"q{k:02d}.png"
    fig.savefig(DIR / name)
    plt.close(fig)
    readme += [f"## 図{k:02d}", "", f"![図{k:02d}]({name})", "",
               "重なっている過去の波形は、自分の目でも似ていると思うか: はい / いいえ / 微妙", "", "メモ:", ""]
    went = "上" if row.act > 0 else "下"
    key.append(f"| 図{k:02d} | {'上' if row.dir > 0 else '下'} | {went} | {'当たり' if np.sign(row.act) == row.dir else '外れ'} |")

head = """# 目で見て確認: 「形が似ている」はあなたの目でもそう見えるか

前に作られたアプリにあった**波形の形合わせ**(60本の終値を同じ大きさにそろえ、DTWという方法で形の近さを測り、25%は山と谷の並びの一致を加える)を、そのまま移して使いました。
数字の上で「似ている」と選んだ波形が、人の目でも似ているかは、まだ誰も確かめていません。下の12枚に答えてください。

## 図の見方

- **太い黒**が「今の形」(判断する時点までの60本)。細い色の線が、過去から選ばれた**似ている順の上位5件**です(5通貨ペアの過去から選んでいます)。
- 上位5件の中に、同じ時期を数時間ずらした波形(同じ通貨で日時が近いもの)が入ることがあります。元のアプリは重複を除かないので、そのままにしています。
- どの線も、その60本の平均を0、ばらつきを1にそろえてあります。値段の高さや値幅の大きさの違いは消してあり、**形だけ**を比べています。
- **右の灰色の部分は、判断した時点では分からなかった「その後」**です。似ているかを答えるときは、灰色を手で隠して左側だけを見てください。
- 題の「上 ○件 / 下 ○件」は、上位30件がその24本後に上がったか下がったかの数です。
- 線は終値だけを結んでいます(ローソク足のヒゲは使っていません)。山と谷の並び(25%分)はヒゲも使うので、線の見た目と順位が少しずれることがあります。

## この12枚の選び方

- 1時間足、30件の向きが60%以上かたよった場面から、乱数(seed 20261223)で**当たり6枚・外れ6枚**を抜き、順番を混ぜました。見栄えでは選んでいません。
- 当たりと外れを同じ数にしているので、この12枚の当たり率は実際の成績ではありません(実際はおよそ半々で、コインと変わりませんでした)。
- どれが当たりかは一番下の表にあります。先に似ているかを答えてから見てください。

"""
tail = ["## 答え合わせ(先に上の質問に答えてから)", "", "| 図 | 30件の向き | 実際 | 結果 |", "|---|---|---|---|"] + key
(DIR / "README.md").write_text(head + "\n".join(readme) + "\n" + "\n".join(tail) + "\n")
hit = right.mean()
print("eligible", len(q), "hit rate of eligible", round(float(hit), 4), "font", jp)
