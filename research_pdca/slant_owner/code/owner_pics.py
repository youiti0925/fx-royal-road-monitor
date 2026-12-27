"""python -B owner_pics.py : 32 pictures in docs/research/round129. 観測専用. No totals."""
from rule import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

OUT = ROOT / "docs/research/round129"
JST = pd.Timedelta("9h")
BANNER = "観測専用 / READY通知不可 / 売買未使用"
EDGES = pd.date_range("2022-02-11", "2024-02-01", periods=11)
SUP, RES, XSUP, XRES = "#1560d0", "#e06c00", "#7a20c0", "#c00060"


def colour(sg, cross):
    return (XSUP if sg > 0 else XRES) if cross else (SUP if sg > 0 else RES)


def candles(ax, B, i0, i1):
    o, h, l, c = (x[i0:i1] for x in (B.o, B.h, B.l, B.c))
    k = np.arange(i1 - i0); up = c >= o
    ax.vlines(k, l, h, color="#555", lw=1.2, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .005)[up], .7, o[up], color="white", edgecolor="#555", lw=.9, zorder=3)
    ax.bar(k[~up], np.maximum(o - c, .005)[~up], .7, c[~up], color="#888", edgecolor="#555", lw=.9, zorder=3)


def draw(job):
    path, tf, W, t0, t1, title, mode = job          # mode: "o1"/"hold" bands, "h1", "cmp" two-point behind
    B = H4 if tf == "H4" else H1
    i0, i1 = int(B.start.searchsorted(t0)), int(B.start.searchsorted(t1))
    n = i1 - i0
    fig, ax = plt.subplots(figsize=(24, 17), dpi=100)
    fig.subplots_adjust(left=.05, right=.965, top=.875, bottom=.17)
    candles(ax, B, i0, i1)
    span = B.h[i0:i1].max() - B.l[i0:i1].min()
    ylo, yhi = B.l[i0:i1].min() - .09 * span, B.h[i0:i1].max() + .09 * span

    def seg(z, p, q, **kw):
        p, q = max(p, i0), min(q, i1 - 1)
        if q > p: ax.plot([p - i0, q - i0], [val(z, p), val(z, q)], **kw)

    two = 0
    if mode in ("o1", "hold"):
        W_ = slant.W
        for zs in (v for k, v in W_.build().items() if k in ("L1", "L2")):
            for z in zs:
                last = B.n - 1 if z["end"] is None else z["end"]
                if z["born"] >= i1 or last < i0 or not ylo <= z["price"] <= yhi: continue
                ax.plot([max(z["born"], i0) - i0 - .5, min(last, i1 - 1) - i0 + .5], [z["price"]] * 2, color="#bbb", lw=1.4, zorder=1)
    if mode == "cmp":
        for z in slant.build(slant.h4_points(2.0)):
            last = B.n - 1 if z["end"] is None else z["end"]
            a, b = max(z["born"], i0), min(last, i1 - 1)
            if a >= b or not ((val(z, np.arange(a, b + 1)) >= ylo) & (val(z, np.arange(a, b + 1)) <= yhi)).any(): continue
            two += 1
            f = last if z["flip"] is None else z["flip"]
            seg(z, z["born"], f, color="#999", lw=1.5, zorder=4)
            seg(z, f, last, color="#999", lw=1.5, ls=(0, (4, 3)), zorder=4)

    lines, runs, _ = DATA[tf, W, mode == "hold"]
    vis, used = {}, []
    for r in runs:
        if r["end"] < i0 or r["born"] >= i1: continue
        u = np.arange(max(r["born"], i0), min(r["end"], i1 - 1) + 1)
        if not ((val(r, u) >= ylo) & (val(r, u) <= yhi)).any(): continue
        vis.setdefault(r["key"], []).append(r)
    ncross = 0
    for key, rs in vis.items():
        z = lines[key]; col = colour(z["sg"], z["cross"]); ncross += z["cross"]
        first = min(r["born"] for r in rs)
        seg(z, z["x0"], first, color=col, lw=1.6, ls=":", alpha=.6, zorder=4)      # not yet known
        for r in rs:
            f = r["end"] if r["flip"] is None else r["flip"]
            seg(r, r["born"] - 1, f, color=col, lw=4.2, zorder=6, solid_capstyle="butt")
            if r["flip"] is not None: seg(r, r["flip"], r["end"], color=col, lw=2.6, ls=(0, (4, 3)), zorder=6)
            x = r["born"] - 1                                                       # found at this bar's close
            if i0 <= x < i1 and ylo <= val(r, x) <= yhi:
                ax.plot([x - i0] * 2, [val(r, x) - .016 * span, val(r, x) + .016 * span], color=col, lw=5, zorder=7)
        for x, v, m, s in [(z["x0"], z["v0"], "D", 13), (z["x2"], z["v2"], "D", 13)] + [(x, v, "o", 12) for x, v in z["pts"]]:
            if i0 <= x < i1 and ylo <= v <= yhi:
                ax.plot(x - i0, v, m, ms=s, mfc="none", mec=col, mew=2.4, zorder=8)
        for r in rs:
            for bar, sg, res in touches(B, r):
                if i0 <= bar < i1 and ylo <= val(r, bar) <= yhi:
                    ax.plot(bar - i0, val(r, bar), "o", ms=10, color={1: "#0a9a3c", -1: "#d00000", 0: "#999"}[res],
                            mec="white", mew=1.2, zorder=9)
        x = min(max(first - 1, i0), i1 - 1)
        yv = float(np.clip(val(z, x), ylo + .03 * span, yhi - .03 * span))
        x -= i0
        for _k in range(12):
            if not any(abs(x - px) < n * .022 and abs(yv - py) < .025 * (yhi - ylo) for px, py in used): break
            yv += (-.026 if z["sg"] > 0 else .026) * (yhi - ylo)
        used.append((x, yv))
        ax.annotate(f"{z['no']}", (x, yv), fontsize=20, color=col, ha="center", va="top" if z["sg"] > 0 else "bottom",
                    xytext=(0, -9 if z["sg"] > 0 else 9), textcoords="offset points", zorder=10,
                    bbox=dict(fc="white", ec="none", alpha=.8, pad=.5))
    ax.set_xlim(-1, n + 1); ax.set_ylim(ylo, yhi)
    jst = B.start[i0:i1] + JST
    if tf == "H4":
        marks = [i for i in range(n) if i == 0 or jst[i].isocalendar().week != jst[i - 1].isocalendar().week]
        if len(marks) > 1 and marks[1] < 14: marks = marks[1:]
    else:
        marks = [i for i in range(n) if i == 0 or jst[i].day != jst[i - 1].day and jst[i].weekday() < 5]
        if len(marks) > 1 and marks[1] < 14: marks = marks[1:]
    ax.set_xticks(marks, [f"{jst[i].month}/{jst[i].day}" for i in marks]); ax.tick_params(labelsize=22); ax.grid(alpha=.2)
    fig.text(.5, .993, BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .952, f"{title}　{jst[0]:%Y/%m/%d}〜{jst[-1]:%Y/%m/%d}（日本時間）", ha="center", va="top", fontsize=30)
    sub = f"持ち主の引き方（振り返る本数 {W}本＝AIの仮の値）　この画面の線 {len(vis)}本（うち実体を横切る {ncross}本）"
    if mode == "cmp": sub = f"色の線＝持ち主の引き方（{W}本）{len(vis)}本　灰色の細い線＝前回の「2点を結ぶだけ」{two}本"
    if mode == "hold": sub = f"参考：一度引いた線は抜けるまで持ち続ける読み方（{W}本）　この画面の線 {len(vis)}本（実体を横切る {ncross}本）"
    fig.text(.5, .918, sub, ha="center", va="top", fontsize=27)
    fig.text(.012, .006,
             "決まり：期間の一番安い所（高い所）から引く／両端は20本以上離す／両端の他に2回以上タッチ／何本もある時は一番急な1本\n"
             "青＝下の線　橙＝上の線　紫・赤紫＝両端の間でろうそくの実体を横切る線（捨てるかは未決）　◇＝両端　○＝タッチに数えた山・谷\n"
             "太い実線＝線として生きている　短い縦棒＝線が見つかった足　点々＝まだ分からなかった間　破線＝終値で抜けた後（値段の近くにある間だけ）\n"
             "緑●＝その後 線に来て値幅1本分はなれた　赤●＝先に終値で抜けた　灰●＝まだ決まらない　数字＝線の番号"
             + ("　灰色の横線＝水平線" if mode in ("o1", "hold") else "") + "\n"
             f"タッチのゆるさ＝平均の値幅の{TOL}倍　【AI の仮の値・未決】",
             fontsize=22, va="bottom")
    fig.savefig(path); plt.close(fig)


DATA = {("H4", 60, False): build(H4, 60), ("H4", 120, False): build(H4, 120), ("H1", 60, False): build(H1, 60),
        ("H4", 60, True): build(H4, 60, hold=True)}

if __name__ == "__main__":
    from multiprocessing import Pool
    jobs = []
    for no in range(1, 11):
        for W in (60, 120):
            jobs.append((OUT / f"O1_{W}_{no:02d}.png", "H4", W, EDGES[no - 1], EDGES[no], f"ドル円 4時間足 {no}/10", "o1"))
    for m, days in (("2022-06", 30), ("2023-06", 30)):
        cuts = [pd.Timestamp(f"{m}-01"), pd.Timestamp(f"{m}-11"), pd.Timestamp(f"{m}-21"), pd.Timestamp(f"{m}-01") + pd.DateOffset(months=1)]
        for i in range(3):
            jobs.append((OUT / f"O2_H1_{m}_{i + 1}.png", "H1", 60, cuts[i], cuts[i + 1], f"ドル円 1時間足 {m} {i + 1}/3", "h1"))
    for no in (1, 5, 8):
        jobs.append((OUT / f"CMP_{no:02d}.png", "H4", 60, EDGES[no - 1], EDGES[no], f"ドル円 4時間足 {no}/10 くらべ", "cmp"))
        jobs.append((OUT / f"HOLD_{no:02d}.png", "H4", 60, EDGES[no - 1], EDGES[no], f"ドル円 4時間足 {no}/10", "hold"))
    with Pool(2) as p:
        p.map(draw, jobs)
    print(len(jobs))
