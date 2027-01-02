"""python -B pics.py : 4 pictures + contact sheet in docs/research/round108. Windows by boxes (seed 108), not by results."""
from ride import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from PIL import Image

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round108"
BANNER = "観測専用 / READY通知不可 / 売買未使用"
D21 = np.timedelta64(21, "D").astype("timedelta64[ns]")
JST = pd.Timedelta("9h")


def windows(W):
    h4 = W.B["H4"]; rng = np.random.default_rng(108)
    n = len(h4["c"])
    span = [(h4["start"][x["left"]], h4["end"][x["end"] if x["end"] is not None else n - 1]) for x in W.boxes]
    mondays = [np.datetime64(d, "ns") for d in pd.date_range("2022-02-14", "2024-01-08", freq="W-MON")]
    waves = []
    for a in mondays:
        z = a + D21
        if any(p < z and q > a for p, q in span): continue
        m = (h4["start"] >= a) & (h4["start"] < z)
        if abs(h4["c"][m][-1] - h4["c"][m][0]) >= 0.6 * (h4["h"][m].max() - h4["l"][m].min()): waves.append(a)
    wave = waves[rng.integers(len(waves))]
    k = int(rng.integers(len(span))); p, q = span[k]
    centre = p + (q - p) / 2 - D21 / 2
    box = min(mondays, key=lambda a: abs(a - centre))
    print("wave candidates", len(waves), "boxes", len(span), "picked", wave, "| box", k + 1, p, q, "window", box)
    return dict(wave=wave, box=box)


def draw(W, tf, rule, a, label, name):
    x = W.S[tf]; b = W.B[tf]; z = a + D21
    J = np.flatnonzero((x["start"] >= a) & (x["start"] < z)); n = len(J); j0 = J[0]
    y = 1 if a < MID_Y else 2
    d = W.rides(tf, rule, y, False)
    # bar position of a minute
    pos = lambda i: np.searchsorted(x["start"], W.t[i], side="right") - 1 - j0
    fig, ax = plt.subplots(figsize=(24, 13.5), dpi=100)
    o, h, l, c = (b[k][J] for k in "ohlc"); k = np.arange(n); up = c >= o
    w = .7
    ax.vlines(k, l, h, color="#222", lw=1, zorder=3)
    ax.bar(k[up], np.maximum(c - o, .004)[up], w, o[up], color="white", edgecolor="#222", lw=.9, zorder=4)
    ax.bar(k[~up], (o - c)[~up], w, c[~up], color="#222", edgecolor="#222", lw=.9, zorder=4)
    ax.plot(k, x["s20"][J], color="#1560c0", lw=3.5, zorder=5)
    ax.plot(k, x["s75"][J], color="#d0202a", lw=3.5, zorder=5)
    lo, hi = min(l.min(), np.nanmin(x["s75"][J])), max(h.max(), np.nanmax(x["s75"][J])); R = hi - lo
    ax.set_ylim(lo - .28 * R, hi + .06 * R); ax.set_xlim(-1, n)
    shown = []
    for r in d.itertuples():
        p, q = pos(r.i), pos(r.j) + (1 if r.at_end else 0)
        if q <= 0 or p >= n: continue
        shown.append((r, p, q))
    for m, (r, p, q) in enumerate(shown):
        ax.axvspan(max(p, 0) - .5, min(q, n) - .5, color="#2eaa4f" if r.side > 0 else "#e0403a", alpha=.2, lw=0, zorder=1)
        mid = (max(p, 0) + min(q, n)) / 2 - .5
        txt = f"{r.pips:+.0f}" + ("" if p >= 0 and q <= n else "(画面外まで)")
        many = len(shown) > 12
        yy = lo - .27 * R + (m % 6) * .038 * R if many else lo - .2 * R
        txt = txt.replace("(画面外まで)", "*" if many else "\n(画面の外まで続く)")
        ha = "left" if p < 0 and mid < n * .06 else "right" if q > n and mid > n * .94 else "center"
        ax.text(-.8 if ha == "left" else n - .2 if ha == "right" else mid, yy, txt, ha=ha, va="bottom", fontsize=19 if many else 30, weight="bold",
                color="#0a6b26" if r.side > 0 else "#a0141a", zorder=8)
    for num, q in enumerate(W.boxes, 1):
        h4 = W.B["H4"]; e = q["end"] if q["end"] is not None else len(h4["c"]) - 1
        L, K, E = (np.searchsorted(x["start"], t) - j0 for t in (h4["start"][q["left"]], h4["end"][q["start"]], h4["end"][e]))
        if E <= 0 or L >= n: continue
        ax.add_patch(Rectangle((max(L, 0) - .5, q["bot"]), min(E, n) - max(L, 0), q["top"] - q["bot"], fill=False, ec="#d08a00", lw=4, ls="-", zorder=6))
        ax.text(max(L, 0), q["top"], "レンジの箱", color="#8a5a00", fontsize=24, va="bottom", zorder=8)
        if 0 <= K < n:
            ax.axvline(K - .5, color="#d08a00", lw=3, ls="--", zorder=6)
            ax.text(K, hi, "ここで「箱だ」と分かった", color="#8a5a00", fontsize=20, va="top", zorder=8)
    t = pd.DatetimeIndex(x["start"][J]) + JST
    days = [i for i in range(n) if i == 0 or t[i].isocalendar().week != t[i - 1].isocalendar().week]
    ax.set_xticks(days, [f"{t[i].month}/{t[i].day}" for i in days]); ax.tick_params(labelsize=22)
    ax.set_title(label + f"   {t[0]:%Y/%m/%d}~{t[-1]:%m/%d}", fontsize=30, loc="left", pad=12)
    inside = [r for r, p, q in shown if p >= 0 and q <= n]
    fig.text(.5, .992, BANNER, ha="center", va="top", fontsize=26, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.01, .008, f"緑の背景=買いで乗っている  赤の背景=売りで乗っている  数字=その1回の損益(pips、費用込み)  青=20本平均  赤線=75本平均\n*=画面の外まで続く回   画面内で始まって終わった回: {len(inside)}回 合計 {sum(r.pips for r in inside):+.0f} pips", fontsize=22)
    fig.subplots_adjust(left=.045, right=.992, top=.885, bottom=.1)
    fig.savefig(OUT / name, dpi=100); plt.close(fig)


if __name__ == "__main__":
    W = World(); win = windows(W)
    RA, RB = "やり方A(終値が20本平均の上なら買い、下なら売り)1時間足", "やり方B(20本平均が75本平均の上なら買い、下なら売り)4時間足"
    files = []
    for tf, rule, lab in (("H1", "A", RA), ("H4", "B", RB)):
        for kind, jp in (("wave", "波が出ている3週間"), ("box", "行ったり来たりの3週間")):
            f = f"{rule}_{tf}_{kind}.png"; draw(W, tf, rule, win[kind], f"{jp}  {lab}", f); files.append(f)
    ims = [Image.open(OUT / f).convert("RGB") for f in files]
    sheet = Image.new("RGB", (2400, sum(i.height for i in ims)), "white"); y = 0
    for im in ims: sheet.paste(im, (0, y)); y += im.height
    sheet.save(OUT / "contact_sheet.png")
