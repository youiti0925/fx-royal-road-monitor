"""実験。観測専用 / READY通知不可 / 売買未使用。手順CC の絵 6 枚(K24 の帯 2、首の型 2、線の型の名前 2)。行の時刻より後の足は描かない。
FINAL32.md の最後の 20 の番号は使わない。文字は図の上の余白か右に置き、足に重ねない。python -B step_cc_pics.py 番号…(1〜6)"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]


def _load(name, f):
    sp = importlib.util.spec_from_file_location(name, HERE / "code" / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


K = _load("v7cck", "step_cc_k24.py"); N = _load("v7ccn", "step_cc_neck.py")
V, np, pd, TAB, rd = K.V, K.np, K.pd, K.TAB, K.rd
read = N.read
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"; plt.rcParams["axes.unicode_minus"] = False
OUT = ROOT / "docs/research/v7_scenes/step_cc"; JST = np.timedelta64(9, "h")
BAN = set(re.findall(r"\b(?:R\d{4}|X\d{4}|BL\d{4})\b", next(l for l in (HERE / "FINAL32.md").read_text(encoding="utf-8").splitlines() if "最後の 20(" in l)))
assert len(BAN) == 20, len(BAN)
rs = lambda k: np.random.RandomState(20270120 + k)


def candles(ax, o, h, l, c, end, title):
    for i in range(len(o)):
        col = "#e0524a" if c[i] >= o[i] else "#3b6fd1"; ax.plot([i, i], [l[i], h[i]], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((i - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), .002), color=col))
    tk = list(range(0, len(o), max(1, len(o) // 7))); ax.set_xticks(tk)
    ax.set_xticklabels([str(np.datetime64(end[i] + JST, "m"))[5:].replace("T", " ") for i in tk], fontsize=9)
    ax.set_title(title + "(時刻は足の終わり・日本時間)", fontsize=11, loc="left", pad=8); ax.grid(alpha=.2); ax.set_xlim(-1, len(o) + 1); ax.ticklabel_format(axis="y", useOffset=False)


def room(ax, lo, hi):
    """上に文字の段を作る。-> 段の y"""
    span = hi - lo; ax.set_ylim(lo - span * .06, hi + span * .26); return lambda k: hi + span * (.07 + .075 * k)


def tag(ax, i, row, word, col, top):
    ax.axvline(i, color=col, ls=":", lw=1, ymax=.80); ax.text(i, top(row), word, color=col, fontsize=10, ha="center", va="bottom", bbox=dict(fc="white", ec="none", pad=.5))


def finish(fig, name, head, lines):
    fig.suptitle(head, fontsize=13, x=.01, ha="left")
    for k, t in enumerate(lines): fig.text(.735, .90 - k * .034, t, fontsize=11.5)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{name}.png"; fig.savefig(p); plt.close(fig); assert p.stat().st_size <= 300_000, p.stat().st_size


def pic_k24(B, R, want, no):
    U = rd(TAB / "step_cc_k24_unsure.csv.gz"); U = U[(U.line_type == "4") & (U.line_tf == "M15") & (U.exact == want) & (U.bv_rebuild != want) & ~U.id.isin(BAN)]
    i = U.id.iloc[rs(no).randint(len(U))]; r = {x["id"]: x for x in R}[i]; got = K.one(B, r); y = r["ev"]
    b5 = B["M5"]; T = np.datetime64(r["time"], "ns"); sg = 1 if y["side"] == "買い" else -1; level = float(y["line_px"])
    n5 = V.n_at(b5, T); ix = lambda t: int(np.searchsorted(b5["end"], np.datetime64(t, "ns"), "left"))
    brk = ix(got["brk_t"]); a = max(0, min(brk - 10, n5 - 60)); o, h, l, c, end = (b5[k][a:n5] for k in ("o", "h", "l", "c", "end"))
    w = got["band_pips"] / 100; w15 = 0.25 * float(B["M15"]["w"][V.n_at(B["M15"], T) - 1])
    fig = plt.figure(figsize=(16, 9), dpi=72); ax = fig.add_axes([.045, .08, .67, .82]); candles(ax, o, h, l, c, end, "5分足")
    ax.axhline(level, color="#333333", lw=1.3)
    ax.axhspan(level - w, level + w, color="#43a047", alpha=.22, label=f"コードの帯(5分足ATR×0.25)±{100 * w:.1f}pips → {got['K24']}")
    for s in (-1, 1): ax.axhline(level + s * w15, color="#8e24aa", lw=1.2, ls="--", label=f"線の足(15分)の帯 ±{100 * w15:.1f}pips → {U.set_index('id').bv_rebuild[i]}" if s < 0 else None)
    top = room(ax, min(l.min(), level - w15), max(h.max(), level + w15))
    tag(ax, brk - a, 2, "抜けた足", "#6a1b9a", top)
    if got["touch_t"]: tag(ax, ix(got["touch_t"]) - a, 1, "帯に戻った足", "#b35c00", top)
    if got["first_t"]: tag(ax, ix(got["first_t"]) - a, 0, "ひげの足", "#c62828", top)
    ax.text(ix(got["back_t"]) - a, top(2), "返した足=行", fontsize=10, ha="right", bbox=dict(fc="white", ec="none", pad=.5))
    ax.legend(loc="lower left" if sg > 0 else "upper left", fontsize=10, framealpha=.9) if False else fig.legend(loc="lower right", bbox_to_anchor=(.995, .10), fontsize=10)
    finish(fig, f"CC_{no:02d}", f"CC_{no:02d}  {i}  {y['side']}  K24(水平の線。線は15分足の山谷)  今の列: {got['K24']}",
           ["帯の幅をどの足で測るか", "", "コード: 水平の線は 5分足の ATR", f"  → 帯 ±{100 * w:.1f}pips、答え {got['K24']}", "私の前の作り直し: 線の足の ATR", f"  → 帯 ±{100 * w15:.1f}pips、答え {U.set_index('id').bv_rebuild[i]}", "",
            f"帯に戻った足 {got['touch_t'][11:] or 'なし'}(UTC)", f"ひげの足 {got['first_t'][11:] or 'なし'}", f"返した足 {got['back_t'][11:]}"])
    return i


def pic_neck(d, want, no):
    X = rd(TAB / "step_cc_neck.csv.gz"); A = N.base().set_index("id")
    q = X[(X.neck_is_extreme == want) & X.tf.isin(["M5", "M15"]) & ~X.id.isin(BAN)]
    q = q[q.neck_head_out != "対象外"] if no == 3 else q[q.neck_head_out == "対象外"]
    i = q.id.iloc[rs(no).randint(len(q))]; x = q.set_index("id").loc[i]; r = A.loc[i]; tf = r.tf; T = np.datetime64(r.time_utc, "ns")
    n = d.n_at(tf, T); end = d.end[tf]; ia, ib = (int(np.searchsorted(end, np.datetime64(x[k], "ns"), "left")) for k in ("mark_a_t", "mark_b_t"))
    a = max(0, ia - 35); o, h, l, c = (v[a:n] for v in d.arr[tf]); top_ = r.k38_name.split("(")[0] in ("二つの山", "三尊")
    fig = plt.figure(figsize=(16, 9), dpi=72); ax = fig.add_axes([.045, .08, .67, .82]); candles(ax, o, h, l, c, end[a:n], dict(M5="5分足", M15="15分足")[tf])
    mx, neck = float(x.top_px), float(x.neck_px)
    ax.axvspan(ia - 20 - a - .5, ib - a + .5, color="#ffe082", alpha=.25, label="見る範囲(最初の印の20本前〜最後の印)")
    ax.axhline(mx, color="#c62828", lw=1.1, ls="--", label=f"印の一番{'高い' if top_ else '安い'}所 {mx:.3f}"); ax.axhline(neck, color="#333333", lw=1.2, label=f"首 {neck:.3f}")
    top = room(ax, l.min(), h.max())
    marks = [(ia, "印1"), (ib, "印2")]
    if x.head_t: marks = [(ia, "左肩"), (int(np.searchsorted(end, np.datetime64(x.head_t, "ns"), "left")), "頭"), (ib, "右肩")]
    for k, (j, word) in enumerate(marks): tag(ax, j - a, k % 2, word, "#1b5e20", top)
    if x.over_t: tag(ax, int(np.searchsorted(end, np.datetime64(x.over_t, "ns"), "left")) - a, 2, "印を越える足", "#c62828", top)
    fig.legend(loc="lower right", bbox_to_anchor=(.995, .10), fontsize=10)
    finish(fig, f"CC_{no:02d}", f"CC_{no:02d}  {i}  首の型: {r.k38_name}  一番外にあるか: {x.neck_is_extreme}",
           [f"neck_is_extreme: {x.neck_is_extreme}", "(範囲の中に印より外の足が無ければ○)", "", f"neck_head_out: {x.neck_head_out}", f"  頭の出 {x.head_out_atr or '-'} ATR(0.5以上で○)"])
    return i


def pic_name(d, changed, no):
    X = rd(TAB / "step_cc_neck.csv.gz"); A = N.base().set_index("id")
    q = X[(X.k38_name_flat_height != "") & X.tf.isin(["M5", "M15"]) & ~X.id.isin(BAN)]
    old = A.k38_name_slope.loc[q.id].values; q = q[(q.k38_name_flat_height.values != old) == changed]
    q = q[A.k38_lines.loc[q.id].values == "型の2本"]
    i = q.id.iloc[rs(no).randint(len(q))]; x = q.set_index("id").loc[i]; r = A.loc[i]; tf = r.tf; T = np.datetime64(r.time_utc, "ns")
    p = read.pattern(d, T, tf); U, Dn = p["U"], p["Dn"]; n = d.n_at(tf, T); left = max(U[0], Dn[0]); a = max(0, min(U[0], Dn[0]) - 12)
    o, h, l, c = (v[a:n] for v in d.arr[tf])
    fig = plt.figure(figsize=(16, 9), dpi=72); ax = fig.add_axes([.045, .08, .67, .82]); candles(ax, o, h, l, c, d.end[tf][a:n], dict(M5="5分足", M15="15分足")[tf])
    at = read.v6h.at; vals = []
    for ln, col, word in ((U, "#b8860b", "上の線"), (Dn, "#6a1b9a", "下の線")):
        xs = np.arange(ln[0], n); ys = [float(at(ln, j)) for j in xs]; vals += ys; ax.plot(xs - a, ys, color=col, lw=1.6, label=word)
        ax.plot([ln[0] - a, ln[2] - a], [float(at(ln, ln[0])), float(at(ln, ln[2]))], "o", color=col, ms=7)
    ax.plot([left - a, left - a], [float(at(Dn, left)), float(at(U, left))], color="#00695c", lw=3, label=f"型の高さ {x.height_pips}pips")
    top = room(ax, min(l.min(), min(vals)), max(h.max(), max(vals)))
    tag(ax, left - a, 0, "高さを測る所", "#00695c", top)
    fig.legend(loc="lower right", bbox_to_anchor=(.995, .10), fontsize=10)
    H = float(x.height_pips)
    finish(fig, f"CC_{no:02d}", f"CC_{no:02d}  {i}  線の型の名前  ATR の決め方: {r.k38_name_slope} → 高さの10%: {x.k38_name_flat_height}",
           [f"ATR×0.25 で平らを決める: {r.k38_name_slope}", f"高さの10%で決める: {x.k38_name_flat_height}", "", f"型の高さ {H}pips(10% = {H / 10:.1f})",
            f"上の線の2点の差 {x.upper_move_pips}pips", f"下の線の2点の差 {x.lower_move_pips}pips"])
    return i


if __name__ == "__main__":
    want = [int(v) for v in sys.argv[1:]]
    d = N.F.load(N.CACHE)
    if {1, 2} & set(want): B = K.bars(V.minutes()); R = K.inputs()
    for no in want:
        if no == 1: i = pic_k24(B, R, "○", 1)
        elif no == 2: i = pic_k24(B, R, "×", 2)
        elif no == 3: i = pic_neck(d, "○", 3)
        elif no == 4: i = pic_neck(d, "×", 4)
        elif no == 5: i = pic_name(d, True, 5)
        else: i = pic_name(d, False, 6)
        print(no, i)
