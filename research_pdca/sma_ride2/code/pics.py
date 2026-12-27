"""python -B pics.py : H1, the two windows of sma_ride (seed 108), one panel per variant. EXPERIMENT."""
from ride2 import *
import importlib.util
spec = importlib.util.spec_from_file_location("pics1", ROOT / "research_pdca/sma_ride/code/pics.py")
p1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(p1)   # fonts, banner, same windows()
plt, Image, Rectangle = p1.plt, p1.Image, p1.Rectangle
OUT = ROOT / "docs/research/round114"


def draw(W, v, a, label, path):
    tf = "H1"; x = W.S[tf]; b = W.B[tf]; z = a + p1.D21
    J = np.flatnonzero((x["start"] >= a) & (x["start"] < z)); n = len(J); j0 = J[0]
    y = 1 if a < MID_Y else 2
    d = W.rides2(tf, v, y)
    pos = lambda i: np.searchsorted(x["start"], W.t[i], side="right") - 1 - j0
    fig, ax = plt.subplots(figsize=(24, 13.5), dpi=100)
    o, h, l, c = (b[k][J] for k in "ohlc"); k = np.arange(n); up = c >= o
    ax.vlines(k, l, h, color="#222", lw=1, zorder=3)
    ax.bar(k[up], np.maximum(c - o, .004)[up], .7, o[up], color="white", edgecolor="#222", lw=.9, zorder=4)
    ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#222", edgecolor="#222", lw=.9, zorder=4)
    ax.plot(k, x["s20"][J], color="#1560c0", lw=3.5, zorder=5)
    ax.plot(k, x["s75"][J], color="#d0202a", lw=3.5, zorder=5)
    lo, hi = min(l.min(), np.nanmin(x["s75"][J])), max(h.max(), np.nanmax(x["s75"][J])); R = hi - lo
    ax.set_ylim(lo - .31 * R, hi + .08 * R); ax.set_xlim(-1, n)
    shown = []
    for r in d.itertuples():
        p, q = pos(r.i), pos(r.j) + (1 if r.at_end else 0)
        if q <= 0 or p >= n: continue
        shown.append((r, p, q))
    many = len(shown) > 12
    for m, (r, p, q) in enumerate(shown):
        ax.axvspan(max(p, 0) - .5, min(q, n) - .5, color="#2eaa4f" if r.side > 0 else "#e0403a", alpha=.2, lw=0, zorder=1)
        mid = (max(p, 0) + min(q, n)) / 2 - .5
        cut = p < 0 or q > n
        txt = f"{r.pips:+.0f}" + ("*" if cut else "")
        yy = lo - .27 * R + (m % 6) * .038 * R if many else lo - .24 * R + (m % 3) * .05 * R
        ha = "left" if mid < n * .03 else "right" if mid > n * .97 else "center"
        ax.text(-.8 if ha == "left" else n - .2 if ha == "right" else mid, yy, txt, ha=ha, va="bottom", fontsize=21 if many else 26,
                weight="bold", color="#0a6b26" if r.side > 0 else "#a0141a", zorder=8)
        if 0 <= p < n:      # where it gets on
            up_ = r.side > 0
            ax.plot(p, l[p] - .022 * R if up_ else h[p] + .022 * R, marker="^" if up_ else "v", ms=17,
                    color="#0a7d2c" if up_ else "#c0141a", mec="black", mew=1, zorder=9)
    for q in W.boxes:
        h4 = W.B["H4"]; e = q["end"] if q["end"] is not None else len(h4["c"]) - 1
        L, K, E = (np.searchsorted(x["start"], t) - j0 for t in (h4["start"][q["left"]], h4["end"][q["start"]], h4["end"][e]))
        if E <= 0 or L >= n: continue
        ax.add_patch(Rectangle((max(L, 0) - .5, q["bot"]), min(E, n) - max(L, 0), q["top"] - q["bot"], fill=False, ec="#d08a00", lw=3, zorder=2))
        ax.text(max(L, 0), q["top"], "レンジの箱", color="#8a5a00", fontsize=22, va="bottom", zorder=8)
    t = pd.DatetimeIndex(x["start"][J]) + p1.JST
    days = [i for i in range(n) if i == 0 or t[i].isocalendar().week != t[i - 1].isocalendar().week]
    ax.set_xticks(days, [f"{t[i].month}/{t[i].day}" for i in days]); ax.tick_params(labelsize=22)
    ax.set_title(f"{label}  {t[0]:%Y/%m/%d}~{t[-1]:%m/%d}  1時間足\n{JP[v]}", fontsize=30, loc="left", pad=12)
    inside = [r for r, p, q in shown if p >= 0 and q <= n]; wn = sum(r.pips > 0 for r in inside)
    fig.text(.5, .994, BANNER, ha="center", va="top", fontsize=26, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.01, .008, "▲=ここで買いで乗った  ▼=ここで売りで乗った  緑=買い中  赤=売り中  白=何も持たない  青=20本平均  赤線=75本平均\n"
             f"数字=1回の損益(pips、費用込み) *=画面の外まで続く回   画面内の回: {len(inside)}回 {wn}勝{len(inside) - wn}敗 合計 {sum(r.pips for r in inside):+.0f} pips  【実験】", fontsize=22)
    fig.subplots_adjust(left=.045, right=.992, top=.87, bottom=.1)
    fig.savefig(path, dpi=100); plt.close(fig)
    return shown, n, t


BANNER = p1.BANNER


if __name__ == "__main__":
    W = World2(); win = p1.windows(W)
    for kind, jp in (("wave", "波が出ている3週間"), ("box", "行ったり来たりの3週間")):
        files, got = [], {}
        for v in VARS:
            f = OUT / f"{kind}_{v}.png"; got[v] = draw(W, v, win[kind], jp, f); files.append(f)
        ims = [Image.open(f).convert("RGB") for f in files]
        sheet = Image.new("RGB", (2400, sum(i.height for i in ims)), "white"); yy = 0
        for im in ims: sheet.paste(im, (0, yy)); yy += im.height
        sheet.save(OUT / f"contact_sheet_{kind}.png")
        # later entry: each A0 ride >= +40 pips against the variant's ride in the same stretch
        shown, n, t = got["A0"]
        print("==", kind, "A0 rides >= +40 pips")
        for r, p, q in shown:
            if r.pips < 40: continue
            line = f"{t[max(p, 0)]:%m/%d %H:%M}{'(before window)' if p < 0 else ''} side {r.side:+d} A0 {r.pips:+.0f}"
            for v in VARS[1:]:
                m = [e for e, _, _ in got[v][0] if e.side == r.side and e.k0 >= r.k0 and e.k0 < r.k1]
                line += f" | {v} " + (f"{m[0].pips:+.0f} (bars later {m[0].k0 - r.k0}, given up {r.pips - m[0].pips:.0f})" if m else "not on")
            print(line)
