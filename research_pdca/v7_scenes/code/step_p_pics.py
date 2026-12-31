"""実験。観測専用 / READY通知不可 / 売買未使用。手順P: 手順O と同じ12場面を、新しい列の印を付けて描き直す(場面の記録。入る所・出る所は描かない)。
python -B step_p_pics.py DIR key / draw P01 ..."""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


OP = _load("v7stepop", HERE / "code/step_o_pics.py")
P_ = _load("v7stepp", HERE / "code/step_p_table.py")
L = OP.L
B, S, read, np, pd, plt, dr, I, END = L.B, L.S, L.read, L.np, L.pd, L.plt, L.dr, L.I, L.END
from PIL import Image                                       # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_p"
KEY = HERE / "tables/step_p_key.csv"
BLUE, PUR, ORG, BLK, RED, GRN = L.BLUE, L.PUR, L.ORG, L.BLK, "#c62828", "#1b7f3b"


def table(suf):
    A = OP.table(suf); N = B.read_csv(HERE / f"tables/step_p_{suf}.csv.gz")
    return A.merge(N[["id"] + P_.COLS], on="id")


def make_key():
    K = pd.read_csv(HERE / "tables/step_o_key.csv", dtype=str); A = {s: table(s.replace("items45_", "")) for s in K.source.unique()}
    out = []
    for name, src, i, t, side, kind in zip(K["name"], K.source, K.id, K.time_utc, K.side, K.kind):
        r = next(A[src][A[src].id == i].itertuples())
        out.append(dict(name="P" + name[1:], source=src, id=i, time_utc=t, side=side, step_o=kind, k36_v_ep_s2=r.k36_v_ep_s2, **{c: getattr(r, c) for c in P_.COLS}))
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out).drop(columns=["source", "time_utc", "step_o"]).to_string(index=False))


def draw(d, r, suf, work, name):
    Ls = B.read_csv(HERE / f"tables/scene_lines_{suf}.csv"); Ls = Ls[Ls.time_utc < END]
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; near = I.atr_h4(dict(R=dict(T=str(T)[:19]), d=d))
    got = P_.pick(d, T, sg, r, near); q = m = None
    if got:
        src, tf, i, px = got; _u, z = P_.latest(d, T, tf, i, px); m = P_.measure(d, T, sg, tf, px, z)
        assert [len(m["stops"]), len(m["chop"]), len(m["held"]), len(m["fail"])] == [int(r.p_side_stops), int(r.p_chop24), int(r.p_retest_held), int(r.p_retest_fail)]
        q = dict(px=px, dist=round(100 * abs(float(r.now_px) - px), 1))
    lines = [(f"{name}  手順P({name.replace('P', 'O')} と同じ場面)   {r.id} {r.side} {r.time_jst[:16]}(日本時間)  今の値段 {float(r.now_px):.3f}", BLK, 17),
             (f"K36 元={r.K36} → 手順O(固まり・止め2以上)={r.k36_v_ep_s2} → 手順P k36_p={r.k36_p} / k36_p1={r.k36_p1}    K33={r.K33}  k31_now 波3本以上={r.k31_now_w3}    k29_p={r.k29_p}(近くでそろうのは {r.k29_n_p}個)", RED, 15)]
    if q is None: lines.append(("調べる線が無い(4時間足ATR以内に、入る向きに強く抜けた水平の線が無い)", PUR, 14))
    else:
        TF = I.TFJ[tf]
        lines += [(f"調べた線 {px:.3f}({TF}足の山谷。{'手順O の s2 が選んだ線' if src == 's2' else '一番近い、入る向きに強く抜けた線'})   片側だけの止め side_stops={r.p_side_stops}   直前24時間のまたぎ chop24={r.p_chop24}(抜けの足を除く {r.p_chop24_ex})   抜ける前に離れた幅 far_before={r.p_far_before}ATR", PUR, 13.5),
                  (f"抜けた後の戻り: 守った retest_held={r.p_retest_held} / 戻された retest_fail={r.p_retest_fail}    抜けてから break_age={r.p_break_age}本({TF}足)", PUR, 13.5),
                  ("印: 止N=片側だけの止め(青○) / ×N=直前24時間のまたぎ(赤×。抜けの足の物は「抜」) / 守N=戻って守った(緑▲) / 戻N=戻された(赤▼) / 黄色の地=直前24時間 / 点線の縦=抜けの足", BLK, 12)]

    def overlay(fig, p):
        n = p.n - p.a; lo, hi = OP.lines_on(p.ax, r, q, n, far=60); lo, hi = min(p.lo, lo - .03), max(p.hi, hi + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi)
    top = L.base_picture(d, r, Ls, work, overlay)
    fig = plt.figure(figsize=(22, 19.5))
    if q is not None:
        _, h, l, c = d.arr[tf]

        def mark(ax, x, y, word, col, up, mk, k):
            ax.plot(x, y, mk, ms=9, mfc="none" if mk == "o" else col, mec=col, mew=1.8, zorder=6)
            ax.annotate(word, (x, y), textcoords="offset points", xytext=(0, (15 + 12 * (k % 3)) * (1 if up else -1)), ha="center", va="bottom" if up else "top", color=col, fontsize=11.5, zorder=7,
                        arrowprops=dict(arrowstyle="-", ls=":", lw=.8, color=col))
        for rect, start, title in (([.04, .70, .95, .28], m["a"], f"{TF}足の数える範囲の全部 {m['n'] - m['a']}本(右端=この場面)"),
                                   ([.04, .385, .95, .27], max(m["a"], min(m["n"] - 200, m["s24"] - 20)), f"右端の拡大: 直近の{TF}足 {m['n'] - max(m['a'], min(m['n'] - 200, m['s24'] - 20))}本")):
            ax = fig.add_axes(rect); lo, hi = L.candles(ax, d, tf, start, m["n"]); n = m["n"] - start; lo, hi = min(lo, px - .03), max(hi, px + .03); pad = .15 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
            ax.axvspan(m["s24"] - start - .5, n - .5, color="#fff3b0", alpha=.45, zorder=0)
            ax.axhspan(px - read.Z, px + read.Z, color="#808080", alpha=.2); L.level(ax, n, px, f"調べた線 {px:.3f}", PUR, "--", 1.4)
            for k, g in enumerate(m["stops"], 1):
                i = g[0]
                if i >= start: mark(ax, i - start, float(h[i] if sg > 0 else l[i]), f"止{k}", BLUE, sg < 0, "o", k)
            for k, i in enumerate(m["chop"], 1):
                if i >= start: mark(ax, i - start, float(c[i]), f"×{k}" + ("抜" if i == m["bk"] else ""), RED, sg > 0, "x", k)
            for k, i in enumerate(m["held"], 1):
                if i >= start: mark(ax, i - start, float(l[i] if sg > 0 else h[i]), f"守{k}", GRN, sg < 0, "^" if sg > 0 else "v", k)
            for k, i in enumerate(m["fail"], 1):
                if i >= start: mark(ax, i - start, float(c[i]), f"戻{k}", "#8b0000", sg < 0, "v" if sg > 0 else "^", k + 1)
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
        m1, c = S.load(folder); assert str(m1.t.max()) < END; d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work_p"; work.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
        tables = {}
        for name, i, src in zip(K["name"], K.id, K.source):
            if name not in sys.argv[3:]: continue
            suf = src.replace("items45_", "")
            if suf not in tables: tables[suf] = table(suf)
            T2 = tables[suf]; draw(d, next(T2[T2.id == i].itertuples()), suf, work, name)
