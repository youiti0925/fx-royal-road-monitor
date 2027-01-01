"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB 4回目の絵。行の時刻(返した足)より後の足は描かない。
python -B step_bb4_pics.py DIR [BB4_01 ...]
01〜08 は BB3 の 01 09 12 15 19 20 21 22 と同じ行。09〜20 は前の絵に無い行(乱数の種 20270104、前の絵と24時間以上離す)。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P3 = _load("v7bb4old", HERE / "code/step_bb3_pics.py")
P2 = P3.P2
B = _load("v7bb3tab", HERE / "code/step_bb4_table.py")
N, T_, S, read, I, np, pd, v6h, TAB, plt, Image, OUT, ACOL, JST = (B.N, B.T_, B.S, B.read, B.I, B.np, B.pd, P2.v6h, P2.TAB, P2.plt, P2.Image,
                                                                 P2.OUT, P2.ACOL, P2.JST)
SEED = 20270104
SAME = "X0109 R1235 R2520 R2223 X0941 R1132 X0849 X6636".split()
KEYS = (("col", "色あり0.5倍(3回目)", "#888888"), ("05", "色を問わない0.5倍", "#d2691e"), ("10", "色を問わない1倍", "#6a0dad"), ("body", "大きい実体", "#2e7d32"))


def picks(E, R, O, O2, O4):
    old = P3.picks(E, R, O, O2)
    seen = {rid for _, _, rid in old if rid} | {rid for _, _, _, rid in P2.picks(E, R, O2) if rid}
    when = dict(zip(R.id, R.time_utc))
    used = [np.datetime64(when[i], "ns") for i in seen] + [np.datetime64(m.time_utc, "ns") for _, _, m, _ in P2.picks(E, R, O2)]
    rng = np.random.RandomState(SEED); free = ~O4.id.isin(seen); extra = []
    for word, ans in (("色を問わない0.5倍が○", "○"), ("色を問わない0.5倍が×", "×")):
        pool = O4[free & (O4.k24_reject3_wick05 == ans)]; got = 0
        for i in rng.permutation(len(pool)):
            r = pool.iloc[i]; t = np.datetime64(r.time_utc, "ns")
            if any(abs(t - u) < np.timedelta64(24, "h") for u in used): continue
            used.append(t); extra.append((word, r.id)); got += 1
            if got == 6: break
    return [(f"BB4_{i + 1:02d}", "3回目と同じ場面", rid) for i, rid in enumerate(SAME)] + [(f"BB4_{9 + i:02d}", w, rid) for i, (w, rid) in enumerate(extra)]


def draw(d, name, word, rid, ev, R, O, O4):
    row = O4[O4.id == rid].iloc[0]; rr = R[R.id == rid].iloc[0]
    r = ev[(ev.lk == rr.line_key) & (ev.side == rr.side) & (ev.time_utc == rr.brk_t)].iloc[0]
    sg = 1 if rr.side == "買い" else -1
    base, _w, line_tf, _born, i0 = T_.fixed_line(d, r, sg)
    got, g = B.columns(d, r, rr.time_utc, row.scene_tf)
    assert all(str(v) == row[k] for k, v in got.items()), (rid, [k for k, v in got.items() if str(v) != row[k]])
    geo, touch, back, t0 = g["more"]["geo"], g["touch"], g["back"], g["t0"]
    three = g["three"]
    assert all(str(v) == row[k] for k, v in three.items()), rid
    end = d.end["M5"]; T = back; a = max(0, min(i0 - 12, T - 48)); o, h, l, c = d.arr["M5"]
    fig = plt.figure(figsize=(15, 8.4), dpi=88); ax = fig.add_axes([.085, .07, .60, .80])
    for j in range(a, T + 1):
        col = "#e0524a" if c[j] >= o[j] else "#3b6fd1"
        ax.plot([j, j], [l[j], h[j]], color=col, lw=.8)
        ax.add_patch(plt.Rectangle((j - .32, min(o[j], c[j])), .64, max(abs(c[j] - o[j]), .002), color=col))
    xs = np.arange(a, T + 1); ys = np.array([float(v6h.at(base["ln"], d.n_at(line_tf, read.prev5(d, j)))) for j in xs])
    w = I.line_band(dict(R=dict(T=str(end[T])[:19]), d=d, tf=line_tf, sg=sg))
    ax.plot(xs, ys, color="black", lw=1.4); ax.fill_between(xs, ys - w, ys + w, color="gray", alpha=.18)
    ax.text(a, ys[0], f"線と帯±{100 * w:.1f}pips", va="bottom", fontsize=11)
    lo, hi = float(l[a:T + 1].min()), float(h[a:T + 1].max()); span = hi - lo
    if touch is not None: ax.axvspan(touch - .5, back + .5, color="#ffd700", alpha=.16)
    for k_, (key, label, col) in enumerate(KEYS):
        y = lo - span * (.20 + .06 * k_)
        ax.text(a - 2.5, y, label, ha="right", va="center", fontsize=9.5, color=col)
        for j in g["hits"][key]: ax.plot(j, y, "o", ms=6, color=col)
    top = hi + span * .06; bot = lo - span * .06
    def mark(j, text, col, above, level):
        y = top + span * .07 * level if above else bot - span * .04 * level
        ax.annotate(text, xy=(j, h[j] if above else l[j]), xytext=(min(j, T - 3), y), ha="center", va="bottom" if above else "top", fontsize=10.5, color=col,
                    arrowprops=dict(arrowstyle="->", color=col, lw=.8))
    mark(i0, "抜けた足", "#1f4fbf", sg < 0, 0); mark(back, "返した足", "black", sg < 0, 1)
    mark(t0, "線に触れた足", "#7b2fbf", sg > 0, 0)
    if touch is not None and touch != t0: mark(touch, "帯に触れた足", "#b8860b", sg > 0, 2)
    far, near = (h, l) if sg > 0 else (l, h)
    p2, q2 = geo["peak2"], geo["deep2"]
    ax.plot([p2, q2], [far[p2], far[p2]], color="#8b4513", lw=1, ls=":")
    ax.annotate("", xy=(q2 - .4, near[q2]), xytext=(q2 - .4, far[p2]), arrowprops=dict(arrowstyle="<->", color="#8b4513", lw=1.6))
    if float(three["k43_pierce_pips"]) > 0:
        j = geo["pin"]; ax.plot([j, j], [float(ys[j - a]), near[j]], color="#d000d0", lw=4, alpha=.6)
    for j in g["before"]:
        if sg * (c[j] - ys[j - a]) > w + I.EPS: ax.plot(j, c[j], "k.", ms=4)
    first = g["hits"]["05"] or g["hits"]["body"]
    if first:
        lost = [j for j in range(first[0] + 1, back + 1) if sg * (c[j] - ys[j - a]) < -I.EPS]
        if lost: ax.plot(lost[0], c[lost[0]], "X", ms=10, color="red")
    ax.set_ylim(lo - span * .46, hi + span * .24); ax.set_xlim(a - 2, T + 3)
    ax.set_yticks([v for v in ax.get_yticks() if lo - span * .02 <= v <= hi + span * .2]); ax.set_ylim(lo - span * .46, hi + span * .24)
    ticks = [int(j) for j in np.linspace(a, T, 7)]
    ax.set_xticks(ticks); ax.set_xticklabels([str(np.datetime64(end[j] + JST, "m"))[5:].replace("T", " ") for j in ticks], fontsize=9)
    ax.set_title("5分足(日本時間)。右端=返した足で答えを出した時刻。後の足は描いていない。黒点=離れた終値、赤×=押し返し後に線の元の側", fontsize=10.5, loc="left")
    jst = str(np.datetime64(end[T] + JST, "m")).replace("T", " ")
    fig.text(.01, .965, f"{name} 実験・観測専用・入ってよいではない  {jst} {rr.side} {rid}  区分: {word}", fontsize=15)
    y = [.91]

    def put(text, color="black", size=12, step=.033):
        fig.text(.70, y[0], text, fontsize=size, color=color, va="top"); y[0] -= step
    put(f"前の答え K24={row.K24}  K43={row.K43}", size=13)
    put(f"3回目 ひげ0.5倍(色あり) = {row.k24_reject2_wick05}", ACOL.get(row.k24_reject2_wick05, "black"))
    put(f"3回目 大きい実体 = {row.k24_reject2_body}", ACOL.get(row.k24_reject2_body, "black"))
    y[0] -= .02; put("今回: 足の色を問わない押し返し", size=13)
    for key, label, col in KEYS[1:3]:
        n_ = "k24_reject3_wick" + key
        put(f"{label}: {got[n_]}", col)
        if got[n_ + "_after_lost"]: put(f"   後で戻る{got[n_ + '_after_lost']}  同時線だけ{got[n_ + '_doji']}", col, 11.5)
    put(f"線の側のひげ÷5分足ATR = {got['k24_reject3_wickatr'] or '(○の足なし)'}", size=11.5)
    put(f"  比を問わず一番長い = {got['k24_reject3_wickatr_all'] or '(なし)'}", size=11.5)
    put(f"大きい実体が返した足より前にも = {got['k24_body_before'] or '(大きい実体なし)'}", size=11.5)
    y[0] -= .02; put("線から離れたか(触れる前)", size=13)
    put(f"帯の外の終値 {three['k43_left_bars']}本 / {three['k43_left_atr']}ATR", size=11.5)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"; fig.savefig(path); plt.close(fig)
    Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(name, word, rid, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    folder = sys.argv[1]
    read_ = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False)
    E, R, O2, O, O4 = (read_(f) for f in ("step_bb_royal_moments.csv.gz", "step_bb_royal_rows.csv.gz", "step_bb2_rows.csv.gz", "step_bb3_rows.csv.gz", "step_bb4_rows.csv.gz"))
    _, ev = T_.load_tables(); _, c = S.load(folder); d = read.prep(c)
    only = sys.argv[2:]
    for name, word, rid in picks(E, R, O, O2, O4):
        if only and name not in only: continue
        draw(d, name, word, rid, ev, R, O, O4)
