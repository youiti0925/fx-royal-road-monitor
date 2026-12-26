"""5つ全部そろった場面から、種 20261227 で6枚(15分足3・5分足3)を選んで描く。良い物を選び直さない。
絵は判断の足まで。その後の足は描かない。
    python charts.py"""
import random
import sys

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

import five as F
from scan import HIGHER

SEED = 20261227
OUT = F.HERE / "charts"
OUT.mkdir(exist_ok=True)
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
JA = dict(M15="15分足", M5="5分足", H4="4時間足", H1="1時間足")
CANDLE = dict(pin="下ひげの長い足(ピンバー)", engulf="包み足", big="大きい足")


def pick():
    """機会(同じ向き・同じ山の後の押し)ごとに最初の1件にしてから、足ごとに3件をくじ引き。"""
    rng = random.Random(SEED)
    out = []
    for tf in ("M15", "M5"):
        x = pd.read_csv(F.HERE / f"tables/all_five_{tf}.csv", encoding="utf-8-sig")
        x = x.sort_values("time").drop_duplicates(["side", "swing"])
        chosen = rng.sample(range(len(x)), min(3, len(x)))
        out += [(tf, x.iloc[j]) for j in sorted(chosen)]
    return out


def candles(ax, o, h, l, c):
    for x in range(len(o)):
        col = "#2a9d68" if c[x] >= o[x] else "#d9534f"
        ax.plot([x, x], [l[x], h[x]], color=col, lw=0.8)
        ax.add_patch(plt.Rectangle((x - 0.32, min(o[x], c[x])), 0.64, max(abs(c[x] - o[x]), (h[x] - l[x]) * 0.02 + 1e-6), color=col))


def pullback_level(book, htf, s, m):
    """向きを守っている押し安値(戻り高値)の値段: 向きの端より前の、確定した最後の谷(山)。five.dow と同じ決め方。"""
    hb = book.bar(htf)
    k = book.P["k"]
    _, ext = book.dow(htf)
    hi, lo = F.pivot_flags(hb.h.values, hb.l.values, k)
    flag, price = (lo, hb.l.values) if s > 0 else (hi, hb.h.values)
    e = int(ext[m - 1])
    at = np.nonzero(flag[:min(e, m - k)])[0]
    j = int(at[-1])
    return float(price[j]), j


def draw(book, tf, r, name):
    s, i, p, swing = int(r.side), int(r.i), int(r.p), int(r.swing)
    D = book.side(tf, 1)                 # 絵は実際の値段
    M = book.side(tf, s)                 # 決まりは向きをそろえた配列
    P = book.P
    g = F.grounds(M, p, i, P)
    assert g["g2_flip"] and g["g3_ma"] and g["g4_osc"] and g["g5_pa"]
    level, q_hi, brk = g["flip"]
    q = g["div_q"]
    j, kind = g["pa"]
    entry = D.c[i]
    stop = s * (M.l[p] - P["stop"] * M.a[p])
    top = s * M.h[swing:p + 1].max()
    two = entry + 2 * (entry - stop)
    T = D.end[i]
    first = max(0, min(q_hi - 10, i - 90))
    first = max(first, i - 200)
    X = np.arange(first, i + 1)
    n = len(X)

    fig = plt.figure(figsize=(13, 10))
    gs = fig.add_gridspec(3, 1, height_ratios=[1.2, 3, 1], hspace=0.28)
    # 上: 上位足の向き
    htf = HIGHER[tf]
    hb = book.bar(htf)
    state, _ = book.dow(htf)
    m = book.closed(htf, T)
    a0 = max(0, m - 70)
    ax0 = fig.add_subplot(gs[0])
    v = hb.iloc[a0:m]
    candles(ax0, v.o.values, v.h.values, v.l.values, v.c.values)
    keep, keep_i = pullback_level(book, htf, s, m)
    ax0.axhline(keep, color="#c0392b", lw=1.2, ls="--")
    ax0.text(len(v) + 0.5, keep, f"{'押し安値' if s > 0 else '戻り高値'} {keep:.3f}", color="#c0392b", va="center", fontsize=9)
    ax0.set_xlim(-2, len(v) + 14)
    ax0.set_title(f"{JA[htf]}: 目線は{'上(買いだけ)' if s > 0 else '下(売りだけ)'}(赤い線を終値で割るまで同じ)", fontsize=12)
    ax0.set_xticks([])

    ax = fig.add_subplot(gs[1])
    candles(ax, D.o[first:i + 1], D.h[first:i + 1], D.l[first:i + 1], D.c[first:i + 1])
    ax.plot(range(n), D.ema[first:i + 1], color="#e08a00", lw=1.6, label="25本の移動平均(EMA)")
    ax.plot([max(q_hi - first, 0), n + 3], [s * level] * 2, color="#1f4fa0", lw=1.6, label="線(抜けた山が支えに変わった所)")
    if q_hi >= first:
        ax.plot([q_hi - first], [s * level], "o", color="#1f4fa0")
    if g["slope"]:
        q1, q2 = g["slope"]
        xs = np.arange(max(q1, first), i + 1)
        ax.plot(xs - first, s * (M.l[q1] + (M.l[q2] - M.l[q1]) / (q2 - q1) * (xs - q1)), color="#7a4fb5", lw=1.2, ls="-.", label="斜めの支え線")
    tip = D.l[p] if s > 0 else D.h[p]
    ax.annotate("支えを試した端", (p - first, tip), xytext=(p - first - n * 0.16, tip - s * 2.5 * D.a[i]), arrowprops=dict(arrowstyle="->"), fontsize=10)
    lo_, hi_ = min(D.l[first:i + 1].min(), stop, two), max(D.h[first:i + 1].max(), stop, two)
    gap, used = (hi_ - lo_) * 0.04, []
    for value, text, col, ls in ((entry, f"入る(終値) {entry:.3f}", "#000000", "-"), (stop, f"損切り {stop:.3f}", "#c0392b", "--"),
                                 (top, f"前の{'高値' if s > 0 else '安値'} {top:.3f}", "#1e7d46", "--"), (two, f"損切り幅の2倍 {two:.3f}", "#1e7d46", ":")):
        ax.plot([n - 8, n + 3], [value] * 2, color=col, ls=ls, lw=1.6)
        y = value
        while any(abs(y - u) < gap for u in used):
            y += s * gap / 4
        used.append(y)
        ax.text(n + 4, y, text, color=col, va="center", fontsize=10)
    ax.plot([n - 1], [entry], marker="^" if s > 0 else "v", ms=12, color="black")
    ax.set_xlim(-2, n + 24)
    ax.legend(loc="upper left" if s > 0 else "lower left", fontsize=9)
    ticks = list(range(0, n, max(n // 6, 1)))
    jst = pd.DatetimeIndex(D.t[first:i + 1]) + pd.Timedelta(hours=9)
    ax.set_xticks(ticks, [jst[k].strftime("%m/%d %H:%M") for k in ticks], fontsize=9)
    rr = (top - entry) / (entry - stop)
    ax.set_title(f"{JA[tf]}: 値動き={CANDLE[kind]} / 前の{'高値' if s > 0 else '安値'}までは損切り幅の {rr:.2f} 倍", fontsize=12)

    ax2 = fig.add_subplot(gs[2], sharex=ax)
    macd, sig = s * M.macd[first:i + 1], s * M.sig[first:i + 1]
    ax2.bar(range(n), macd - sig, color="#bbbbbb")
    ax2.plot(range(n), macd, color="#1f4fa0", label="MACD")
    ax2.plot(range(n), sig, color="#d9534f", label="シグナル")
    if q >= first:
        ax2.plot([q - first, p - first], [s * M.macd[q], s * M.macd[p]], color="black", lw=2)
        ax.plot([q - first, p - first], [D.l[q], D.l[p]] if s > 0 else [D.h[q], D.h[p]], color="black", lw=2)
    ax2.axhline(0, color="#777777", lw=0.6)
    ax2.legend(loc="upper left", fontsize=8)
    ax2.set_title("黒い線: 値段は" + ("安値を切り下げ、MACD は切り上げ" if s > 0 else "高値を切り上げ、MACD は切り下げ"), fontsize=11)
    when = (pd.Timestamp(T) + pd.Timedelta(hours=9)).strftime("%Y-%m-%d %H:%M")
    fig.suptitle(f"{name}  ドル円 {'買い' if s > 0 else '売り'}  判断の時刻 {when}(日本時間)  ここより後は描いていない", fontsize=14, y=0.94)
    fig.savefig(OUT / f"{name}.png", dpi=90, bbox_inches="tight")
    plt.close(fig)
    return dict(絵=name, 足=tf, 向き="買い" if s > 0 else "売り", 判断の時刻_UTC=pd.Timestamp(T), 入る=round(entry, 3), 損切り=round(stop, 3),
                前の山=round(top, 3), 前の山まで何倍=round(rr, 2), 損切り幅_銭=round(abs(entry - stop) * 100, 1),
                線=round(s * level, 3), 値動き=CANDLE[kind])


def main():
    book = F.Book(F.load_m1())
    rows = [draw(book, tf, r, f"c{n}") for n, (tf, r) in enumerate(pick(), 1)]
    pd.DataFrame(rows).to_csv(F.HERE / "tables/charts.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string())


if __name__ == "__main__":
    main()
