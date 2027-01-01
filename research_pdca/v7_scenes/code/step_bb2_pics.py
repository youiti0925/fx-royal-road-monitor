"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB 2回目の絵: 前の K24・K43 の答えと、足した列を並べる。行の時刻より後の足は描かない。
python -B step_bb2_pics.py DIR [BB2_01 ...]
BB2_01〜12 は手順BB の BB01〜12 と同じ場面。BB2_13〜24 はそれ以外の行(乱数の種 20270102、どの絵とも24時間以上離す)。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


OLD = _load("v7bb2old", HERE / "code/step_bb_royal_pics.py")
N = _load("v7bb2new", HERE / "code/step_bb2_table.py")
T_, S, read, I, np, pd, v6h, TAB, plt, Image, OUT, MARK, ACOL, JST = (OLD.T_, OLD.S, OLD.read, OLD.I, OLD.np, OLD.pd, OLD.v6h, OLD.TAB,
                                                                     OLD.plt, OLD.Image, OLD.OUT, OLD.MARK, OLD.ACOL, OLD.JST)
SEED = 20270102


def picks(E, R, O):
    first = OLD.picks(E, R)
    used = [np.datetime64(m.time_utc, "ns") for _, _, m in first]
    rng = np.random.RandomState(SEED)
    dok = (O.k43_depth_ok_move_scene == "○"); rok = (O.k43_returns_ok == "○")
    pools = (("深さと回数の両方○", O[dok & rok], 4), ("深さ×かつ回数×", O[~dok & ~rok], 4), ("K24×だが押し返し○", O[(O.K24 == "×") & (O.k24_reject == "○")], 4))
    extra = []
    for word, pool, n in pools:
        got = 0
        for i in rng.permutation(len(pool)):
            r = pool.iloc[i]; t = np.datetime64(r.time_utc, "ns")
            if any(abs(t - u) < np.timedelta64(24, "h") for u in used): continue
            used.append(t); extra.append((word, r.id)); got += 1
            if got == n: break
    out = [(f"BB2_{i + 1:02d}", w, m, m.row_id) for i, (_, w, m) in enumerate(first)]
    back = E[(E.moment == "返した足") & (E.row_id != "")].set_index("row_id", drop=False)
    out += [(f"BB2_{13 + i:02d}", w, back.loc[rid], rid) for i, (w, rid) in enumerate(extra)]
    return out


def draw(d, name, word, m, rid, ev, E, R, O, Rmap):
    r = ev[(ev.lk == m.line_key) & (ev.side == m.side) & (ev.time_utc == m.brk_t)].iloc[0]
    sg = 1 if m.side == "買い" else -1
    base, _w, line_tf, _born, i0 = T_.fixed_line(d, r, sg)
    end = d.end["M5"]; ix = lambda t: d.n_at("M5", np.datetime64(t, "ns")) - 1
    T = ix(m.time_utc); a = max(0, min(i0 - 24, T - 60)); o, h, l, c = d.arr["M5"]
    mine = E[(E.line_key == m.line_key) & (E.side == m.side) & (E.brk_t == m.brk_t)]; mine = mine[mine.time_utc <= m.time_utc]
    fig = plt.figure(figsize=(15, 8.4), dpi=88); ax = fig.add_axes([.045, .07, .615, .80])
    for j in range(a, T + 1):
        col = "#e0524a" if c[j] >= o[j] else "#3b6fd1"
        ax.plot([j, j], [l[j], h[j]], color=col, lw=.8)
        ax.add_patch(plt.Rectangle((j - .32, min(o[j], c[j])), .64, max(abs(c[j] - o[j]), .002), color=col))
    xs = np.arange(a, T + 1)
    ys = np.array([float(v6h.at(base["ln"], d.n_at(line_tf, read.prev5(d, j)))) for j in xs])
    w = I.line_band(dict(R=dict(T=str(end[T])[:19]), d=d, tf=line_tf, sg=sg))
    ax.plot(xs, ys, color="black", lw=1.4); ax.fill_between(xs, ys - w, ys + w, color="gray", alpha=.18)
    ax.text(a, ys[0], f"線と帯±{100 * w:.1f}pips", va="bottom", fontsize=11)
    lo, hi = float(l[a:T + 1].min()), float(h[a:T + 1].max()); span = hi - lo; used = {True: [], False: []}
    marks = [(ix(q.time_utc), q.moment, MARK[q.moment], (sg > 0) != (q.moment in ("返した足", "確かめた足"))) for q in mine.itertuples()]
    row = O[O.id == rid] if rid else O.iloc[0:0]
    got = None
    if len(row):
        got, more = N.columns(d, r, m.time_utc, row.iloc[0].scene_tf); g = more["geo"]
        assert all(str(v) == row.iloc[0][k] for k, v in got.items()), (rid, [k for k, v in got.items() if str(v) != row.iloc[0][k]])
        if g["reject"] is not None:
            marks.append((g["reject"], "押し返し", "#d2691e", sg > 0))
            ax.add_patch(plt.Rectangle((g["reject"] - .7, l[g["reject"]]), 1.4, h[g["reject"]] - l[g["reject"]], fill=False, ec="#d2691e", lw=2))
        far, near = (h, l) if sg > 0 else (l, h)
        marks = [m_ for m_ in marks if m_[1] != "戻った足"]
        if g["touch"] is not None: marks.append((g["touch"], "戻った足", MARK["戻った足"], sg > 0))
        p2, q2 = g["peak2"], g["deep2"]
        ax.plot([p2, q2], [far[p2], far[p2]], color="#8b4513", lw=1, ls=":")
        ax.annotate("", xy=(q2 - .4, near[q2]), xytext=(q2 - .4, far[p2]), arrowprops=dict(arrowstyle="<->", color="#8b4513", lw=1.6))
        ax.plot(p2, far[p2], "s", ms=7, mfc="none", mec="#8b4513")
        p, q = g["peak"], g["deep"]
        ax.plot([p, q], [far[p], far[p]], color="#008b8b", lw=1, ls="--")
        ax.annotate("", xy=(q, near[q]), xytext=(q, far[p]), arrowprops=dict(arrowstyle="<->", color="#008b8b", lw=1.6))
        ax.plot(p, far[p], "o", ms=7, mfc="none", mec="#008b8b")
        if got["k43_pierce_pips"] > 0:
            j = g["pin"]; lv = float(ys[j - a])
            ax.plot([j, j], [lv, near[j]], color="#d000d0", lw=4, alpha=.6)
            marks.append((j, f"入った深さ{got['k43_pierce_pips']}", "#d000d0", sg > 0))
    for j, text, col, below in marks:
        tx = min(j, T - 4); gap = (T - a) * .13; k = 0
        while any(kk == k and abs(tx - u) < gap for u, kk in used[below]): k += 1
        used[below].append((tx, k))
        y = lo - span * (.07 + .07 * k) if below else hi + span * (.07 + .07 * k)
        ax.annotate(text, xy=(j, l[j] if below else h[j]), xytext=(tx, y), ha="center", va="top" if below else "bottom", fontsize=11, color=col,
                    arrowprops=dict(arrowstyle="->", color=col, lw=.8))
    ax.set_ylim(lo - span * .34, hi + span * .34); ax.set_xlim(a - 2, T + 3)
    ticks = [int(j) for j in np.linspace(a, T, 7)]
    ax.set_xticks(ticks); ax.set_xticklabels([str(np.datetime64(end[j] + JST, "m"))[5:].replace("T", " ") for j in ticks], fontsize=9)
    ax.set_title("5分足(日本時間・足が閉じた時刻)。右端=答えを出した時刻。後の足は描いていない", fontsize=11, loc="left")
    jst = str(np.datetime64(end[T] + JST, "m")).replace("T", " ")
    fig.text(.01, .965, f"{name} 実験・観測専用・入ってよいではない  {jst} {m.side} {rid or '(行なし)'}  区分: {word}", fontsize=15)
    y = [.92]

    def put(text, color="black", size=11, step=.027):
        fig.text(.675, y[0], text, fontsize=size, color=color, va="top"); y[0] -= step
    put("前の答え(変えていない)", size=13, step=.032)
    for k in ("K24", "K28", "K43"):
        put(f"{k} = {getattr(m, k)}", ACOL.get(getattr(m, k), "black"), 14, .03)
    y[0] -= .012
    if got is None:
        put("この出来事は9,585行に無い。", size=11); put("足した列は付けていない。", size=11)
    else:
        put("足した列(記録だけ)", size=13, step=.032)
        put("K43 深さ(資料の理想 0.3〜1.0ATR)", size=11.5)
        put(f"  緑={got['k43_move_pips']} 茶={got['k43_movepre_pips']} 紫={got['k43_pierce_pips']} pips", "#333333", 10, .025)
        for kind, jp in (("move", "離れた幅(今の文)"), ("movepre", "離れた幅(触れる前の端から)"), ("pierce", "入った深さ")):
            for den, jd in (("scene", f"場面の足{got['atr_scene_tf']}"), ("m5", "5分足")):
                v = got[f"k43_depth_atr_{kind}_{den}"]; a_ = got[f"k43_depth_ok_{kind}_{den}"]
                put(f"  {jp}÷{jd}ATR = {v}  {a_}", ACOL[a_], 11)
        put(f"K43 戻り {got['k43_returns']}回(1〜2回) {got['k43_returns_ok']}", ACOL[got["k43_returns_ok"]], 11.5)
        put(f"返した幅÷5分足ATR = {got['k43_back_atr']}", size=11)
        put(f"終値が線をまたいだ回数 = {got['k43_cross']}", size=11)
        y[0] -= .012
        extra = f"({got['k24_reject_bar']}、ひげ÷実体 {got['k24_reject_wick_body']})" if got["k24_reject_bar"] else ""
        put(f"K24 押し返し = {got['k24_reject']} {extra}", ACOL[got["k24_reject"]], 12, .03)
        put(f"名前の付く反転の足 = {got['k24_sign'] or '(なし)'} {got['k24_sign_tf']}", size=11)
        put(f"入り方 = {got['entry_strategy']}", size=11)
        y[0] -= .012
        put("押し返し(AIの仮): 帯に触れた足か次の足で、", size=9.5, step=.022)
        put("足の端が帯に届き・帯側にひげ・終値が帯の外・入る色", size=9.5, step=.022)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"; fig.savefig(path); plt.close(fig)
    Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(name, word, rid, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    folder = sys.argv[1]
    read_ = lambda f: pd.read_csv(TAB / f, dtype=str, keep_default_na=False)
    E, R, O = read_("step_bb_royal_moments.csv.gz"), read_("step_bb_royal_rows.csv.gz"), read_("step_bb2_rows.csv.gz")
    _, ev = T_.load_tables(); _, c = S.load(folder); d = read.prep(c)
    only = sys.argv[2:]
    for name, word, m, rid in picks(E, R, O):
        if only and name not in only: continue
        draw(d, name, word, m, rid, ev, E, R, O, None)
