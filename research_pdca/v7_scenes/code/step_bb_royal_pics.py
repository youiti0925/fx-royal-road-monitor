"""実験。観測専用 / READY通知不可 / 売買未使用。手順BB(王道)の絵: K24・K28・K43 と、線の抜けた後の時刻。判定の時刻より後の足は描かない。
python -B step_bb_royal_pics.py DIR [枚数]   (選び方は乱数の種を先に固定。24時間以上離す)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7bbt", HERE / "code/step_bb_royal_table.py")
T_ = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(T_)
M, S, read, I, np, pd, v6h, TAB = T_.M, T_.S, T_.read, T_.I, T_.np, T_.pd, T_.v6h, T_.TAB
import matplotlib                                            # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                              # noqa: E402
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
from PIL import Image                                        # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bb"
SEED = 20270101
MARK = {"抜けた足": "#1546d0", "確かめた足": "#00803c", "戻った足": "#8a2be2", "返した足": "#000000", "抜け失敗": "#c62828", "時間切れ": "#b26a00"}
ACOL = {"○": "#1b7f3b", "×": "#c62828", "まだ": "#b26a00"}
JST = np.timedelta64(9, "h")


def picks(E, R):
    """-> [(番号, 区分, 出来事の印, 判定の時刻の行)]。○6(行)・K24×2(行)・抜け失敗2・時間切れ2。"""
    rng = np.random.RandomState(SEED); used = []; out = []
    back = E[E.moment == "返した足"]
    pools = (("K43○", back[(back.K43 == "○") & (back.row_id != "")], 6), ("K24×", back[(back.K24 == "×") & (back.row_id != "")], 2),
             ("K43×(抜け失敗)", E[E.moment == "抜け失敗"], 2), ("K43まだ(時間切れ)", E[E.moment == "時間切れ"], 2))
    for word, pool, n in pools:
        got = 0
        for i in rng.permutation(len(pool)):
            r = pool.iloc[i]; t = np.datetime64(r.time_utc, "ns")
            if any(abs(t - u) < np.timedelta64(24, "h") for u in used): continue
            used.append(t); out.append((word, r)); got += 1
            if got == n: break
    return [(f"BB{k + 1:02d}", w, r) for k, (w, r) in enumerate(out)]


def wrap(s, n):
    return "\n".join(s[i:i + n] for i in range(0, len(s), n))


def draw(d, name, word, m, ev, E, R):
    r = ev[(ev.lk == m.line_key) & (ev.side == m.side) & (ev.time_utc == m.brk_t)].iloc[0]
    sg = 1 if m.side == "買い" else -1
    base, _w, line_tf, _born, i0 = T_.fixed_line(d, r, sg)
    end = d.end["M5"]; ix = lambda t: d.n_at("M5", np.datetime64(t, "ns")) - 1
    T = ix(m.time_utc); a = max(0, min(i0 - 36, T - 80)); o, h, l, c = d.arr["M5"]
    mine = E[(E.line_key == m.line_key) & (E.side == m.side) & (E.brk_t == m.brk_t)]
    mine = mine[mine.time_utc <= m.time_utc]
    fig = plt.figure(figsize=(15, 8.2), dpi=88)
    ax = fig.add_axes([.045, .07, .645, .80])
    for j in range(a, T + 1):
        col = "#e0524a" if c[j] >= o[j] else "#3b6fd1"
        ax.plot([j, j], [l[j], h[j]], color=col, lw=.8)
        ax.add_patch(plt.Rectangle((j - .32, min(o[j], c[j])), .64, max(abs(c[j] - o[j]), .002), color=col))
    xs = np.arange(a, T + 1)
    ys = np.array([float(v6h.at(base["ln"], d.n_at(line_tf, read.prev5(d, j)))) for j in xs])
    x = dict(R=dict(T=str(end[T])[:19]), d=d, tf=line_tf, sg=sg)
    w = I.line_band(x)
    ax.plot(xs, ys, color="black", lw=1.6); ax.fill_between(xs, ys - w, ys + w, color="gray", alpha=.18)
    ax.text(a, ys[0], f"使った線(帯±{100 * w:.1f}pips)", va="bottom", fontsize=11)
    # 印の字はロウソクに重ならないよう、上と下の帯にまとめて置く(矢印で足を指す)
    lo, hi = float(l[a:T + 1].min()), float(h[a:T + 1].max()); span = hi - lo; used = {True: [], False: []}
    for q in mine.itertuples():
        j = ix(q.time_utc)
        below = (sg > 0) != (q.moment in ("返した足", "確かめた足"))
        tx = min(j, T - 4); gap = (T - a) * .11; k = 0
        while any(kk == k and abs(tx - u) < gap for u, kk in used[below]): k += 1
        used[below].append((tx, k))
        y = lo - span * (.07 + .065 * k) if below else hi + span * (.07 + .065 * k)
        ax.annotate(q.moment, xy=(j, l[j] if below else h[j]), xytext=(tx, y), ha="center", va="top" if below else "bottom", fontsize=12, color=MARK[q.moment],
                    arrowprops=dict(arrowstyle="->", color=MARK[q.moment], lw=.9))
    ax.set_ylim(lo - span * .3, hi + span * .3); ax.set_xlim(a - 2, T + 4)
    ticks = [int(j) for j in np.linspace(a, T, 7)]
    ax.set_xticks(ticks); ax.set_xticklabels([str(np.datetime64(end[j] + JST, "m"))[5:].replace("T", " ") for j in ticks], fontsize=9)
    ax.set_title("5分足(日本時間・足が閉じた時刻)。右端=答えを出した時刻。後の足は描いていない", fontsize=11, loc="left")
    jst = str(np.datetime64(end[T] + JST, "m")).replace("T", " ")
    fig.text(.01, .965, f"{name} 実験・観測専用・入ってよいではない  {jst} {m.side}  区分: {word}  {m.line_key.split('|')[0]}の線({m.line_key.split('|')[1]})", fontsize=15)
    y = .90
    def put(text, color="black", size=11, step=None):
        nonlocal y
        fig.text(.70, y, text, fontsize=size, color=color, va="top"); y -= step or (.027 * (text.count("\n") + 1))
    for k in ("K24", "K28", "K43"):
        a_ = getattr(m, k); put(f"{k} = {a_}", ACOL.get(a_, "black"), 15, .036)
        put(wrap(getattr(m, f"{k}_why"), 34)[:240], "#333333", 9.5, .019 * (wrap(getattr(m, f'{k}_why'), 34)[:240].count("\n") + 1) + .012)
    put("時刻ごとの答え(K24 / K28 / K43)", size=12, step=.03)
    for q in mine.itertuples():
        put(f"{str(np.datetime64(q.time_utc) + JST).replace('T', ' ')[5:]} {q.moment}: {q.K24} / {q.K28} / {q.K43}", MARK[q.moment], 10.5, .024)
    y -= .012
    row = R[R.id == m.row_id] if m.row_id else R.iloc[0:0]
    if len(row):
        f = row.iloc[0]
        put(f"行 {f.id}: この線の何回目の抜けか\n  確かめた抜けで{f.nth_k28}回目 / 終値が外へ出た数で{f.nth_close}回目\n  (上の K28 の文の「何回目」は抜けた足から数えた物)", size=10)
        put(f"1回目の抜けから {f.min_from_first_k28}分(終値で数えると{f.min_from_first_close}分)", size=10)
        put(f"同じ線・向きの前の行から {f.min_from_prev_row_same_line or '(前の行なし)'}分", size=10)
        g = R[(R.group_C == f.group_C) & (R.time_utc <= f.time_utc)]
        put(f"組C {f.group_C}: この時刻まで{len(g)}行(後も含め{f.group_C_rows_total}行)。A={f.group_A_rows_total}行 B={f.group_B_rows_total}行", size=11)
        for q in R[R.group_C == f.group_C].itertuples():
            put(f"  {q.id} {str(np.datetime64(q.time_utc) + JST).replace('T', ' ')[5:]} 線{float(q.rep_line_px):.3f}", size=9.5, step=.02)
    else:
        put("この出来事は9,585行に無い(返していないので行が無い)。組の行数 0", size=10)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"; fig.savefig(path); plt.close(fig)
    Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(name, word, m.time_utc, m.side, m.row_id, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    folder = sys.argv[1]
    E = pd.read_csv(TAB / "step_bb_royal_moments.csv.gz", dtype=str, keep_default_na=False)
    R = pd.read_csv(TAB / "step_bb_royal_rows.csv.gz", dtype=str, keep_default_na=False)
    _, ev = T_.load_tables(); _, c = S.load(folder); d = read.prep(c)
    P = picks(E, R)
    only = sys.argv[2:]
    for name, word, m in P:
        if only and name not in only: continue
        draw(d, name, word, m, ev, E, R)
