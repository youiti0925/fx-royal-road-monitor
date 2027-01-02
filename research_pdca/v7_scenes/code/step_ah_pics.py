"""実験。観測専用 / READY通知不可 / 売買未使用。手順AH: K31 の帯の絵12枚と K29 の3つの値段の絵3枚(記録だけ。売買の線は描かない)。
python -B step_ah_pics.py DIR list / DIR draw AH01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


L = _load("v7stepahl", HERE / "code/step_l_pics.py")
H = _load("v7stepaht", HERE / "code/step_ah_table.py")
G, S, read, np, pd, END, CACHE, TAB = H.G, H.S, H.read, H.np, H.pd, H.END, H.CACHE, H.TAB
plt = L.plt
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_ah"
JST = np.timedelta64(9, "h")
LCOL = (("k29_pxA", "k29_dA", "A 帯の近い端(中なら今の終値)", "#e07000", "-"), ("k29_pxB", "k29_dB", "B 首か抜けた型の線", "#1033cc", "-."), ("k29_pxC", "k29_dC", "C 役割が替わった線", "#008080", "--"))
WAVE_KEY = ["k31_leg_from_t", "k31_leg_to_t"]


def wave(r):
    return (r.k31_leg_from_t, r.k31_leg_to_t)


def even(Q, n):
    return list(range(len(Q))) if len(Q) <= n else [int((i + .5) * len(Q) / n) for i in range(n)]


def picks():
    """-> [(名前, 組の言葉, 行)]。決まりだけで取る。"""
    R = G.read_tab(TAB / "step_ah_2y_extra.csv.gz").sort_values(["time_utc", "side", "id"], kind="stable")
    A = G.read_tab(TAB / "step_ah_halfyear.csv.gz").set_index("id")
    used = {wave(A.loc[i]) for i in ("R0372", "R0408", "R1249", "R0388", "R0401", "R1241")}
    out = []
    for first, b, word in ((1, "○", "今の K31 も案 b も○"), (7, "×", "今の K31 は○だが案 b は×")):
        Q = R[(R.K31 == "○") & (R.k31_b == b)]
        Q = Q[[w not in used for w in zip(Q.k31_leg_from_t, Q.k31_leg_to_t)]].drop_duplicates(WAVE_KEY, keep="first")
        got = [Q.iloc[i] for i in even(Q, 6)]; used |= {wave(r) for r in got}
        print(word, "使える波", len(Q), "取った", len(got))
        out += [(f"AH{first + i:02d}", f"{word}(残り{len(Q)}波から時刻順で等間隔)", r) for i, r in enumerate(got)]
    Q = R[R.k29_far != ""]
    Q = Q.assign(f=Q.k29_far.astype(float)).sort_values(["f", "time_utc", "side", "id"], kind="stable").drop_duplicates(WAVE_KEY, keep="first")
    print("3つの値段がそろう行の波", len(Q))
    out += [(f"AH{13 + i:02d}", f"3つの値段がそろう行で離れの最大が小さい順の{i + 1}番目(波がちがう)", Q.iloc[i]) for i in range(min(3, len(Q)))]
    return out


def panel(ax, d, tf, T, m, count, lines):
    """帯の名札はろうそくに重ならないように、図の上の題に書く。"""
    o, h, l, c, e = G.bars(d, tf, T); n = len(c)
    lo, hi = float(m.k31_lo), float(m.k31_hi); t0, t1 = (np.datetime64(m.k31_leg_from_t, "ns"), np.datetime64(m.k31_leg_to_t, "ns"))
    at = lambda t: int(min(np.searchsorted(e, t, "left"), n - 1))
    i0, i1 = at(t0), at(t1); leg = count is None
    a = max(n - 600, max(0, min(i0 - 10, n - 150))) if leg else n - count
    for i in range(a, n):
        col = "#0a8a3a" if c[i] >= o[i] else "#c22"; x = i - a
        ax.vlines(x, l[i], h[i], color=col, lw=.7); ax.add_patch(plt.Rectangle((x - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-4), color=col, lw=0))
    w = n - a; prices = [p for p, *_ in lines]
    ymin, ymax = min([float(l[a:n].min()), lo] + prices), max([float(h[a:n].max()), hi] + prices); pad = .1 * (ymax - ymin); ax.set_ylim(ymin - pad, ymax + pad); ax.set_xlim(-2, w + w * .08)
    ax.axhspan(lo, hi, color="#f0a500", alpha=.28, zorder=0)
    for p, col, ls in lines: ax.axhline(p, color=col, ls=ls, lw=1.6, zorder=4)
    off = []
    st = 1 if float(m.k31_leg_to_px) > float(m.k31_leg_from_px) else -1
    for i, t, px, word, up in ((i0, t0, float(m.k31_leg_from_px), "波の始点", st < 0), (i1, t1, float(m.k31_leg_to_px), "波の終点", st > 0)):
        if t > (e[a - 1] if a else e[0]):
            ax.plot(i - a, px, "s", ms=10, mfc="none", mec="#1033cc", mew=2.2, zorder=6)
            if leg: ax.annotate(f"{word} {px:.3f}", (i - a, px), textcoords="offset points", xytext=(0, 11 if up else -11), ha="center", va="bottom" if up else "top", color="#1033cc", fontsize=12)
        else: off.append(word)
    if leg and i0 >= a: ax.plot([i0 - a, i1 - a], [float(m.k31_leg_from_px), float(m.k31_leg_to_px)], color="#1033cc", lw=1, ls=":", zorder=5)
    now = float(c[-1]); ax.plot(w - 1, now, "o", ms=8, color="black", zorder=8); ax.axhline(now, color="black", lw=.7, ls=":")
    ax.annotate(f"今 {now:.3f}", (w - 1, now), textcoords="offset points", xytext=(14, 0), va="center", fontsize=12, color="black", zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.6))
    if m.k31_last_touch_t:
        tt = np.datetime64(m.k31_last_touch_t, "ns"); _o, hh, ll, _c, ee = G.bars(d, m.k31_bar_tf, T); k = int(np.searchsorted(ee, tt, "left")); j = at(tt)
        y = float(np.clip(ll[k] if now > hi else hh[k], lo, hi))
        if j >= a: ax.plot(j - a, y, "D", ms=14, mfc="none", mec="#c000c0", mew=2, zorder=9)
        else: off.append("最後に触れた足")
    step = max(1, w // 8); ax.set_xticks(range(0, w, step)); ax.set_xticklabels([str(e[a + i] + JST)[5:16].replace("T", " ").replace("-", "/") for i in range(0, w, step)], fontsize=10)
    touched = f"◇=最後に帯に触れた足({m.k31_last_touch_bars}本前・{G.I.TFJ[m.k31_bar_tf]}足で数えた)" if m.k31_last_touch_bars else "波の終点の後は帯に触れていない"
    ax.set_title(f"{G.I.TFJ[tf]}足 {w}本(日本時間)   橙の帯=50〜61.8% {lo:.3f}〜{hi:.3f}   {touched}   □=波の始点と終点   ●=今"
                 + (f"   この絵より左: {'・'.join(off)}" if off else ""), loc="left", fontsize=13)


def draw(d, W, folder, name, word, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); k29 = int(name[2:]) >= 13
    lines = [(float(m[px]), col, ls) for px, _d, _w, col, ls in LCOL] if k29 else []
    fig, ax = plt.subplots(3, 1, figsize=(20, 19)); fig.subplots_adjust(top=.855 if k29 else .885, bottom=.028, left=.045, right=.985, hspace=.17)
    for a_, tf, count in zip(ax, ("H4", "H1", "M15"), (None, None, 96)): panel(a_, d, tf, T, m, count, lines)
    jst = str(T + JST)[:16].replace("T", " "); dep = G.WAVE.search(W.loc[m.id].K31_why.split(" / 参考")[0])[7]
    y = .982; row = lambda text, size, col="black": fig.text(.02, y, text, fontsize=size, color=col)
    row(f"{name}  手順AH: {word}   {m.id} {m.side} {jst}(日本時間)   記録だけ。売買の線は描いていない", 16, "#b00"); y -= .022
    row(f"k31_dist={m.k31_dist}pips(今の終値から帯の近い端まで)   今の K31={m.K31}   案a 帯の中={m.k31_a}   案b 今の足が触れる={m.k31_b}   案c 直近3本で触れて返した={m.k31_c}", 15); y -= .02
    row(f"案d ATR({G.I.TFJ[m.k31_bar_tf]}足 {m.k31_atr_pips}pips)の何倍以内か: 0.5倍={m.k31_d05}  1倍={m.k31_d1}  2倍={m.k31_d2}     新しい形(15分足): c4={m.k31_c4}  c8={m.k31_c8}  c16={m.k31_c16}", 15); y -= .02
    row(f"4時間足の波 {m.k31_leg_from_px}→{m.k31_leg_to_px}。波の終点の後の一番深い戻り {dep}%", 14); y -= .02
    if k29:
        row(f"今の K29={m.K29}   3つの離れの最大={m.k29_far}pips", 15); y -= .02
        for i, (px, dist, label, col, ls) in enumerate(LCOL):
            fig.text(.02 + .32 * i, y, f"{ {'-': '━', '-.': '━・', '--': '- -'}[ls]} {label}: {m[px]}(今から{m[dist]}pips)", fontsize=13, color=col)
    p = OUT / f"{name}.png"; fig.savefig(folder / f"{name}_t.png", dpi=80); plt.close(fig)
    Image.open(folder / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, m.id, "波", wave(m), "dist", m.k31_dist, p.stat().st_size)


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]; folder.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    P = picks()
    if cmd == "draw":
        W = G.read_tab(G.AF.out_path("2y_extra")).set_index("id")
        m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
        for name, word, m in P:
            if name in sys.argv[3:]: draw(d, W, folder, name, word, m)
