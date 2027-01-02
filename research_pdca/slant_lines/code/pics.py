"""python -B pics.py : 33 pictures in docs/research/round128. 観測専用. No totals."""
from slant import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

OUT = ROOT / "docs/research/round128"
JST = pd.Timedelta("9h")
BANNER = "観測専用 / READY通知不可 / 売買未使用"
EDGES = pd.date_range("2022-02-11", "2024-02-01", periods=11)     # same 10 strips as watch_lines
SUP, RES = "#1560d0", "#e06c00"
THREE = {"S1": "#1560d0", "S2": "#c0008a", "S3": "#0a8a8a"}
SETS = build_all()
TOUCHES = {k: [touches(z) for z in zs] for k, zs in SETS.items()}
FLAT = [z for k, zs in W.build().items() if k in ("L1", "L2") for z in zs]


def candles(ax, i0, i1):
    o, h, l, c = (x[i0:i1] for x in (O, Hi, Lo, C))
    k = np.arange(i1 - i0); up = c >= o
    ax.vlines(k, l, h, color="#555", lw=1.2, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .01)[up], .7, o[up], color="white", edgecolor="#555", lw=.9, zorder=3)
    ax.bar(k[~up], np.maximum(o - c, .01)[~up], .7, c[~up], color="#777", edgecolor="#555", lw=.9, zorder=3)


def draw(keys, no, path):
    t = pd.DatetimeIndex(H["start"])
    i0, i1 = int(t.searchsorted(EDGES[no - 1])), int(t.searchsorted(EDGES[no]))
    n = i1 - i0
    fig, ax = plt.subplots(figsize=(24, 17), dpi=100)
    fig.subplots_adjust(left=.05, right=.965, top=.875, bottom=.165)
    candles(ax, i0, i1)
    span = Hi[i0:i1].max() - Lo[i0:i1].min()
    ylo, yhi = Lo[i0:i1].min() - .07 * span, Hi[i0:i1].max() + .07 * span
    combined = len(keys) > 1
    if combined:
        for z in FLAT:
            last = N - 1 if z["end"] is None else z["end"]
            if z["born"] >= i1 or last < i0 or not ylo <= z["price"] <= yhi: continue
            ax.plot([max(z["born"], i0) - i0 - .5, min(last, i1 - 1) - i0 + .5], [z["price"]] * 2, color="#aaa", lw=1.6, zorder=1)
    shown, used = [], []
    for key in keys:
        count = 0
        for no_, (z, T) in enumerate(zip(SETS[key], TOUCHES[key]), 1):
            last = N - 1 if z["end"] is None else z["end"]
            a, b = max(z["born"], i0), min(last, i1 - 1)
            if a > b: continue
            y = val(z, np.arange(a, b + 1))
            if not ((y >= ylo) & (y <= yhi)).any(): continue
            count += 1
            flip = z["flip"]
            third = z["third"]
            cuts = sorted({z["born"], last} | {x for x in (flip, third) if x is not None and z["born"] < x < last})
            for p, q in zip(cuts, cuts[1:]) if len(cuts) > 1 else [(z["born"], last)]:
                broken = flip is not None and p >= flip
                sg = -z["sg"] if broken else z["sg"]
                col = THREE[key] if combined else (SUP if sg > 0 else RES)
                thick = third is not None and p >= third
                u, v = max(p, i0), min(q, i1 - 1)
                if u > v: continue
                ax.plot([u - i0, v - i0], [val(z, u), val(z, v)], color=col, lw=6.5 if thick else 2.8,
                        ls=(0, (4, 3)) if broken else "-", zorder=5)
            col = THREE[key] if combined else (SUP if z["sg"] > 0 else RES)
            if i0 <= z["born"] < i1 and ylo <= val(z, z["born"]) <= yhi:          # the line can be drawn from here
                x, yb = z["born"] - i0, val(z, z["born"])
                ax.plot([x, x], [yb - .018 * span, yb + .018 * span], color=col, lw=5, zorder=6)
            # number (so that one line can be pointed at) : at the first visible bar of the line
            m = np.flatnonzero((y >= ylo + .02 * span) & (y <= yhi - .02 * span))
            if len(m):
                x, yv = a + int(m[0]) - i0, float(y[m[0]])
                while any(abs(x - px) < n * .018 and abs(yv - py) < .022 * (yhi - ylo) for px, py in used): x += n * .018
                used.append((x, yv))
                ax.annotate((f"{no_}" if not combined else f"{key[1]}-{no_}") + ("（3点）" if third is not None and third < i1 else ""), (x, yv), fontsize=18, color=col, ha="center",
                            va="bottom" if z["sg"] < 0 else "top", xytext=(0, 5 if z["sg"] < 0 else -5),
                            textcoords="offset points", zorder=9, bbox=dict(fc="white", ec="none", alpha=.75, pad=.5))
            if not combined:                  # the points the line was made from
                for k_, (x, v) in enumerate(z["pts"]):
                    if i0 <= x < i1 and ylo <= v <= yhi:
                        ax.plot(x - i0, v, "D", ms=11, mfc="none", mec="black", mew=1.8, zorder=7)
                x1 = max(z["x0"], i0); x2 = min(z["born"], i1 - 1)
                if x2 > x1:           # before the line could be known: faint dots only
                    ax.plot([x1 - i0, x2 - i0], [val(z, x1), val(z, x2)], color="#999", lw=1.3, ls=":", zorder=4)
            for bar, sg, res in T:
                if i0 <= bar < i1 and ylo <= val(z, bar) <= yhi:
                    ax.plot(bar - i0, val(z, bar), "o", ms=10 if combined else 13,
                            color={1: "#0a9a3c", -1: "#d00000", 0: "#999"}[res], mec="white", mew=1.5, zorder=8)
        shown.append(count)
    ax.set_xlim(-1, n + 1); ax.set_ylim(ylo, yhi)
    jst = t[i0:i1] + JST
    weeks = [i for i in range(n) if i == 0 or jst[i].isocalendar().week != jst[i - 1].isocalendar().week]
    if len(weeks) > 1 and weeks[1] < 14: weeks = weeks[1:]
    ax.set_xticks(weeks, [f"{jst[i].month}/{jst[i].day}" for i in weeks]); ax.tick_params(labelsize=22); ax.grid(alpha=.2)
    fig.text(.5, .993, BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    what = "斜め線3種を重ねた（青=S1　紫=S2　緑青=S3　灰色の横線=水平線L1とL2）" if combined else NAMES[keys[0]]
    fig.text(.5, .952, f"ドル円 4時間足 {no}/10　{jst[0]:%Y/%m/%d}〜{jst[-1]:%Y/%m/%d}（日本時間）", ha="center", va="top", fontsize=30)
    fig.text(.5, .918, what + "　見える斜め線：" + "・".join(f"{v}本" for v in shown), ha="center", va="top", fontsize=28)
    col = "線の色＝引き方" if combined else "青＝下で支える線　橙＝上で押さえる線　黒い◇＝線を結んだ山・谷　灰色の点々＝まだ線が分からなかった間"
    fig.text(.015, .008,
             col + "\n実線＝抜ける前　破線＝終値で抜けた後（反対側から触れる所を見る。終値で戻ったら終わり）\n"
             "細い線＝点が2つだけ　太い線＝3つめの山・谷も線に乗った後（資料は3点以上）　太い短い縦棒＝線が引けるようになった足\n"
             "緑の●＝線に来て、抜ける前に4時間足の平均の値幅1本分はなれた　赤の●＝先に終値で抜けた　灰の●＝まだ決まらない　小さい数字＝線の番号",
             fontsize=23, va="bottom")
    fig.savefig(path); plt.close(fig)


def job(a):
    draw(*a)


if __name__ == "__main__":
    from multiprocessing import Pool
    jobs = [([k], n, OUT / f"{k}_{n:02d}.png") for k in SETS for n in range(1, 11)]
    jobs += [(list(SETS), n, OUT / f"ALL_{n:02d}.png") for n in (1, 5, 9)]
    with Pool(2) as p:
        p.map(job, jobs)
    print(len(jobs))
