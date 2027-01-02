"""実験。観測専用 / READY通知不可 / 売買未使用。
1回の抜け1枚。抜けの足(線の外で初めて閉じた5分足)が閉じた所まで描く。それより後の足は描かない。
python -B draw.py pics A B [budget]  /  contact N(N番目の12枚のまとめ)"""
import sys, io, time
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "v6" / "code"))
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import picture_gate                                           # noqa: E402
from PIL import Image, ImageDraw                             # noqa: E402

OUT = HERE.parents[1] / "docs/research/v6_three_ways"
GRN, RED, PUR, BLUE, GOLD = "#007a00", "#c00000", "#7b00c8", "#0044dd", "#b8860b"


def save_small(im, path, limit):
    for n in (64, 32, 16):
        for w in (im.width, int(im.width * .92), int(im.width * .85), int(im.width * .78)):
            x = im if w == im.width else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
            x.quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
            if path.stat().st_size <= limit: return x.size, path.stat().st_size
    return x.size, path.stat().st_size


def fixed(im, path, limit):
    """線の色が変わらないように、決めた色の表で減色する。"""
    from matplotlib.colors import to_rgb
    cols = [(255, 255, 255)]
    for q in ("black", "#808080", GRN, RED, PUR, BLUE, GOLD, "#e65100"):
        rgb = [255 * v for v in to_rgb(q)]
        cols += [tuple(round(v * a + 255 * (1 - a)) for v in rgb) for a in (1, .7, .45, .2)]
    pal = Image.new("P", (1, 1)); pal.putpalette([v for t in cols for v in t] + [255] * (768 - 3 * len(cols)))
    for w in (im.width, 1950, 1800, 1650, 1500):
        x = im if w == im.width else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        x.quantize(palette=pal, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= limit: break
    return x.size, path.stat().st_size


def pics(a, b, budget=45.0):
    import v6o
    from v6o import v6, v6i, v6h, np, pd
    import draw_m as dm
    plt, candles = dm.plt, dm.dk.di.candles
    D = pd.read_csv(HERE / "tables/breaks.csv", comment="#")
    m1, c = v6.load_all(); d = c.d; E5 = d.end["M5"]; start = time.time(); OUT.mkdir(parents=True, exist_ok=True)

    def ticks(ax, times, n):
        t = list(range(0, len(times), max(1, len(times) // n)))
        ax.set_xticks(t); ax.set_xticklabels([format(pd.Timestamp(times[i]) + v6.JST, "%m/%d\n%H:%M") for i in t], fontsize=12)
        ax.tick_params(axis="y", labelsize=12)

    for row in D.iloc[a:b].to_dict("records"):
        if (OUT / f"{row['id']}.png").exists() and "--again" not in sys.argv: continue
        sg = int(row["sg"]); size = row["size"]; ptf = v6i.PTF[size]; k0 = int(row["k0"])
        x = next(x for x in v6i.breaks(c, k0, k0 + 1, ptf) if x["sg"] == sg and x["ln"][0] == row["line_a"])
        det = x["det"]; e, st, tp = float(row["e1_entry"]), float(row["e1_stop"]), float(row["e1_tp1"])
        fig = plt.figure(figsize=(10, 7.5))
        fig.text(.015, .962, f"{row['id']}  {'大' if size == 'BIG' else '小'}・{row['side']}  {row['break_time_jst']}(日本時間)", fontsize=21)
        ok = picture_gate.check(sg, e, st, tp)[0]; name_e = picture_gate.entry_label(sg, e, st, tp)
        fig.text(.015, .925, picture_gate.headline(sg, e, st, tp), fontsize=17, color=GRN if ok else RED)
        fig.text(.015, .893, "実験。観測専用 / READY通知不可 / 売買未使用。抜けの足が閉じた所まで", fontsize=11)
        # 型の足(型と線)。右端は抜けの足の時まで
        ax = fig.add_axes([.075, .085, .60, .765])
        if ptf == "M5":
            first = det["first"]; n1 = k0 + 1
            j0 = max(0, min(first, k0 - 60) - 5, k0 - 300)
            o, h, l, cl = (q[j0:n1].copy() for q in (d.o, d.h, d.l, d.c)); times = E5[j0:n1] - np.timedelta64(5, "m")
            idx = lambda i: c.n_at(ptf, E5[i - 1])
            pts = lambda ln: [(i - j0, v6h.at(ln, idx(i))) for i in range(j0, n1 + 2) if idx(i) >= ln[0]]
        else:
            first = det["first"]; n1 = c.n_at(ptf, E5[k0])
            j0 = max(0, min(first, n1 - 60) - 5, n1 - 300)
            o, h, l, cl = (c.arr[ptf][q][j0:n1].copy() for q in range(4)); times = c.ends[ptf][j0:n1] - np.timedelta64(15, "m")
            a5 = d.minute(E5[k0]); m0 = d.minute(c.ends[ptf][n1 - 1])
            if a5 > m0:                                       # 抜けの5分足までの、作りかけの15分足
                m = d.m
                o = np.r_[o, m["BidOpen"][m0]]; h = np.r_[h, m["BidHigh"][m0:a5].max()]; l = np.r_[l, m["BidLow"][m0:a5].min()]; cl = np.r_[cl, m["BidClose"][a5 - 1]]
                times = np.r_[times, c.ends[ptf][n1 - 1:n1]]
            pts = lambda ln: [(i - j0, v6h.at(ln, i)) for i in range(max(j0, ln[0]), j0 + len(o) + 2)]
        candles(ax, o, h, l, cl)
        other = det["D"] if x["ln"] == det["U"] else det["U"]
        for ln, col, lw in ((x["ln"], PUR, 2.6), (other, BLUE, 1.8)):
            ax.plot(*zip(*pts(ln)), color=col, lw=lw)
        N = len(o)
        for y, col, ls, name in ((e, "black", ":", name_e), (st, RED, "-", "損切り"), (tp, GOLD, "-.", "利確1")):
            lo_, hi_ = l.min(), h.max(); R = hi_ - lo_
            if lo_ - .7 * R <= y <= hi_ + .7 * R:
                ax.axhline(y, color=col, ls=ls, lw=1.8)
                ax.text(.01, y, name, transform=ax.get_yaxis_transform(), color=col, fontsize=14, va="bottom", bbox=dict(fc="white", ec="none", alpha=.8, pad=.1))
            else:
                ax.text(.01, .97 if y > hi_ else .03, f"{'↑' if y > hi_ else '↓'} {name}(図の外)", transform=ax.transAxes, color=col, fontsize=14, va="top" if y > hi_ else "bottom")
        ys = [l.min(), h.max(), e, st] + ([tp] if l.min() - .7 * (h.max() - l.min()) <= tp <= h.max() + .7 * (h.max() - l.min()) else [])
        R = max(ys) - min(ys); ax.set_ylim(min(ys) - .09 * R, max(ys) + .09 * R)
        ax.annotate("抜けの足", (N - 1, float(cl[-1])), xytext=(-50, 45 if sg > 0 else -55), textcoords="offset points", ha="center", fontsize=14, color="#e65100",
                    arrowprops=dict(arrowstyle="->", color="#e65100"), bbox=dict(fc="white", ec="#e65100", alpha=.9, pad=.2))
        ax.set_xlim(-2, N + 3); ticks(ax, times, 5)
        ax.set_title(f"{'5' if ptf == 'M5' else '15'}分足 {x['name']}(紫=抜けた線)", fontsize=14, loc="left")
        # 上の足(閉じた足だけ)
        utf = "H1" if size == "SMALL" else "H4"; un = c.n_at(utf, E5[k0]); u0 = max(0, un - 90)
        ax = fig.add_axes([.74, .40, .245, .45])
        candles(ax, *(c.arr[utf][q][u0:un] for q in range(4)))
        ax.axhline(e, color="black", ls=":", lw=1.4)
        ticks(ax, c.ends[utf][u0:un], 3); ax.tick_params(labelsize=10)
        ax.set_title(f"上の足 {'1時間足' if utf == 'H1' else '4時間足'}(点線=今)", fontsize=12, loc="left")
        arrow = "↑ 買い" if sg > 0 else "↓ 売り"
        fig.text(.74, .27, f"向き: {arrow}", fontsize=24, color=GRN if sg > 0 else RED)
        fig.text(.74, .20, f"線から {row['e1_line_dist_pips']}pips\n倍率 {row['e1_rr']}倍\nスプレッド {row['e1_spread_pips']}pips", fontsize=15, linespacing=1.6, va="center")
        buf = io.BytesIO(); fig.savefig(buf, dpi=90); plt.close(fig); buf.seek(0)
        size_, bytes_ = save_small(Image.open(buf).convert("RGB"), OUT / f"{row['id']}.png", 80_000)
        print(row["id"], size_, bytes_, flush=True)
        if time.time() - start > budget: break


def contact(n):
    ids = [f"B{i:03d}" for i in range((n - 1) * 12 + 1, n * 12 + 1)]
    ims = [Image.open(OUT / f"{i}.png").convert("RGB") for i in ids if (OUT / f"{i}.png").exists()]
    w, h = 700, 525
    page = Image.new("RGB", (3 * w + 12, 4 * h + 18), "black")
    for j, im in enumerate(ims): page.paste(im.resize((w, h), Image.LANCZOS), ((j % 3) * (w + 6), (j // 3) * (h + 6)))
    out = OUT / f"contact_{n:02d}.png"
    print(out.name, fixed(page, out, 400_000))


if __name__ == "__main__":
    if sys.argv[1] == "pics": pics(int(sys.argv[2]), int(sys.argv[3]), *map(float, [q for q in sys.argv[4:5] if q != "--again"]))
    elif sys.argv[1] == "contact": contact(int(sys.argv[2]))
