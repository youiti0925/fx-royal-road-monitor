"""実験。観測専用 / READY通知不可 / 売買未使用。手順S の列の絵(手順R の絵と同じ形。守った印は retest_held_s で数えた物だけ緑、他は灰色)。場面の記録で、入る所ではない。
python -B step_s_pics.py DIR key / draw S01 ..."""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


PP = _load("v7steppp", HERE / "code/step_p_pics.py")
OP, P_, L, B, S, read, np, pd, plt, I, END, Image = PP.OP, PP.P_, PP.L, PP.B, PP.S, PP.read, PP.np, PP.pd, PP.plt, PP.I, PP.END, PP.Image
BLUE, PUR, ORG, BLK, RED, GRN, GRAY = PP.BLUE, PP.PUR, PP.ORG, PP.BLK, PP.RED, PP.GRN, "#8a8a8a"
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_s"
KEY = HERE / "tables/step_s_key.csv"
SC = ["retest_held_s", "s_counted", "retest_held_s05", "s05_counted", "cross_win_s", "line_dist_pips", "near_now", "k36_r", "k36_s", "k36_s3", "k36_s_nostop", "k29_s", "k29_n_s"]


def table():
    A = PP.table("halfyear"); R = pd.read_csv(HERE / "tables/step_s_halfyear.csv.gz", comment="#", dtype=str, keep_default_na=False)
    return A.merge(R[["id"] + SC], on="id")


def make_key():
    A = table().sort_values(["time_utc", "side"]).reset_index(drop=True); picked = []; out = []

    def free(i):
        r = A.iloc[i]
        return all(not ((r.id == p.id) or ((r.p_tf, r.p_px) == (p.p_tf, p.p_px) and abs(pd.Timestamp(r.time_utc) - pd.Timestamp(p.time_utc)) < pd.Timedelta("24h"))) for p in picked)

    def take(mask, n, word):
        pool = list(A.index[mask]); print(word, "の行数", len(pool)); got = 0
        for k in range(n):
            mid = int((k + .5) * len(pool) / n)
            hit = next((pool[j] for j in sorted(range(len(pool)), key=lambda j: (abs(j - mid), j)) if free(pool[j])), None)
            if hit is None: break
            r = A.iloc[hit]; picked.append(r); got += 1
            out.append(dict(name=f"S{len(out) + 1:02d}", group=word, id=r.id, time_utc=r.time_utc, side=r.side, p_tf=r.p_tf, p_px=r.p_px, p_side_stops=r.p_side_stops, p_retest_held=r.p_retest_held, **{c: r[c] for c in SC}))
        return got
    got = take(A.k36_s == "○", 8, "k36_s○")
    if got < 8: take((A.k36_s_nostop == "○") & (A.k36_s != "○"), 8 - got, "k36_s_nostop○")
    take(A.k36_s == "まだ", 4, "まだ(近い)")
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out)[["name", "group", "id", "p_tf", "p_side_stops", "p_retest_held", "s_counted", "cross_win_s", "line_dist_pips"]].to_string(index=False))


def draw(d, r, work, name):
    Ls = B.read_csv(HERE / "tables/scene_lines_halfyear.csv"); Ls = Ls[Ls.time_utc < END]
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    src, tf, i, px = P_.pick(d, T, sg, r, near); _u, z = P_.latest(d, T, tf, i, px); m = P_.measure(d, T, sg, tf, px, z)
    q = dict(px=px, dist=round(100 * abs(float(r.now_px) - px), 1)); TF = I.TFJ[tf]; counted = {int(x) for x in r.s_counted.split()}
    lines = [(f"{name}  手順S: k36_s={r.k36_s} / k36_s3={r.k36_s3} / k36_s_nostop={r.k36_s_nostop}    retest_held_s={r.retest_held_s}(数えた守: {r.s_counted or 'なし'} / 0.5倍の案 {r.retest_held_s05})   cross_win_s={r.cross_win_s}   side_stops={r.p_side_stops}   near_now={r.near_now}(線まで {r.line_dist_pips}pips)", GRN, 16),
             (f"{r.id} {r.side} {r.time_jst[:16]}(日本時間)  今の値段 {float(r.now_px):.3f}    手順R k36_r={r.k36_r}    k29_s={r.k29_s}(3つのうち {r.k29_n_s})   K33={r.K33}", BLK, 15),
             (f"調べた線 {px:.3f}({TF}足の山谷)   戻って守った {r.p_retest_held} / 戻された {r.p_retest_fail}    抜けてから {r.p_break_age}本({TF}足)", PUR, 13.5),
             ("印: 止N=片側だけの止め(青○) / ×N=直前24時間のまたぎ(赤×) / 守N 緑=retest_held_s で数えた・灰色=数えなかった / 戻N=戻された(赤▼) / 黄色の地=直前24時間 / 点線の縦=抜けの足", BLK, 12)]

    def overlay(fig, p):
        n = p.n - p.a; lo, hi = OP.lines_on(p.ax, r, q, n, far=60); lo, hi = min(p.lo, lo - .03), max(p.hi, hi + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi)
    top = L.base_picture(d, r, Ls, work, overlay)
    fig = plt.figure(figsize=(22, 19.5)); _, h, l, c = d.arr[tf]

    def mark(ax, x, y, word, col, up, mk, k):
        ax.plot(x, y, mk, ms=9, mfc="none" if mk == "o" else col, mec=col, mew=1.8, zorder=6)
        ax.annotate(word, (x, y), textcoords="offset points", xytext=(0, (15 + 12 * (k % 3)) * (1 if up else -1)), ha="center", va="bottom" if up else "top", color=col, fontsize=11.5, zorder=7,
                    arrowprops=dict(arrowstyle="-", ls=":", lw=.8, color=col))
    zoom = max(m["a"], min(m["n"] - 200, m["s24"] - 20))
    for rect, start, title in (([.04, .70, .95, .28], m["a"], f"{TF}足の数える範囲の全部 {m['n'] - m['a']}本(右端=この場面)。cross_win_s={r.cross_win_s}"), ([.04, .385, .95, .27], zoom, f"右端の拡大: 直近の{TF}足 {m['n'] - zoom}本")):
        ax = fig.add_axes(rect); lo, hi = L.candles(ax, d, tf, start, m["n"]); n = m["n"] - start; lo, hi = min(lo, px - .03), max(hi, px + .03); pad = .15 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
        ax.axvspan(m["s24"] - start - .5, n - .5, color="#fff3b0", alpha=.45, zorder=0)
        ax.axhspan(px - read.Z, px + read.Z, color="#808080", alpha=.2); L.level(ax, n, px, f"調べた線 {px:.3f}", PUR, "--", 1.4)
        for k, g in enumerate(m["stops"], 1):
            if g[0] >= start: mark(ax, g[0] - start, float(h[g[0]] if sg > 0 else l[g[0]]), f"止{k}", BLUE, sg < 0, "o", k)
        for k, j in enumerate(m["chop"], 1):
            if j >= start: mark(ax, j - start, float(c[j]), f"×{k}" + ("抜" if j == m["bk"] else ""), RED, sg > 0, "x", k)
        for k, j in enumerate(m["held"], 1):
            if j >= start: mark(ax, j - start, float(l[j] if sg > 0 else h[j]), f"守{k}", GRN if k in counted else GRAY, sg < 0, "^" if sg > 0 else "v", k)
        for k, j in enumerate(m["fail"], 1):
            if j >= start: mark(ax, j - start, float(c[j]), f"戻{k}", "#8b0000", sg < 0, "v" if sg > 0 else "^", k + 1)
        j = m["bk"] - start
        if 0 <= j <= n: ax.axvline(j, color=BLK, lw=1, ls=":"); ax.text(j, .99, "抜けの足", transform=ax.get_xaxis_transform(), fontsize=11, va="top", ha="right")
        ax.set_title(title, fontsize=13, loc="left")
    mm = re.search(r"4時間足の波 ([\d.]+)\(([^)]+)\)(?:\([^)]*\))?→([\d.]+)\(([^)]+)\)", r.K31_why.split(" / 参考")[0])
    z4 = d.n_at("H4", T); a4 = min(L.ix(d, "H4", mm[2]) - 20, z4 - 120) if mm else z4 - 200
    bx = fig.add_axes([.04, .035, .95, .30]); lo, hi = L.candles(bx, d, "H4", a4, z4); l2, h2 = OP.lines_on(bx, r, q, z4 - a4); lo, hi = min(lo, l2), max(hi, h2); pad = .08 * (hi - lo); bx.set_ylim(lo - pad, hi + pad)
    if mm:
        for px_, t, word in ((float(mm[1]), mm[2], "波の始まり"), (float(mm[3]), mm[4], "波の端")):
            L.tag(bx, L.ix(d, "H4", t) - a4, px_, f"{word} {px_:.3f}", ORG, px_ == max(float(mm[1]), float(mm[3])), 0, ms=11)
    bx.set_title(f"4時間足(右端=この場面)。帯・調べた線・首の線・今の値段。波の長さ {r.k31_wave_bars}本", fontsize=13, loc="left")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    L.stack([L.banner(lines, work), top, Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(Path("/tmp/claude-0/s/297670254253/scratchpad/stepl")); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work"; work.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True); T = table()
        for name, i in zip(K["name"], K.id):
            if name in sys.argv[3:]: draw(d, next(T[T.id == i].itertuples()), work, name)
