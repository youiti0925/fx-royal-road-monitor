"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC 3回目の絵。入る所の絵ではない。売買の線は無い。
python -B step_bc3_pics.py key | blind (答え無しの絵を作業場所へ) | draw BC3_01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


T3 = _load("v7stepbc3pt", HERE / "code/step_bc3_table.py")
P2 = _load("v7stepbc3p2", HERE / "code/step_bc2_pics.py")
N, B, AF, AV, read, np, pd, I, TAB, plt = T3.N, T3.B, T3.AF, T3.AV, T3.read, T3.np, T3.pd, T3.I, T3.TAB, P2.plt
candles, jst, SHORT, JST, REASON, OUT = P2.candles, P2.jst, P2.SHORT, P2.JST, P2.REASON, P2.OUT
KEY = TAB / "step_bc3_key.csv"
BLIND = T3.WORK / "blind"
FROM_BC2 = (2, 13, 14, 15, 16, 17, 18, 5)


def table_all():
    return pd.concat([AF.read_tab(TAB / f"step_bc3_{n}.csv.gz").assign(source=n) for n in B.NAMES], ignore_index=True)


def make_key():
    X = table_all(); old = AF.read_tab(TAB / "step_bc2_key.csv").set_index("name"); out = []
    for m in (old.loc[f"BC2_{i:02d}"] for i in FROM_BC2):
        out.append(dict(line=m.line, want="前の絵と同じ場面", source=m.source, id=m.id, time_utc=m.time_utc, side=m.side))
    times = [np.datetime64(t, "ns") for t in pd.concat([AF.read_tab(TAB / "step_bc_key.csv"), old]).time_utc]
    rng = np.random.default_rng(20270103)

    def take(k, mask, want):
        Q = X[mask]
        for i in rng.permutation(len(Q)):
            r = Q.iloc[int(i)]; t = np.datetime64(r.time_utc, "ns")
            if any(abs(t - u) < np.timedelta64(24, "h") for u in times): continue
            times.append(t); out.append(dict(line=k, want=want, source=r.source, id=r.id, time_utc=r.time_utc, side=r.side)); return True
        return False
    num = lambda c: pd.to_numeric(X[c], errors="coerce")
    for k in ("c4h", "a", "b", "c1h", "cyen", "d") * 2:   # 少ない c4h を先に
        take(k, num(f"bc3_{k}_n_all_k05") == 4, "all○")
    for k in ("a", "b", "c1h", "cyen", "d") * 3:   # 足りない分(c4h は行が少ない)
        if len(out) >= 20: break
        take(k, num(f"bc3_{k}_n_all_k05") == 4, "all○")
    for k in rng.permutation(list(N.LINES)):
        if len(out) >= 24: break
        k = str(k); take(k, (num(f"bc3_{k}_n_since_k05") == 4) & (num(f"bc3_{k}_n_all_k05") < 4), "since○all×")
    assert len(out) == 24, len(out)
    K = pd.DataFrame(out); K.insert(0, "name", [f"BC3_{i:02d}" for i in range(1, 25)])
    K["blind"] = [f"Q{i:02d}" for i in np.random.default_rng(7).permutation(24) + 1]
    K.to_csv(KEY, index=False); print("24 場面を選んだ")


def context(d, m):
    T = np.datetime64(m.time_utc, "ns"); sg = 1 if m.side == "買い" else -1
    A, V = B.rows_of(m.source); r = next(A[A.id == m.id].itertuples()); v = next(V[V.id == m.id].itertuples())
    tf, px, lt, nm = N.lines2(d, T, sg, r, v)[m.line]; q = N.measure(d, T, tf, px, sg, lt); C = q["C"]
    a = max(0, C["n"] - read.LEVEL_LOOK[tf]); ball, num = T3.breaks_all(d, tf, px, C)
    return T, tf, px, lt, nm, q, a, max(C["to"], a + 2), ball, num


def halves(fig, d, tf, px, a, to, top, height, marks=None):
    """数える窓を前半・後半の2段で描く。"""
    cut = a + (to - a + 1) // 2
    for row, (s, e) in enumerate(((a, cut), (cut, to))):
        ax = fig.add_axes([.04, top - (row + 1) * height + .03, .94, height - .045])
        lo, hi = candles(ax, d, tf, s, e); lo, hi = min(lo, px), max(hi, px); pad = .09 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
        ax.axhspan(px - read.Z, px + read.Z, color="#888", alpha=.25); ax.axhline(px, color="black", ls="--", lw=1.2)
        ax.set_title(("前半" if row == 0 else "後半(右端が数える窓の終わり)"), loc="left", fontsize=13)
        if marks: marks(ax, s, e)


def save(fig, p):
    from PIL import Image
    tmp = T3.WORK / "tmp.png"; fig.savefig(tmp, dpi=75); plt.close(fig); Image.open(tmp).convert("RGB").quantize(64).save(p, optimize=True)


def blind(d, m):
    T, tf, px, lt, nm, q, a, to, ball, num = context(d, m)
    fig = plt.figure(figsize=(20, 13))
    fig.text(.02, .975, f"{m.blind}  実験・観測専用・入ってよいではない  答え無し  {I.TFJ[tf]}足 {to - a}本  線 {px:.3f}", fontsize=15, color="#b00")
    halves(fig, d, tf, px, a, to, .96, .475)
    BLIND.mkdir(parents=True, exist_ok=True); save(fig, BLIND / f"{m.blind}.png")


def draw(d, m):
    T, tf, px, lt, nm, q, a, to, ball, num = context(d, m); k = m.line
    row = table_all().set_index("id").loc[m.id]; cls = q["clusters"]; _, h, l, c = d.arr[tf]
    s5, s10 = int(row[f"bc2_{k}_stops_k05"]), int(row[f"bc2_{k}_stops_k10"]); since, al = int(row[f"bc3_{k}_breaks_since"]), int(row[f"bc3_{k}_breaks_all"])
    assert (al, since) == (ball, q["breaks"]), m.name
    n = lambda x, key: row[f"bc3_{k}_n_{x}_{key}"]

    def marks(ax, s, e):
        no = 0
        for x in cls:
            w5, w10 = x["why"]["k05"], x["why"]["k10"]
            if w5 == "": no += 1
            got = [(i, sd) for i, sd in x["touches"] if s <= i < e]
            if not got: continue
            i, sd = max(got, key=lambda p: abs((l[p[0]] if p[1] > 0 else h[p[0]]) - px)); y = float(l[i] if sd > 0 else h[i])
            col = "#1546d0" if w5 == "" else "#888"; text = (f"止{no}" + ("" if w10 == "" else f"(1.0は{REASON[w10]})")) if w5 == "" else REASON[w5]
            ax.plot(i - s, y, "o", ms=15 if w5 == "" else 10, mfc="none", mec=col, mew=2.2 if w5 == "" else 1.3, zorder=7)
            ax.annotate(text, (i - s, y), textcoords="offset points", xytext=(0, -20 if sd > 0 else 13), ha="center", fontsize=11, color=col, zorder=8)
        for j, i in enumerate(sorted(num)):
            if not s <= i < e: continue
            up = c[i] > px
            ax.plot(i - s, float(c[i]), "x", ms=9, mew=2, color="#a000a0", zorder=8)
            ax.annotate(f"抜{num[i]}", (i - s, float(c[i])), textcoords="offset points", xytext=(0, (10 + 11 * (j % 3)) if up else (-18 - 11 * (j % 3))), ha="center", fontsize=10, color="#a000a0", zorder=9)
        if s <= q["frm"] < e:
            ax.axvline(q["frm"] - s, color="#e07000", lw=1.6); ax.text(q["frm"] - s, ax.get_ylim()[1], "ここから右が breaks_since", color="#e07000", fontsize=11, va="top")

    fig = plt.figure(figsize=(20, 14))
    halves(fig, d, tf, px, a, to, .88, .44, marks)
    ans = lambda v: "4つ全部○" if v == "4" else f"{v}/4 ×"
    fig.text(.02, .975, f"{m.name}  実験・観測専用・入ってよいではない   手順BC 3回目  {m.source} {m.id} {m.side} {jst(T)}(日本時間 {str(T + JST)[:4]}年)  線: {SHORT[k]} {px:.3f} {I.TFJ[tf]}足", fontsize=15, color="#b00")
    fig.text(.02, .950, f"breaks_all(窓の全部)= {al}回 → k=0.5 {ans(n('all', 'k05'))} / k=1.0 {ans(n('all', 'k10'))}      breaks_since(2回目の形)= {since}回 → k=0.5 {ans(n('since', 'k05'))} / k=1.0 {ans(n('since', 'k10'))}", fontsize=16)
    fig.text(.02, .926, f"止め k=0.5 {s5}回・k=1.0 {s10}回   ひげの通り過ぎ最大 ÷ATR: {row[f'bc3_{k}_over_k05'] or '-'}   紫×=帯の反対側へ終値が移った足(番号は2時間で1つにまとめた回数)  青丸=数えた止め 灰=数えない", fontsize=13)
    four = (row[f"bc2_{k}_c1"], "○" if s5 >= 3 else "×", row[f"bc2_{k}_c3"], "○" if al < 3 else "×")
    fig.text(.02, .906, "breaks_all・k=0.5 の4条件: 上の足で引ける {}  止め3回以上 {}  キリ番の近く {}  抜け3回未満 {}   数字は AI の仮".format(*four), fontsize=13)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{m.name}.png"; save(fig, p)
    print(m.name, k, tf, "止め", s5, s10, "all", al, "since", since, "n_all", n("all", "k05"), "n_since", n("since", "k05"), p.stat().st_size)


if __name__ == "__main__":
    if sys.argv[1] == "key": make_key()
    else:
        d = B.load(); K = AF.read_tab(KEY)
        for m in K.sort_values("blind").itertuples():
            if sys.argv[1] == "blind": blind(d, m)
            elif m.name in sys.argv[2:]: draw(d, m)
