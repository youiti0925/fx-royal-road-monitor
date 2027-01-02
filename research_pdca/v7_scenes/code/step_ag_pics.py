"""実験。観測専用 / READY通知不可 / 売買未使用。手順AG: K31 の帯と今の値段の場所の絵(記録だけ。売買の線は描かない)。
python -B step_ag_pics.py DIR   (半年分から6枚: 今の K31 が○で案bが× 3枚、K31 も案bも○ 3枚。時刻順に等間隔)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


L = _load("v7stepagl", HERE / "code/step_l_pics.py")
G = _load("v7stepagt", HERE / "code/step_ag_table.py")
S, read, np, pd, END, CACHE, TAB = G.S, G.read, G.np, G.pd, G.END, G.CACHE, G.TAB
plt = L.plt
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ag"
JST = np.timedelta64(9, "h")


def panel(ax, d, tf, T, sg, m):
    o, h, l, c, e = G.bars(d, tf, T); n = len(c)
    lo, hi = float(m.k31_lo), float(m.k31_hi); t0, t1 = (np.datetime64(m.k31_leg_from_t, "ns"), np.datetime64(m.k31_leg_to_t, "ns"))
    at = lambda t: int(min(np.searchsorted(e, t, "left"), n - 1))
    i0, i1 = at(t0), at(t1); a = max(0, min(i0 - 10, n - 150)); a = max(a, n - 600)
    for i in range(a, n):
        col = "#0a8a3a" if c[i] >= o[i] else "#c22"; x = i - a
        ax.vlines(x, l[i], h[i], color=col, lw=.7); ax.add_patch(plt.Rectangle((x - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-4), color=col, lw=0))
    w = n - a; ymin, ymax = min(float(l[a:n].min()), lo), max(float(h[a:n].max()), hi); pad = .09 * (ymax - ymin); ax.set_ylim(ymin - pad, ymax + pad); ax.set_xlim(-2, w + w * .08)
    ax.axhspan(lo, hi, color="#f0a500", alpha=.28, zorder=0); ax.text(0, hi, f"帯(50〜61.8%) {lo:.3f}〜{hi:.3f}", va="bottom", fontsize=12, color="#8a5a00")
    st = 1 if float(m.k31_leg_to_px) > float(m.k31_leg_from_px) else -1
    for i, t, px, word, up in ((i0, m.k31_leg_from_t, float(m.k31_leg_from_px), "波の始点", st < 0), (i1, m.k31_leg_to_t, float(m.k31_leg_to_px), "波の終点", st > 0)):
        if i >= a:
            ax.plot(i - a, px, "s", ms=10, mfc="none", mec="#1033cc", mew=2.2, zorder=6)
            ax.annotate(f"{word} {px:.3f}", (i - a, px), textcoords="offset points", xytext=(0, 12 if up else -12), ha="center", va="bottom" if up else "top", color="#1033cc", fontsize=12)
        else: ax.text(0, ymax + pad * .5, f"{word} {px:.3f} はこの絵より左", color="#1033cc", fontsize=12)
    if i0 >= a: ax.plot([i0 - a, i1 - a], [float(m.k31_leg_from_px), float(m.k31_leg_to_px)], color="#1033cc", lw=1, ls=":", zorder=5)
    now = float(c[-1]); ax.plot(w - 1, now, "o", ms=9, color="black", zorder=8); ax.axhline(now, color="black", lw=.8, ls="--")
    ax.annotate(f"今 {now:.3f}", (w - 1, now), textcoords="offset points", xytext=(14, 0), va="center", fontsize=12, color="black")
    if m.k31_last_touch_t:
        tt = np.datetime64(m.k31_last_touch_t, "ns"); j = at(tt); _o, hh, ll, _c, ee = G.bars(d, m.k31_bar_tf, T); k = int(np.searchsorted(ee, tt, "left"))
        y = float(np.clip(ll[k] if now > hi else hh[k], lo, hi))
        if j >= a: ax.plot(j - a, y, "D", ms=15, mfc="none", mec="#c000c0", mew=2, zorder=9)
    step = max(1, w // 8); ax.set_xticks(range(0, w, step)); ax.set_xticklabels([str(e[a + i] + JST)[5:16].replace("T", " ").replace("-", "/") for i in range(0, w, step)], fontsize=10)
    ax.set_title(f"{G.I.TFJ[tf]}足 {w}本(時刻は日本時間・足が閉じた時刻。右端は今の時刻までの足)   紫の◇=最後に帯に触れた足({m.k31_last_touch_bars}本前。{G.I.TFJ[m.k31_bar_tf]}足で数えた)  青の□=波の始点と終点  黒の●=今", loc="left", fontsize=13)


if __name__ == "__main__":
    folder = Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    R = G.read_tab(TAB / "step_ag_halfyear.csv.gz").sort_values(["time_utc", "side", "id"], kind="stable")
    W = G.read_tab(G.AF.out_path("halfyear")).set_index("id")
    pick = []
    for word, b in (("今の K31 は○だが案 b は×", "×"), ("今の K31 も案 b も○", "○")):
        Q = R[(R.K31 == "○") & (R.k31_b == b)]
        pick += [(word, len(Q), Q.iloc[int((i + .5) * len(Q) / 3)]) for i in range(3)]
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
    for n, (word, total, m) in enumerate(pick, 1):
        T = np.datetime64(m.time_utc, "ns"); sg = 1 if m.side == "買い" else -1; name = f"AG{n:02d}"
        fig, ax = plt.subplots(2, 1, figsize=(20, 13)); fig.subplots_adjust(top=.85, bottom=.04, left=.045, right=.985, hspace=.16)
        panel(ax[0], d, "H4", T, sg, m); panel(ax[1], d, "H1", T, sg, m)
        jst = str(T + JST)[:16].replace("T", " ")
        fig.text(.02, .975, f"{name}  手順AG: {word}({total}行のうち時刻順で等間隔の1枚)   {m.id} {m.side} {jst}(日本時間)   記録だけ。売買の線は描いていない", fontsize=16, color="#b00")
        fig.text(.02, .945, f"k31_dist={m.k31_dist}pips(今の終値から帯の近い端まで)   今の K31={m.K31}   案a 帯の中={m.k31_a}   案b 今の足が触れる={m.k31_b}   案c 触れて返した={m.k31_c}", fontsize=15)
        fig.text(.02, .917, f"案d ATRの何倍以内か: 0.5倍={m.k31_d05}  1倍={m.k31_d1}  2倍={m.k31_d2}(ATRは{G.I.TFJ[m.k31_bar_tf]}足 {m.k31_atr_pips}pips)   参考 4時間足ATR{m.k31_h4_atr_pips}pipsの1倍以内={m.k31_d1_h4}", fontsize=14)
        dep = G.WAVE.search(W.loc[m.id].K31_why.split(" / 参考")[0])[7]
        fig.text(.02, .892, f"帯は4時間足の波の物: {m.k31_leg_from_px}→{m.k31_leg_to_px}。波の終点の後の一番深い戻り {dep}%(今の K31 はこれが50%以上なら○。いつ届いたかは問わない)", fontsize=13)
        p = OUT / f"{name}.png"; fig.savefig(folder / "t.png", dpi=85); plt.close(fig)
        from PIL import Image
        im = Image.open(folder / "t.png").convert("RGB"); im.quantize(128).save(p, optimize=True); print(name, m.id, word, m.k31_dist, p.stat().st_size)
