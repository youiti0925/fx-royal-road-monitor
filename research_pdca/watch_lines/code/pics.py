"""python -B pics.py : 33 pictures. 観測専用. No totals."""
from lines import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

OUT = ROOT / "docs/research/round121"
JST = pd.Timedelta("9h")
BANNER = "観測専用 / READY通知不可 / 売買未使用"
EDGES = pd.date_range("2022-02-11", "2024-02-01", periods=11)     # same 10 strips as round113
SUP, RES = "#1560d0", "#e06c00"
THREE = {"L1": "#1560d0", "L2": "#c0008a", "L3": "#d98c00"}
SETS = build()
TOUCHES = {k: [touches(z) for z in zs] for k, zs in SETS.items()}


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
    fig.subplots_adjust(left=.05, right=.93, top=.875, bottom=.135)
    candles(ax, i0, i1)
    span = Hi[i0:i1].max() - Lo[i0:i1].min()
    ylo, yhi = Lo[i0:i1].min() - .07 * span, Hi[i0:i1].max() + .07 * span
    combined = len(keys) > 1
    shown, labels = {k: 0 for k in keys}, []
    for key in keys:
        for z, T in zip(SETS[key], TOUCHES[key]):
            L = z["price"]
            last = N - 1 if z["end"] is None else z["end"]
            if z["born"] >= i1 or last < i0 or not ylo <= L <= yhi: continue
            shown[key] += 1
            flip = z["flip"]
            for a, b, sg, ls in ((z["born"], last if flip is None else flip, z["sg"], "-"),
                                 (None if flip is None else flip, last, -z["sg"], (0, (6, 4)))):
                if a is None or b < i0 or a >= i1: continue
                col = THREE[key] if combined else (SUP if sg > 0 else RES)
                lw = {"L1": 8, "L2": 4.6, "L3": 2.4}[key] if combined else 3.2      # nested widths: same price stays visible
                if combined and key == "L3": col = "#ffb000"
                ax.plot([max(a, i0) - i0 - .5, min(b, i1 - 1) - i0 + .5], [L, L], color=col, lw=lw, ls=ls, zorder=5)
            if i0 <= z["born"] < i1:          # start of the line: thick tick
                col = THREE[key] if combined else (SUP if z["sg"] > 0 else RES)
                ax.plot([z["born"] - i0 - .5] * 2, [L - .018 * span, L + .018 * span], color=col, lw=5, zorder=6)
            if not combined:                  # the points the line was made from
                for x, v in z["pts"]:
                    if i0 <= x < i1:
                        ax.plot(x - i0, v, "D", ms=13, mfc="none", mec="black", mew=2.2, zorder=7)
                        ax.plot([x - i0, min(z["born"], i1 - 1) - i0], [v, L], color="black", lw=1, ls=":", zorder=4)
            for bar, sg, res in T:
                if i0 <= bar < i1:
                    ax.plot(bar - i0, L, "o", ms=11 if combined else 14, color={1: "#0a9a3c", -1: "#d00000", 0: "#999"}[res],
                            mec="white", mew=1.5, zorder=8)
            if last >= i0:
                labels.append((L, f"{L:.2f}" + (f" {key}" if combined else ""), THREE[key] if combined else "#222", last >= i1 - 1))
    # price labels at the right edge, pushed apart
    y_prev = -1e9
    for L, text, col, reaches in sorted(labels):
        y = max(L, y_prev + .019 * (yhi - ylo)); y_prev = y
        ax.annotate(text, xy=(n, L), xytext=(n + n * .012, y), fontsize=19, color=col if reaches else "#999", va="center",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color="#bbb", lw=.8))
    ax.set_xlim(-1, n); ax.set_ylim(ylo, yhi)
    jst = t[i0:i1] + JST
    weeks = [i for i in range(n) if i == 0 or jst[i].isocalendar().week != jst[i - 1].isocalendar().week]
    if len(weeks) > 1 and weeks[1] < 14: weeks = weeks[1:]      # first labels overlapped
    ax.set_xticks(weeks, [f"{jst[i].month}/{jst[i].day}" for i in weeks]); ax.tick_params(labelsize=22); ax.grid(alpha=.2)
    fig.text(.5, .993, BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    what = "3つの引き方を重ねた（青=L1　紫=L2　橙=L3）" if combined else NAMES[keys[0]]
    fig.text(.5, .952, f"ドル円 4時間足 {no}/10　{jst[0]:%Y/%m/%d}〜{jst[-1]:%Y/%m/%d}（日本時間）", ha="center", va="top", fontsize=30)
    fig.text(.5, .918, what + "　この画面に見える線：" + "・".join(f"{v}本" for v in shown.values()), ha="center", va="top", fontsize=30)
    col = ("線の色＝引き方（青=L1、紫=L2、橙=L3）" if combined else "青の線＝下で支える線　橙の線＝上で押さえる線　黒い◇＝線を作った山・谷")
    fig.text(.015, .008,
             col + ("　同じ値段に重なる線は 太い青の中に紫、その中に橙" if combined else "") + "\n実線＝最初の役目のまま　破線＝一度抜けて役目が入れ替わった後　太い短い縦棒＝線が引けるようになった足（それより前は分からない）\n"
             "緑の●＝線に来て、抜ける前に4時間足の平均の値幅1本分はなれた（はね返った）　赤の●＝先に終値で抜けた　灰の●＝まだ決まらない\n"
             "値段の外にある線は描いていない。右の数字＝線の値段（灰色はこの画面の途中で消えた線）",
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
