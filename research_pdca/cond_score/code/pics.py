"""EXPERIMENT (実験). Pictures into docs/research/round150/. python -B pics.py"""
import io, contextlib
from cond import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from PIL import Image
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = HERE.parents[1] / "docs/research/round150"
BAN = "観測専用 / READY通知不可 / 売買未使用　【実験】"
NAMES = {"1": "日足の向き", "2": "日足の戻し38.2〜78.6%", "3": "4時間横ばいの真ん中でない", "4": "転換線（抜けた山）", "5": "4時間の斜め線を抜けた", "6": "形が十分大きい",
         "8": "利益が損の2倍以上", "9": "すぐ上に壁がない", "10": "直前に急変なし", "11": "1時間の平均線より上", "12": "MACDが上", "13": "RSIが行き過ぎでない"}


def save(fig, name):
    buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); buf.seek(0)
    Image.open(buf).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(OUT / name, optimize=True)


def bar_chart():
    b = pd.read_csv(HERE / "tables/bands.csv"); b = b[b.band != "all"]
    fig, axs = plt.subplots(2, 1, figsize=(9, 8), dpi=100)
    fig.suptitle(BAN + "\n○の数ごとの結果（269回、1万通貨、2022/2〜2024/1）", fontsize=12)
    x = np.arange(4)
    for ax, col, ttl in zip(axs, ("net_pips", "win_pct"), ("合計 pips（100 pips = 1万円）", "勝率 %")):
        for o, dx, co, lab in (("A", -.21, "#2a78d6", "今の機械の降り方"), ("B", .21, "#eb6834", "決めた損切りと利確")):
            d = b[b.out == o]
            ax.bar(x + dx, d[col], .4, color=co, label=lab)
            for xi, v in zip(x + dx, d[col]): ax.text(xi, v, f"{v:+.0f}" if col == "net_pips" else f"{v:.0f}%", ha="center", va="bottom", fontsize=10)
        n = b[b.out == "A"].trades
        ax.set_xticks(x, [f"○{k}\n{v}回" for k, v in zip(("0〜4個", "5〜6個", "7〜8個", "9個以上"), n)])
        ax.set_title(ttl, fontsize=11, loc="left"); ax.margins(y=.18); ax.grid(axis="y", alpha=.3); ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    axs[0].legend(fontsize=10, frameon=False)
    fig.text(.5, .008, "「9以上」は2回だけ。比べられる数ではない。", ha="center", fontsize=11)
    fig.tight_layout(rect=(0, .02, 1, .94)); save(fig, "score_bands.png")


def candle(ax, x):
    o, h, l, c = (x[k] for k in "ohlc"); k = np.arange(len(o)); up = c >= o
    ax.vlines(k, l, h, color="#333", lw=.7)
    ax.bar(k[up], np.maximum(c - o, .004)[up], .7, o[up], color="white", edgecolor="#222", lw=.6, zorder=2)
    ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#333", zorder=2)
    ax.grid(alpha=.25); ax.tick_params(labelsize=8)


def level(ax, y, n, col, text, ls="-"):
    ax.plot([0, n + 1], [y, y], color=col, lw=1.4, ls=ls, zorder=4)
    ax.text(n + 2, y, f"{text} {y:.2f}", color=col, fontsize=9, va="center")


def sample(B, c, r, info, name, label):
    T, s = c["T"], c["side"]
    jst = pd.Timestamp(T) + JST
    fig = plt.figure(figsize=(12, 13), dpi=70)
    fig.text(.5, .992, BAN, ha="center", va="top", fontsize=13, color="#a00000")
    fig.text(.5, .972, f"{label}　{jst:%Y/%m/%d %H:%M}（日本時間）　{'買い' if s > 0 else '売り'}候補　○ {r['score']}/12（この時点までの足だけ）", ha="center", va="top", fontsize=14)
    for n_, (tf, num, box, ttl) in enumerate((("D", 60, [.05, .74, .78, .19], "日足：測る波（紫の矢印）と戻しの幅（黄色 38.2〜78.6%）"), ("H4", 90, [.05, .50, .78, .19], "4時間足：斜め線・転換線"),
                                            ("M5", 110, [.05, .25, .78, .20], "5分足：首の線・2点・損切り・利確"))):
        b = B[tf]; j = int(np.searchsorted(b["end"], T, side="right")); a = max(0, j - num)
        x = {k: b[k][a:j] for k in ("o", "h", "l", "c", "start")}; n = j - a
        ax = fig.add_axes(box); candle(ax, x); ax.set_title(ttl, fontsize=11, loc="left"); ax.set_xlim(-1, n + 1)
        lo, hi = x["l"].min(), x["h"].max()
        ticks = np.linspace(0, n - 1, 8).astype(int)
        ax.set_xticks(ticks, [f"{t:%m/%d}" if tf == "D" else f"{t:%m/%d %H時}" if tf == "H4" else f"{t:%H:%M}" for t in (pd.DatetimeIndex(x["start"][ticks]) + (pd.Timedelta("3h") if tf == "D" else JST))])
        if tf == "D":
            L, H = info["D_leg"]
            y1, y2 = (H - (H - L) * q for q in (.382, .786)); ax.axhspan(min(y1, y2), max(y1, y2), color="#ffb000", alpha=.22)
            seg = x["h"] if s > 0 else x["l"]; iH = int(np.argmin(np.abs(seg - H)))
            other = x["l"] if s > 0 else x["h"]; iL = int(np.argmin(np.abs(other[:iH + 1] - L)))
            ax.annotate("", (iH, H), (iL, L), arrowprops=dict(arrowstyle="->", color="#7a1fb4", lw=2))
            lo, hi = min(lo, L), max(hi, H)
        if tf == "H4" and info["line"]:
            i1, i2 = (int(np.searchsorted(b["start"], np.datetime64(t))) - a for t in info["line"])
            y = b["h"] if s > 0 else b["l"]; v1, v2 = y[i1 + a], y[i2 + a]
            xs = np.array([max(i1, 0), n]); ax.plot(xs, v1 + (v2 - v1) / (i2 - i1) * (xs - i1), color="#7a1fb4", lw=1.8, zorder=4)
        if tf == "H4" and np.isfinite(info["flip_level"]): level(ax, info["flip_level"], n, "#008a00", "転換線")
        if tf == "M5":
            for t in (c["t1"], c["t2"]):
                q = int(np.searchsorted(x["start"], t))
                if q < n: ax.plot(q, x["l"][q] if s > 0 else x["h"][q], "o", ms=13, mfc="none", mec="#0055cc", mew=2, zorder=5)
            level(ax, c["neck"], n, "#c06000", "首の線"); level(ax, c["stop"], n, "#d00000", "損切り")
            if np.isfinite(info["target"]):
                level(ax, info["target"], n, "#008a00", "利確"); lo, hi = min(lo, info["target"]), max(hi, info["target"])
            lo, hi = min(lo, c["stop"]), max(hi, c["stop"])
            entry = x["c"][-1]; ax.plot(n - 1, entry, "^" if s > 0 else "v", ms=12, color="#0055cc", zorder=6)
            ax.text(n + 2, entry, f"入る所 {entry:.2f}", color="#0055cc", fontsize=9, va="center")
        elif np.isfinite(info["target"]) and tf == "H4":
            level(ax, info["target"], n, "#008a00", "利確", "--"); hi, lo = max(hi, info["target"]), min(lo, info["target"])
        pad = (hi - lo) * .05; ax.set_ylim(lo - pad, hi + pad)
    for k, key in enumerate(SC):
        col, row = divmod(k, 6)
        fig.text(.07 + .46 * col, .20 - .026 * row, f"{'○' if r[key] else '×'}　{NAMES[key]}", fontsize=13, color="#008a00" if r[key] else "#d00000")
    if s < 0: fig.text(.07, .035, "売りは上下を逆にして読む（下がる向き＝良い、壁＝下の床）", fontsize=11)
    if not np.isfinite(info["target"]): fig.text(.55, .035, "利確にできる手前の山（谷）がない", fontsize=11)
    save(fig, name)


def main_():
    bar_chart()
    with contextlib.redirect_stdout(io.StringIO()):
        X = zs.Env(); C = make2.candidates(X)
    B = all_bars(load()); st = X.m["start"]
    D = pd.read_csv(HERE / "tables/conditions.csv")
    rng = np.random.default_rng(SEED)
    for tag, lab, pool in (("top", "○が多い組(9以上)", D.n[D.score >= 9].values), ("bottom", "○が少ない組(0〜4)", D.n[D.score <= 4].values)):
        for k, n in enumerate(rng.choice(pool, 2, replace=False), 1):
            c = C[n]; s = c["s"]
            c.update(T=X.m["end"][s["i"]], side=s["side"], neck=float(s["neck"]), p1=float(s["p1"]), p2=float(s["p2"]), stop=float(s["stop"]),
                     t1=st[s["i1"]].astype("datetime64[ns]"), t2=st[s["i2"]].astype("datetime64[ns]"))
            r, info = conditions(B, c)
            sample(B, c, r, info, f"sample_{tag}{k}.png", lab)
            print(tag, k, int(n), D.entry_jst[n], r["score"])


main_()
