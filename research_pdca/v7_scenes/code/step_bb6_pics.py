"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB 6回目の絵: 3c で 0.5倍が × から ○ に変わった行。行の時刻より後の足は描かない。
python -B step_bb6_pics.py DIR   (6枚。乱数の種 20270106、前に絵にした行は使わず、互いに24時間以上離す)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("v7bb6xold", HERE / "code/step_bb2_pics.py")
B = _load("v7bb6xtab", HERE / "code/step_bb6_table.py")
T_, S, read, I, np, pd, v6h, TAB, plt, Image, OUT, JST = B.T_, B.S, B.read, B.I, B.np, B.pd, P.v6h, P.TAB, P.plt, P.Image, P.OUT, P.JST


def picks(O):
    rng = np.random.RandomState(20270106)
    done = {rid for _, rid in B.json_ids(O)}
    for f in ("step_bb_royal_look.csv", "step_bb2_rows.csv.gz"): pass
    rd = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False)
    P3 = _load("v7bb6x3", HERE / "code/step_bb3_pics.py")
    E, R = rd("step_bb_royal_moments.csv.gz"), rd("step_bb_royal_rows.csv.gz")
    done |= {rid for _, _, rid in P3.picks(E, R, rd("step_bb3_rows.csv.gz"), rd("step_bb2_rows.csv.gz")) if rid}
    done |= {rid for _, _, _, rid in P3.P2.picks(E, R, rd("step_bb2_rows.csv.gz")) if rid}
    when = dict(zip(O.id, O.time_utc)); used = [np.datetime64(when[i], "ns") for i in done if i in when]
    pool = O[(O.k24_reject3_wick05 == "×") & (O.k24_reject3c_wick05 == "○") & ~O.id.isin(done)]; out = []
    for i in rng.permutation(len(pool)):
        r = pool.iloc[i]; t = np.datetime64(r.time_utc, "ns")
        if any(abs(t - u) < np.timedelta64(24, "h") for u in used): continue
        used.append(t); out.append(r.id)
        if len(out) == 6: break
    return [(f"BB6_{i + 1:02d}", "×から○に変わった(3c)", rid) for i, rid in enumerate(out)]


def draw(d, name, word, rid, ev, R, O):
    row = O[O.id == rid].iloc[0]; rr = R[R.id == rid].iloc[0]
    r = ev[(ev.lk == rr.line_key) & (ev.side == rr.side) & (ev.time_utc == rr.brk_t)].iloc[0]
    sg = 1 if rr.side == "買い" else -1
    base, _w, line_tf, _born, i0 = T_.fixed_line(d, r, sg)
    new, _old, g = B.columns(d, r, rr.time_utc, row.scene_tf)
    g.update(w_old=g["narrow"], w_new=g["wide"])
    assert all(str(v) == row[k] for k, v in new.items()), rid
    back = g["back"]; T = back; a = max(0, min(i0 - 12, T - 40)); o, h, l, c = d.arr["M5"]; end = d.end["M5"]
    fig = plt.figure(figsize=(15, 8.4), dpi=88); ax = fig.add_axes([.085, .07, .60, .80])
    for j in range(a, T + 1):
        col = "#e0524a" if c[j] >= o[j] else "#3b6fd1"
        ax.plot([j, j], [l[j], h[j]], color=col, lw=.9)
        ax.add_patch(plt.Rectangle((j - .32, min(o[j], c[j])), .64, max(abs(c[j] - o[j]), .002), color=col))
    xs = np.arange(a, T + 1); ys = np.array([float(v6h.at(base["ln"], d.n_at(line_tf, read.prev5(d, j)))) for j in xs])
    ax.plot(xs, ys, color="black", lw=1.4); ax.fill_between(xs, ys - g["w_old"], ys + g["w_old"], color="gray", alpha=.35)
    for s_ in (1, -1): ax.plot(xs, ys + s_ * g["w_new"], color="#1565c0", lw=1.2, ls="--")
    lo, hi = float(l[a:T + 1].min()), float(h[a:T + 1].max()); span = hi - lo
    x = g["x"]
    sets = (("前の帯で○", B.pushes(d, x, g["e"], back, g["narrow"], g["narrow"])[1]["05"], "#666666"), ("3c で○", g["hits"]["05"], "#1565c0"))
    for k, (label, js, col) in enumerate(sets):
        y = lo - span * (.16 + .07 * k)
        ax.text(a - 2.5, y, label, ha="right", va="center", fontsize=9, color=col)
        for j in js: ax.plot(j, y, "o", ms=7, color=col)
    def mark(j, text, col, above, level):
        yy = hi + span * (.06 + .07 * level) if above else lo - span * (.02 + .04 * level)
        ax.annotate(text, xy=(j, h[j] if above else l[j]), xytext=(min(j, T - 3), yy), ha="center", va="bottom" if above else "top", fontsize=10.5, color=col,
                    arrowprops=dict(arrowstyle="->", color=col, lw=.8))
    mark(i0, "抜けた足", "#1f4fbf", sg < 0, 0); mark(back, "返した足", "black", sg < 0, 1)
    told = I.k24_return(x)[1]; tnew = g["touch"]
    if told is not None: mark(told, "触れた足(灰)", "#666666", sg > 0, 2)
    if tnew is not None: mark(tnew, "触れた足(青)", "#1565c0", sg > 0, 0)
    ax.set_xlim(a - 2, T + 3); ax.set_ylim(lo - span * .34, hi + span * .24)
    ax.set_yticks([v for v in ax.get_yticks() if lo - span * .02 <= v <= hi + span * .2]); ax.set_ylim(lo - span * .34, hi + span * .24)
    ticks = [int(j) for j in np.linspace(a, T, 7)]
    ax.set_xticks(ticks); ax.set_xticklabels([str(np.datetime64(end[j] + JST, "m"))[5:].replace("T", " ") for j in ticks], fontsize=9)
    ax.set_title("5分足(日本時間)。右端=返した足で答えを出した時刻。後の足は描いていない", fontsize=11, loc="left")
    jst = str(np.datetime64(end[T] + JST, "m")).replace("T", " ")
    fig.text(.01, .965, f"{name} 実験・観測専用・入ってよいではない  {jst} {rr.side} {rid}  区分: {word}", fontsize=15)
    y = [.88]

    def put(text, color="black", size=12.5, step=.04):
        fig.text(.70, y[0], text, fontsize=size, color=color, va="top"); y[0] -= step
    put(f"線を持つ足 {line_tf} / 場面の足 {row.scene_tf}")
    y[0] -= .02; put(f"前の帯(灰)=終値が外か ±{row.k24_reject3_band_pips}pips", "#555555", 14)
    put(f"色を問わない 0.5倍 = {row.k24_reject3_wick05}", "#555555"); put(f"1倍 = {row.k24_reject3_wick10}", "#555555")
    y[0] -= .02; put(f"場面の足の帯(青)=触れたか ±{row.k24_reject3b_band_pips}pips", "#1565c0", 14)
    put(f"3c 0.5倍 = {row.k24_reject3c_wick05}", "#1565c0"); put(f"3c 1倍 = {row.k24_reject3c_wick10}", "#1565c0")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"; fig.savefig(path); plt.close(fig)
    Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(name, word, rid, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    folder = sys.argv[1]
    read_ = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False)
    R, O = read_("step_bb_royal_rows.csv.gz"), read_("step_bb6_rows.csv.gz")
    _, ev = T_.load_tables(); _, c = S.load(folder); d = read.prep(c)
    for name, word, rid in picks(O):
        draw(d, name, word, rid, ev, R, O)
