"""python -B pics.py : contact sheets in docs/research/round107. Recognition only, no trade outcomes."""
from box import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round107"; OUT.mkdir(parents=True, exist_ok=True)
TB = Path(__file__).resolve().parents[1] / "tables"
BANNER = "観測専用 / READY通知不可 / 売買未使用"
NAME = dict(D="日足", H4="4時間足")
B = bars()
OLD = {tf: wave_states(B[tf], "V2")[1] for tf in ("D", "H4")}
NEW = {tf: recognise(B[tf], MAIN) for tf in ("D", "H4")}
T = {tf: clock(B[tf]) for tf in ("D", "H4")}
WHY = dict(V="不合格:V字(下げて上げる/上げて下げるだけ)", trend="不合格:一方向の動き", other="不合格:天井と床がそろっていない")


def candles(ax, tf, a, z):
    b = B[tf]; i = np.arange(a, z); o, h, l, c = (b[k][a:z] for k in "ohlc"); up = c >= o
    ax.vlines(i, l, h, color="#555", lw=1)
    ax.bar(i[up], np.maximum(c - o, .003)[up], .7, o[up], color="white", edgecolor="#555", lw=.8, zorder=2)
    ax.bar(i[~up], (o - c)[~up], .7, c[~up], color="#555", edgecolor="#555", lw=.8, zorder=2)
    ax.set_xlim(a - 1, z); ax.margins(y=.08); ax.tick_params(labelsize=17)


def ticks(ax, tf, a, z, n=5):
    t = T[tf]; s = list(range(a, z, max(1, (z - a) // n)))
    ax.set_xticks(s, [f"{t[i].year % 100}/{t[i].month}/{t[i].day}" for i in s])


def shade(ax, tf, x, color, last):
    z = x["end"] if x["end"] is not None else last
    ax.add_patch(Rectangle((x["left"] - .5, x["bot"]), z - x["left"] + 1, x["top"] - x["bot"], fc=color, alpha=.22, ec="#222", lw=2.5, zorder=1))


def marks(ax, x, a, z):
    for e, k, p in x["visits"]:
        if a <= k < z: ax.plot(k, p, "v" if e == "C" else "^", ms=15, color="#c00000" if e == "C" else "#1560c0", zorder=5)


def one(ax, tf, x, new, tag):
    n = len(B[tf]["c"]); z = x["end"] if x["end"] is not None else n
    pad = max(20, (z - x["left"]) // 3); a, b_ = max(0, x["left"] - pad), min(n, z + pad)
    candles(ax, tf, a, b_); shade(ax, tf, x, "#d08a00" if new else "#888", n)
    ax.axvline(x["start"], color="#007a30", lw=2.5, ls="--")
    if new:
        marks(ax, x, a, b_); title = f"{tag}  {NAME[tf]}  橙=新しい箱"
        sub = f"天井{x['top']:.2f} 床{x['bot']:.2f}  折り返し 天井{sum(v[0]=='C' for v in x['visits'])}回・床{sum(v[0]=='F' for v in x['visits'])}回"
        col = "#000"
    else:
        q = judge_old(B[tf], x); marks(ax, dict(visits=q["visits"]), a, b_); title = f"{tag}  {NAME[tf]}  灰=今の箱"
        sub = "新しい試験:合格" if q["ok"] else "新しい試験:" + WHY[q["why"]]
        col = "#006000" if q["ok"] else "#a00000"
    end = "まだ続いている" if x["end"] is None else f"{T[tf][x['end']]:%y/%m/%d}"
    ax.set_title(f"{title}  {T[tf][x['left']]:%y/%m/%d}~{end}\n{sub}", loc="left", fontsize=20, color=col)
    ticks(ax, tf, a, b_)


def head(fig, h, lines):
    fig.text(.5, 1 - .1 / h, BANNER, ha="center", va="top", fontsize=26, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    for k, s in enumerate(lines):
        fig.text(.015, 1 - (.75 + .42 * k) / h, s, va="top", fontsize=23 if k else 28)


KEY = "緑の点線=システムが「箱だ」と分かった時(箱の左側はあとから塗った部分)。▼=天井で折り返し ▲=床で折り返し。日本時間。"


def sheet12(name, pool, new, label, title):
    h = 31
    for part in (0, 1):
        fig, axs = plt.subplots(3, 2, figsize=(24, 17))
        fig.subplots_adjust(left=.035, right=.99, top=1 - 2.1 / 17, bottom=.03, hspace=.36, wspace=.09)
        head(fig, 17, [f"{title} ({part+1}/2)", KEY])
        for k, ax in enumerate(axs.flat):
            m = part * 6 + k; tf, x = pool[m]; one(ax, tf, x, new, f"{label}{m+1}")
        fig.savefig(OUT / f"{name}_{part+1}.png", dpi=100); plt.close(fig)


def pick(boxes):
    pool = [(tf, x) for tf in ("D", "H4") for x in boxes[tf]]
    s = sorted(np.random.default_rng(107).choice(len(pool), 12, replace=False))
    return [pool[i] for i in s]


po, pn = pick(OLD), pick(NEW)
sheet12("a_old_boxes", po, False, "旧", "(a) 今の作りの箱から無作為に12個(seed 107)と、新しい試験の判定")
sheet12("b_new_boxes", pn, True, "新", "(b) 新しい作りの箱から無作為に12個(seed 107)")
pd.DataFrame([dict(id=f"{p}{k+1}", frame=tf, drawn_from=T[tf][x["left"]], end=None if x["end"] is None else T[tf][x["end"]])
              for p, pool in (("old", po), ("new", pn)) for k, (tf, x) in enumerate(pool)]).to_csv(TB / "picture_sample.csv", index=False)


def strip(name, tf, pieces, title, n0):
    n = len(B[tf]["c"]); h = 2.6 + 4.6 * len(pieces)
    fig, axs = plt.subplots(len(pieces), 1, figsize=(24, h), squeeze=False)
    fig.subplots_adjust(left=.035, right=.99, top=1 - 2.6 / h, bottom=.4 / h, hspace=.3)
    head(fig, h, [title, "橙の四角=新しい箱(番号は一覧 new_boxes と同じ順)。▼=天井で折り返し ▲=床で折り返し。日本時間。", "緑の点線=システムが「箱だ」と分かった時(箱の左側はあとから塗った部分)。"])
    for k, (ax, (a, z)) in enumerate(zip(axs[:, 0], pieces)):
        candles(ax, tf, a, z)
        for m, x in enumerate(NEW[tf]):
            e = x["end"] if x["end"] is not None else n
            if e < a or x["left"] >= z: continue
            shade(ax, tf, x, "#d08a00", n); marks(ax, x, a, z)
            if a <= x["start"] < z: ax.axvline(x["start"], color="#007a30", lw=2, ls="--")
            ax.text(max(x["left"], a) + .5, x["top"], f"箱{m+1}", fontsize=22, va="bottom", zorder=6)
        ax.set_title(f"{NAME[tf]} {n0+k}  {T[tf][a]:%Y/%m/%d}~{T[tf][z-1]:%Y/%m/%d}", loc="left", fontsize=22)
        ax.set_xlim(a - 1, z); ticks(ax, tf, a, z, 12)
    fig.savefig(OUT / name, dpi=100); plt.close(fig)


def chunks(tf, k):
    e = np.linspace(0, len(B[tf]["c"]), k + 1).astype(int)
    return list(zip(e[:-1], e[1:]))


c4 = chunks("H4", 10)
strip("c_h4_1.png", "H4", c4[:5], "(c) 4時間足の2年分と新しい箱 (1/2)", 1)
strip("c_h4_2.png", "H4", c4[5:], "(c) 4時間足の2年分と新しい箱 (2/2)", 6)
strip("c_daily.png", "D", chunks("D", 3), "(c) 日足の2年分と新しい箱", 1)
print([(k, tf, str(T[tf][x["left"]])) for k, (tf, x) in enumerate(pn, 1)])
