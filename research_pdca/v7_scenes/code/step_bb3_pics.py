"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB 3回目の絵。行の時刻(返した足)より後の足は描かない。
python -B step_bb3_pics.py DIR [BB3_01 ...]
01〜12 は BB2 の 02 03 04 05 06 13 14 15 16 19 22 23 と同じ行。13〜24 は前の絵に無い行(乱数の種 20270103、前の絵と24時間以上離す)。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P2 = _load("v7bb3pold", HERE / "code/step_bb2_pics.py")
B = _load("v7bb3tab", HERE / "code/step_bb3_table.py")
N, T_, S, read, I, np, pd, v6h, TAB, plt, Image, OUT, ACOL, JST = (B.N, B.T_, B.S, B.read, B.I, B.np, B.pd, P2.v6h, P2.TAB, P2.plt, P2.Image,
                                                                 P2.OUT, P2.ACOL, P2.JST)
SEED = 20270103
SAME = "X0109 R0118 X1150 R1618 R0742 R2404 X1618 R0032 R1235 X1065 R2595 R2520".split()
KEYS = (("wick00", "ひげ少しでも", "#d2691e"), ("wick05", "ひげ実体0.5倍", "#b03060"), ("wick10", "ひげ実体1倍", "#6a0dad"), ("body", "大きい実体", "#2e7d32"))


def picks(E, R, O, O2):
    old = P2.picks(E, R, O2)
    seen = {rid for _, _, _, rid in old if rid}
    used = [np.datetime64(m.time_utc, "ns") for _, _, m, _ in old]
    rng = np.random.RandomState(SEED)
    r0, w0, w5, w1, bd = O.k24_reject, O.k24_reject2_wick00, O.k24_reject2_wick05, O.k24_reject2_wick10, O.k24_reject2_body
    free = ~O.id.isin(seen)
    pools = (("0.5倍で前と答えが違う", O[free & (r0 != "まだ") & (r0 != w5)], 4, True), ("大きい実体だけ○", O[free & (bd == "○") & (w0 == "×")], 4, True),
             ("どれも×", O[free & (w0 == "×") & (w5 == "×") & (w1 == "×") & (bd == "×")], 2, True),
             ("線から離れた幅が一番小さい", O[free].assign(a=O.k43_left_bars.astype(int), b=O.k43_left_atr.astype(float)).sort_values(["a", "b", "id"]), 2, False))
    extra = []
    for word, pool, n, rand in pools:
        got = 0
        for i in (rng.permutation(len(pool)) if rand else range(len(pool))):
            r = pool.iloc[i]; t = np.datetime64(r.time_utc, "ns")
            if any(abs(t - u) < np.timedelta64(24, "h") for u in used): continue
            used.append(t); extra.append((word, r.id)); got += 1
            if got == n: break
    return [(f"BB3_{i + 1:02d}", "2回目と同じ場面", rid) for i, rid in enumerate(SAME)] + [(f"BB3_{13 + i:02d}", w, rid) for i, (w, rid) in enumerate(extra)]


def draw(d, name, word, rid, ev, R, O):
    row = O[O.id == rid].iloc[0]; rr = R[R.id == rid].iloc[0]
    r = ev[(ev.lk == rr.line_key) & (ev.side == rr.side) & (ev.time_utc == rr.brk_t)].iloc[0]
    sg = 1 if rr.side == "買い" else -1
    base, _w, line_tf, _born, i0 = T_.fixed_line(d, r, sg)
    got, g = B.columns(d, r, rr.time_utc, row.scene_tf)
    assert all(str(v) == row[k] for k, v in got.items()), (rid, [k for k, v in got.items() if str(v) != row[k]])
    geo, touch, back, t0 = g["more"]["geo"], g["touch"], g["back"], g["t0"]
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
        for j in g["hits"][key.replace("wick", "")]: ax.plot(j, y, "o", ms=6, color=col)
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
    if float(got["k43_pierce_pips"]) > 0:
        j = geo["pin"]; ax.plot([j, j], [float(ys[j - a]), near[j]], color="#d000d0", lw=4, alpha=.6)
    for j in g["before"]:
        if sg * (c[j] - ys[j - a]) > w + I.EPS: ax.plot(j, c[j], "k.", ms=4)
    first = g["hits"]["00"] or g["hits"]["body"]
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
    put(f"2回目の押し返し = {row.k24_reject}", ACOL.get(row.k24_reject, "black"))
    y[0] -= .015; put("押し返し(触れた足〜返した足)", size=13)
    for key, label, col in KEYS:
        n_ = "k24_reject2_" + ("body" if key == "body" else key); ans = got[n_]
        more = f"  後で戻る{got[n_ + '_after_lost']} 同時線{got[n_ + '_doji']}" if got[n_ + "_after_lost"] else ""
        put(f"{label}: {ans}{more}", col, 11.5)
    y[0] -= .015; put("深さ(0.3〜1.0ATR)", size=13)
    for kind, jp in (("movepre", "茶 触れる前の端から"), ("pierce", "紫 線の奥へ")):
        put(f"{jp} {got[f'k43_{kind}_pips']}pips", size=11.5)
        put(f"  場面の足 {got[f'k43_depth_atr_{kind}_scene']} {got[f'k43_depth_ok_{kind}_scene']} / 5分足 {got[f'k43_depth_atr_{kind}_m5']} {got[f'k43_depth_ok_{kind}_m5']}", size=11.5)
    put(f"戻り {row.k43_returns}回 {row.k43_returns_ok}", size=11.5)
    y[0] -= .015; put("線から離れたか(触れる前)", size=13)
    put(f"帯の外の終値 {got['k43_left_bars']}本(真ん中6本)", size=11.5)
    put(f"一番離れた終値 {got['k43_left_atr']}ATR(真ん中1.68)", size=11.5)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"; fig.savefig(path); plt.close(fig)
    Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(name, word, rid, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    folder = sys.argv[1]
    read_ = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False)
    E, R, O2, O = (read_(f) for f in ("step_bb_royal_moments.csv.gz", "step_bb_royal_rows.csv.gz", "step_bb2_rows.csv.gz", "step_bb3_rows.csv.gz"))
    _, ev = T_.load_tables(); _, c = S.load(folder); d = read.prep(c)
    only = sys.argv[2:]
    for name, word, rid in picks(E, R, O, O2):
        if only and name not in only: continue
        draw(d, name, word, rid, ev, R, O)
