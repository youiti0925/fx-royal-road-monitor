"""実験。観測専用 / 売買未使用。手順IX M列の絵 2 枚(主から種 20270102 で 8 場面)。入る時刻までに閉じた足だけ。線を描くのは入る値段と材料だけ。勝ち負けは読まない。
python3 -B step_ix_m1_pics.py 1|2"""
import importlib.util, io, sys
from pathlib import Path
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

CODE = Path(__file__).resolve().parent; ROOT = CODE.parents[2]
OUTDIR = ROOT / "docs/research/v7_scenes/step_ix"
sp = importlib.util.spec_from_file_location("ix", CODE / "step_ix_m1.py"); I = importlib.util.module_from_spec(sp); sp.loader.exec_module(I)
font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": ["DejaVu Sans", "IPAGothic"], "axes.unicode_minus": False, "font.size": 10})
NAMES = dict(M1="60分足20本平均の味方(0〜2)", M2="4時間足20本平均の傾き(ATR)", M3="日足20本平均の味方", M4="伸びきり(1時間足20本平均から何ATR)",
             M5="1時間足75本平均の傾き(ATR)", M6="1分足200本平均の味方", M7="5分足 指数5本が20本の味方側", M8="5分足の平均足の色が味方",
             M11="日足の値幅の時期(%)", M12="直前24時間の値幅÷ふだん", M13="日足が平均の味方側に続いた日数", M14="直前6時間の一番大きい実体÷SL幅", M15="直前2時間の逆向きの動き÷SL幅")
JST = pd.Timedelta("9h")
UP, DN = "#1a8f3c", "#d12f2f"


def candles(ax, w):
    for i, b in enumerate(w.itertuples()):
        col = UP if b.c >= b.o else DN
        ax.vlines(i, b.l, b.h, color=col, lw=.7)
        ax.vlines(i, min(b.o, b.c), max(b.o, b.c) + 1e-4, color=col, lw=2.4)


def finish(ax, title, times, E, fmt):
    n = len(times)
    ax.axhline(E, color="black", lw=.8, ls=":")
    ax.text(n + .3, E, "入る値段", fontsize=8, va="center")
    idx = [int(v) for v in np.linspace(0, n - 1, 5)]
    ax.set_xticks(idx); ax.set_xticklabels([pd.Timestamp(times[i]).strftime(fmt) for i in idx], fontsize=8)
    ax.set_xlim(-1, n + max(4, n * .09)); ax.set_title(title, fontsize=10); ax.tick_params(axis="y", labelsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")


def ma_line(ax, full, n0, n1, col, color, label):
    ax.plot(range(n1 - n0), full[col].iloc[n0:n1].values, color=color, lw=1.2, label=label)


def scene(axs, bk, r):
    T = pd.Timestamp(r["入る時刻_utc"]); E = float(MAIN.at[r["id"], "入る値段"]); sg = 1 if r["向き"] == "買い" else -1
    f = bk.f
    # 日足
    ax = axs[0]; n = bk.n("d", T); a = max(0, n - 70); w = f["d"].iloc[a:n]
    candles(ax, w); ma_line(ax, f["d"], a, n, "ma20", "#1f4fd8", "20本平均(M3・M13)")
    if r["M13_数え終わりの日"]:
        hit = np.flatnonzero((w.date == pd.Timestamp(r["M13_数え終わりの日"])).values)
        if len(hit):
            ax.axvline(hit[0], color="purple", lw=.9, ls="--"); ax.text(hit[0], ax.get_ylim()[1], "M13の数え終わり", color="purple", fontsize=8, va="top")
    ax.legend(fontsize=8, loc="upper left")
    finish(ax, f"日足(閉じた{len(w)}本。日付は閉じる日)", w.date.values, E, "%y/%m/%d")
    # 4時間足
    ax = axs[1]; n = bk.n("h4", T); a = max(0, n - 40); w = f["h4"].iloc[a:n]
    candles(ax, w); ma_line(ax, f["h4"], a, n, "ma20", "#1f4fd8", "20本平均(M2)")
    ax.plot([len(w) - 6, len(w) - 1], [w.ma20.iat[-6], w.ma20.iat[-1]], "o-", color="orange", ms=4, label="5本前と今")
    ax.legend(fontsize=8, loc="upper left"); finish(ax, "4時間足 40本(日本時間・閉じた時刻)", (w.end + JST).values, E, "%m/%d %H時")
    # 1時間足
    ax = axs[2]; n = bk.n("h1", T); a = max(0, n - 100); w = f["h1"].iloc[a:n]
    candles(ax, w); ma_line(ax, f["h1"], a, n, "ma20", "#1f4fd8", "20本平均(M1・M4)"); ma_line(ax, f["h1"], a, n, "ma75", "#8a2be2", "75本平均(M5)")
    for col, c in (("ma20", "orange"), ("ma75", "orange")):
        ax.plot([len(w) - 6, len(w) - 1], [w[col].iat[-6], w[col].iat[-1]], "o", color=c, ms=4)
    ax.legend(fontsize=8, loc="upper left"); finish(ax, "1時間足 100本(橙の点=5本前と今)", (w.end + JST).values, E, "%m/%d %H時")
    # 5分足
    ax = axs[3]; n = bk.n("m5", T); a = max(0, n - 72); w = f["m5"].iloc[a:n]
    candles(ax, w); ma_line(ax, f["m5"], a, n, "e5", "#ff8c00", "指数5本(M7)"); ma_line(ax, f["m5"], a, n, "ma20", "#1f4fd8", "20本(M7)")
    k6 = int(np.searchsorted(w["first"].values, np.datetime64(T - pd.Timedelta("6h")), "left"))
    if k6:
        ax.axvline(k6 - .5, color="purple", lw=1, ls="--"); ax.text(k6, w.l.min(), "ここから右が直前6時間(M14)。左は週末の前", color="purple", fontsize=8)
    ho, hc = w.ho.iat[-1], w.hc.iat[-1]
    ax.vlines(len(w) + 2, min(ho, hc), max(ho, hc) + 1e-3, color=UP if hc > ho else DN, lw=7)
    ax.text(len(w) + 2, max(ho, hc) + 2e-3, "平均足\n(M8)", fontsize=7, ha="center", va="bottom")
    if r["M14_足の時刻"]:
        hit = np.flatnonzero((w.end == pd.Timestamp(r["M14_足の時刻"])).values)
        if len(hit):
            b = w.iloc[hit[0]]; ax.plot(hit[0], b.h, "v", color="purple", ms=8); ax.text(hit[0], b.h, f" M14 実体{r['M14_実体pips']}pips", color="purple", fontsize=8, va="bottom")
    ax.legend(fontsize=8, loc="upper left"); finish(ax, "5分足 72本(6時間分)", (w.end + JST).values, E, "%H:%M")
    # 1分足
    ax = axs[4]; nm = int(np.searchsorted(bk.t, np.datetime64(T), "left")); a = nm - 1440
    x = np.arange(1440); t = pd.DatetimeIndex(bk.t[a:nm])
    ax.vlines(x, bk.l[a:nm], bk.h[a:nm], color="#888888", lw=.6)
    mm = pd.Series(bk.c[a - 199:nm]).rolling(200).mean().values[199:]
    ax.plot(x, mm, color="#1f4fd8", lw=1.1, label="1分足200本平均(M6)")
    i2 = int(np.searchsorted(bk.t, np.datetime64(T - pd.Timedelta("120min")), "left")) - a
    ax.axvspan(i2, 1439, color="#ffe9a8", alpha=.5, label="直前120分(M15)")
    ax.axhline(bk.h[a:nm].max(), color="brown", lw=.7, ls="--"); ax.axhline(bk.l[a:nm].min(), color="brown", lw=.7, ls="--", label="直前1440本の高安(M12)")
    if r["M15_後の時刻"]:
        i = int(np.searchsorted(bk.t, np.datetime64(r["M15_初めの時刻"]))) - a; j = int(np.searchsorted(bk.t, np.datetime64(r["M15_後の時刻"]))) - a
        p, q = (bk.h[a + i], bk.l[a + j]) if sg > 0 else (bk.l[a + i], bk.h[a + j])
        ax.annotate("", xy=(j, q), xytext=(i, p), arrowprops=dict(arrowstyle="->", color="purple", lw=1.8))
        ax.text(j, q, f" M15 {r['M15_動きpips']}pips", color="purple", fontsize=8)
    ax.legend(fontsize=8, loc="upper left"); finish(ax, "1分足 直前1,440本", (t + pd.Timedelta("1min") + JST).values, E, "%d日%H:%M")
    # 文
    ax = axs[5]; ax.axis("off")
    ax.text(0, 1.02, f"{r['id']}  {r['形']}  {r['向き']}  入る値段 {E}\n日本時間 {(T + JST).strftime('%Y-%m-%d %H:%M')}", fontsize=12, va="top", )
    lines = []
    for m in I.ORDER:
        v = r[m] if r[m] != "" else "分からない"
        if v == "分からない": v += f"({r[m + '_理由']})"
        lines.append(f"{m} {NAMES[m]}:{v}")
    lines.append(f"(M11の日足ATR {r['M11_ATR_pips']}pips / M12 今{r['M12_今の幅pips'] or '-'}・まん中{r['M12_まん中の幅pips'] or '-'}pips)")
    lines.append(f"(SL幅 {r['M14_SL幅pips']}pips)")
    ax.text(0, .84, "\n".join(lines), fontsize=9.6, va="top", linespacing=1.22)


def main(k):
    global MAIN
    OUTDIR.mkdir(parents=True, exist_ok=True)
    out = OUTDIR / f"IX_M1_0{k}.png"; assert not out.exists()
    X = I.read_out(); MAIN = I.scenes().set_index("id")
    ids = np.random.RandomState(20270102).choice(len(X), 8, replace=False)[4 * (k - 1):4 * k]
    bk = I.Book(I.read_m1())
    fig = plt.figure(figsize=(20, 27))
    gs = fig.add_gridspec(8, 3, hspace=.38, wspace=.13, left=.035, right=.99, top=.975, bottom=.015)
    for s, i in enumerate(ids):
        axs = [fig.add_subplot(gs[2 * s + p // 3, p % 3]) for p in range(6)]
        scene(axs, bk, X.iloc[i])
        if s:
            y = axs[0].get_position().y1 + .0105
            fig.add_artist(plt.Line2D([0, 1], [y, y], color="black", lw=1.5, transform=fig.transFigure))
    fig.suptitle(f"案の列 M の材料(入る時刻までの足だけ){k}/2   緑=上げ 赤=下げ   時刻は日本時間", fontsize=15, y=.992)
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=72); buf.seek(0)
    img = Image.open(buf).convert("RGB")
    for colors in (64, 32, 24):
        b = io.BytesIO(); img.quantize(colors, dither=Image.Dither.NONE).save(b, "PNG", optimize=True)
        if len(b.getvalue()) <= 300_000: break
    else:
        img = img.resize((int(img.width * .85), int(img.height * .85))); b = io.BytesIO(); img.quantize(32, dither=Image.Dither.NONE).save(b, "PNG", optimize=True)
    out.write_bytes(b.getvalue()); print(out, len(b.getvalue()), img.size, colors, [X.id.iat[i] for i in ids])


main(int(sys.argv[1]))
