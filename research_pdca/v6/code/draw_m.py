"""実験。観測専用 / READY通知不可 / 売買未使用。v6m の絵。J・K・L で描いていない型の入りから時刻順の等間隔で12枚(選んでいない)。すべて判断の足まで。
下の段に利確1の元(1時間足の山・壁・型の端)を印と名前つきで描く。 python -B draw_m.py sheets [A B]  /  contact"""
import sys, io
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import draw_l as dl                                          # noqa: E402  (v6l の絵を使い、下に利確1の元を足す)
from PIL import Image                                        # noqa: E402

dk, db, dc, pd = dl.dk, dl.db, dl.dc, dl.pd
plt, v6, np = dc.plt, dk.v6, dk.di.np
JST = v6.JST
TFJ = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足", D="日足", W="週足")


def source(c, row):
    """利確1の元の足と点。-> (tf, 点の足の番号 or None, 名前)"""
    k = int(row["k"]); T = c.d.end["M5"][k]; y = float(row["target"]); nm = row["tname"]; sg = int(row["sg"])
    if isinstance(row["tp1_src_tf"], str) and row["tp1_src_tf"]:
        tf = row["tp1_src_tf"]
        return tf, int(np.searchsorted(c.ends[tf], np.datetime64(pd.Timestamp(row["tp1_src_end_utc"])), "left")), nm
    if nm.startswith("キリ番"): return "H1", None, nm + "(元の点は無い。切りのいい値段)"
    tfs = ("W",) if nm.startswith("週足") else ("D",)
    for tf in tfs:
        n = c.n_at(tf, T); x = c.X[tf].iloc[:n]
        hit = np.flatnonzero((np.abs(x.h.values - y) < .0006) | (np.abs(x.l.values - y) < .0006))
        if len(hit): return tf, int(hit[-1]), nm
    return "D", None, nm + "(元の足が見つからない)"


def strip(c, row):
    tf, j, nm = source(c, row)
    k = int(row["k"]); T = c.d.end["M5"][k]; n = c.n_at(tf, T); y = float(row["target"]); sg = int(row["sg"])
    a = max(0, n - 120) if j is None else max(0, min(j - 25, n - 90))
    o, h, l, cl = (c.arr[tf][i][a:n] for i in range(4))
    fig = plt.figure(figsize=(30, 7.5)); ax = fig.add_axes([.04, .13, .80, .76])
    dk.di.candles(ax, o, h, l, cl)
    ax.axhline(y, color=dl.TP1, ls="-.", lw=2.4); ax.axhline(float(row["entry"]), color="black", ls=":", lw=1.6)
    short = nm.split("(元の")[0] + ("\n(元の点は無い値段)" if "(元の" in nm else "")
    ax.text(len(o) + 1, y, f"利確1 {y:.3f}\n{row['t_pips']}pips\n{short}", color=dl.TP1, fontsize=16, va="bottom" if sg > 0 else "top", clip_on=False)
    ax.text(len(o) + 1, float(row["entry"]), f"★入る {float(row['entry']):.3f}", fontsize=15, va="top" if sg > 0 else "bottom", clip_on=False)
    if j is not None:
        ax.plot(j - a, y, "o", ms=22, mfc="none", mec="red", mew=3, zorder=12)
        ax.annotate(f"利確1の元\n{nm}", (j - a, y), xytext=(0, 34 if sg > 0 else -52), textcoords="offset points", ha="center", fontsize=17, color="red",
                    arrowprops=dict(arrowstyle="->", color="red"), bbox=dict(fc="white", ec="red", alpha=.9, pad=.3), zorder=13)
    ax.set_xlim(-2, len(o) + .5)
    ys = [l.min(), h.max(), y, float(row["entry"])]; R = max(ys) - min(ys); ax.set_ylim(min(ys) - .16 * R, max(ys) + .2 * R)
    step = max(1, len(o) // 9); t = list(range(0, len(o), step))
    ax.set_xticks(t); ax.set_xticklabels([f"{(pd.Timestamp(c.ends[tf][a + i]) + JST):%y/%m/%d %H:%M}" for i in t], fontsize=13)
    leg = "なし" if pd.isna(row["leg_ext"]) else (f"{row['leg_pips']}pips = ATR×{row['leg_ext']}、入る値段は端から{row['leg_from_end_pct']}%、"
                                              f"入る向きと{'同じ' if row['leg_dir'] == sg else '逆'}")
    ax.set_title(f"利確1の元: {TFJ[tf]}(判断の足まで。右端の足はその時刻まで)  種類={row['tp1_kind']} / 記録: {TFJ[row['leg_tf']]}の今の流れ {leg}", fontsize=17, loc="left")
    buf = io.BytesIO(); fig.savefig(buf, dpi=60); plt.close(fig); buf.seek(0)
    return Image.open(buf).convert("RGB")


def sheet(c, row):
    dl.sheet(c, row)
    p = dc.OUT / f"{row['name']}.png"
    top = Image.open(p).convert("RGB"); bot = strip(c, row)
    page = Image.new("RGB", (top.width, top.height + bot.height), "white"); page.paste(top, (0, 0)); page.paste(bot, (0, top.height))
    page.save(p, optimize=True)


def pick():
    E = db.csv("entries_m_new").sort_values("time_utc").reset_index(drop=True)
    pool = E[E.drawn_before.isna() | (E.drawn_before == "")].reset_index(drop=True)
    if len(pool) <= 12:
        rest = E[~E.name.isin(pool.name)]
        return E, pd.concat([pool, rest.iloc[:12 - len(pool)]]).sort_values("time_utc")
    return E, pool.iloc[[int((i + .5) * len(pool) / 12) for i in range(12)]]


def palette():
    """図の色をそのまま残す色の表(自動の減色は線の色を灰や茶にしてしまう)。"""
    from matplotlib.colors import to_rgb
    base = ["black", "#808080", dc.GRN, dc.RED, dc.BLUE, db.PUR, dl.TP1, dl.TP2, dl.FAR, dk.LINEC, dk.SWC, "#1a9e8a", "#e04848", "#fff6d5"]
    cols = [(255, 255, 255)]
    for q in base:
        rgb = [255 * v for v in to_rgb(q)]
        cols += [tuple(round(v * a + 255 * (1 - a)) for v in rgb) for a in (1, .75, .5, .25, .18, .08)]
    pal = Image.new("P", (1, 1)); pal.putpalette([v for c_ in cols for v in c_] + [255] * (768 - 3 * len(cols)))
    return pal


def contact(names):
    pal = palette()
    for n in range(0, len(names), 2):
        ims = [Image.open(dc.OUT / f"{nm}.png").convert("RGB") for nm in names[n:n + 2]]
        page = Image.new("RGB", (ims[0].width, sum(i.height for i in ims) + 12), "black")
        y = 0
        for im in ims: page.paste(im, (0, y)); y += im.height + 12
        out = dc.OUT / f"contact_m_{n // 2 + 1:02d}.png"
        for w in (1600, 1500, 1400, 1300, 1200):
            small = page.resize((w, round(page.height * w / page.width)), Image.LANCZOS).quantize(palette=pal, dither=Image.Dither.NONE)
            small.save(out, optimize=True)
            if out.stat().st_size <= 300_000: break
        print(out.name, small.size, out.stat().st_size)


if __name__ == "__main__":
    E, S = pick()
    if sys.argv[1] == "contact":
        contact(list(S.name))
    elif sys.argv[1] == "strips":                             # 下の段だけ描き直す(上の絵はそのまま)
        m1, c = v6.load_all()
        for row in S[S.name.isin(sys.argv[2].split(","))].to_dict("records"):
            p = dc.OUT / f"{row['name']}.png"; top = Image.open(p).convert("RGB").crop((0, 0, 1800, 1200)); bot = strip(c, row)
            page = Image.new("RGB", (top.width, top.height + bot.height), "white"); page.paste(top, (0, 0)); page.paste(bot, (0, top.height))
            page.save(p, optimize=True); print(row["name"], flush=True)
    elif sys.argv[1] == "list":
        print(len(E), "pool", int(E.drawn_before.isna().sum()), list(S.name))
    else:
        a, b = (int(q) for q in sys.argv[2:4]) if len(sys.argv) > 3 else (0, len(S))
        m1, c = v6.load_all()
        for row in S.iloc[a:b].to_dict("records"):
            sheet(c, row); print(row["name"], row["source"], row["size"], flush=True)
