"""実験。観測専用 / READY通知不可 / 売買未使用。手順BC: 1枚に1本の線。v6 の数え方の止め・抜け・キリ番・上の足の山谷を描く。入る所の絵ではない。売買の線は無い。
python -B step_bc_pics.py key | draw BC01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


T_ = _load("v7stepbct", HERE / "code/step_bc_table.py")
VP = _load("v7stepbcvp", HERE / "code/step_av_pics.py")
AF, AV, read, np, pd, I, TAB, plt = T_.AF, T_.AV, T_.read, T_.np, T_.pd, T_.I, T_.TAB, VP.plt
AT = AF.AT
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bc"
KEY = TAB / "step_bc_key.csv"
SEED = 20270101
JST = np.timedelta64(9, "h")
WANT = [("a", True), ("b", True), ("c1h", True), ("c4h", True), ("cyen", True), ("d", True), ("a", False), ("b", False), ("c1h", False), ("c4h", False), ("cyen", False), ("d", False)]
SHORT = dict(a="(a)場面の線", b="(b)先の一番近い壁", c1h="(c)利確候補 1時間足の山谷", c4h="(c)利確候補 4時間足の山谷", cyen="(c)利確候補 1円のキリ番", d="(d)役割が替わった線")


def make_key():
    X = pd.concat([AF.read_tab(TAB / f"step_bc_{n}.csv.gz").assign(source=n) for n in T_.NAMES], ignore_index=True)
    rng = np.random.default_rng(SEED); out = []; times = []
    for k, ok in WANT:
        n = pd.to_numeric(X[f"bc_{k}_n"], errors="coerce"); Q = X[(n == 4) if ok else (n < 4)]
        for i in rng.permutation(len(Q)):
            r = Q.iloc[int(i)]; t = np.datetime64(r.time_utc, "ns")
            if any(abs(t - u) < np.timedelta64(24, "h") for u in times): continue
            times.append(t); out.append(dict(name=f"BC{len(out) + 1:02d}", line=k, want="○" if ok else "×", source=r.source, id=r.id, time_utc=r.time_utc, side=r.side)); break
        print(k, ok, "行", len(Q))
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out).to_string(index=False))


def jst(t, fmt=16):
    return str(t + JST)[5:fmt].replace("T", " ").replace("-", "/")


def candles(ax, d, tf, a, z):
    o, h, l, c = (v[a:z] for v in d.arr[tf])
    for i in range(z - a):
        col = "#0a8a3a" if c[i] >= o[i] else "#c22"
        ax.vlines(i, l[i], h[i], color=col, lw=.8); ax.add_patch(plt.Rectangle((i - .33, min(o[i], c[i])), .66, max(abs(c[i] - o[i]), 1e-4), color=col, lw=0))
    step = max(1, (z - a) // 8); ax.set_xticks(range(0, z - a, step)); ax.set_xticklabels([jst(d.end[tf][a + i]) for i in range(0, z - a, step)], fontsize=10)
    ax.set_xlim(-2, (z - a) * 1.06); return float(l.min()), float(h.max())


def marks(d, T, tf, px, lt, sg):
    """AF.v6 と同じ数え方の中身(止め・抜けの足)。"""
    line_t = T + T_.FIVE if lt is None else lt
    C = AT.count(d, T, tf, px, sg, line_t); cl = d.arr[tf][3]; to = C["to"]; per = AF.PERH[tf]

    def keep(i, s):
        x = cl[i:min(i + max(int(per), 1), to)] - px; return not bool((s * x < -read.Z).any())
    st = [i for i, s in C["touches"] if i < to and keep(i, s)]
    frm = st[0] - 1 if st else C["a"]
    x = cl[frm:to] if to > frm else cl[0:0]; side = np.where(x > px + read.Z, 1, np.where(x < px - read.Z, -1, 0)); at = np.flatnonzero(side != 0); s = side[at]
    fl = [frm + int(at[k]) for k in range(1, len(s)) if s[k] != s[k - 1]]

    def clus(idx, w):
        got, start, n = {}, None, 0
        for i in idx:
            if start is None or i - start > w: n += 1; start = i
            got[i] = n
        return got
    return C, st, clus(st, AF.W6[tf]), clus(fl, int(2 * per)), frm


def draw(d, m):
    from PIL import Image
    T = np.datetime64(m.time_utc, "ns"); sg = 1 if m.side == "買い" else -1; k = m.line
    A, V = T_.rows_of(m.source); r = next(A[A.id == m.id].itertuples()); v = next(V[V.id == m.id].itertuples())
    row = T_.one(d, r, v); L = T_.lines_of(d, T, sg, (v.k36v7_tf, v.k36v7_lo, v.k36v7_hi, v.k36v7_brk_t, v.k36_v8))
    if r.k23_tf: L["a"] = (r.k23_tf, float(r.k23_px), np.datetime64(r.k23_line_t, "ns"), "場面の水平の線")
    tf, px, lt, nm = L[k]; f = [row[f"bc_{k}_c{n}"] for n in (1, 2, 3, 4)]; ns, nb = row[f"bc_{k}_stops"], row[f"bc_{k}_breaks"]
    C, st, sno, bno, frm = marks(d, T, tf, px, lt, sg)
    assert (max(sno.values(), default=0), max(bno.values(), default=0)) == (ns, nb), (m.name, ns, nb)
    a, n, to = C["a"], C["n"], C["to"]; _, h, l, c = d.arr[tf]; TF = I.TFJ[tf]; now = AV.now_price(d, T)
    yen = float(np.round(px)); gap = 100 * abs(px - yen)
    fig = plt.figure(figsize=(20, 22))

    def panel(ax, start, title):
        lo, hi = candles(ax, d, tf, start, n); lo, hi = min(lo, px), max(hi, px); pad = .12 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
        ax.axhspan(px - read.Z, px + read.Z, color="#888", alpha=.22); ax.axhline(px, color="black", ls="--", lw=1.5)
        ax.text(0, px, f"{SHORT[k]} {px:.3f}", fontsize=13, va="bottom", bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="black", lw=.8), zorder=9)
        if lo - pad < yen < hi + pad:
            ax.axhline(yen, color="#00803c", ls=":", lw=2)
            ax.text((n - start) * .45, yen, f"キリ番 {yen:.0f}円 線との離れ {gap:.1f}pips", color="#00803c", fontsize=13, va="bottom", zorder=9, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="#00803c", lw=.8))
        if lt is not None and to >= start:
            ax.axvline(to - start - .5, color="#c00", ls=":", lw=1.4); ax.text(to - start - .5, hi + pad * .6, "抜けた足(ここから右は数えない)", color="#c00", fontsize=12, ha="right")
        for j, (i, s) in enumerate(C["touches"]):
            if i < start: continue
            y = float(l[i] if s > 0 else h[i]); used = i in sno
            ax.plot(i - start, y, "o", ms=15 if used else 10, mfc="none", mec="#1546d0" if used else "#999", mew=2.2 if used else 1.3, zorder=7)
            ax.annotate(f"止{sno[i]}" if used else ("後" if i >= to else "通"), (i - start, y), textcoords="offset points", xytext=(0, (-18 - 11 * (j % 3)) if s > 0 else (12 + 11 * (j % 3))),
                        ha="center", fontsize=11 if used else 9, color="#1546d0" if used else "#777", zorder=8)
        for j, i in enumerate(sorted(bno)):
            if i < start: continue
            up = c[i] > px
            ax.plot(i - start, float(c[i]), "x", ms=10, mew=2.2, color="#a000a0", zorder=7)
            ax.annotate(f"抜{bno[i]}", (i - start, float(c[i])), textcoords="offset points", xytext=(0, (9 + 10 * (j % 3)) if up else (-17 - 10 * (j % 3))), ha="center", fontsize=10, color="#a000a0", zorder=8)
        ax.plot(n - 1 - start, now, "o", ms=7, color="black", zorder=9); ax.annotate(f"今 {now:.3f}", (n - 1 - start, now), textcoords="offset points", xytext=(9, 0), va="center", fontsize=11)
        ax.set_title(title, loc="left", fontsize=13)

    panel(fig.add_axes([.04, .645, .94, .255]), a, f"止め・抜けを数える範囲の全部: {TF}足 {n - a}本(日本時間)。青丸=数えた止め(6時間の固まりで番号) 灰丸=数えない(通=通り抜け・後=抜けた後) 紫×=数えた抜け(2時間の固まりで番号)")
    z = max(a, n - max(60, min(200, n - (min(list(sno) + [n - 60]) - 10))))
    panel(fig.add_axes([.04, .345, .94, .255]), z, f"右の方を大きく: {TF}足 直近{n - z}本(番号は上と同じ)")
    utf, w, last = ("D", 5, 800) if tf == "H4" else ("H4", 2, 600)
    ax = fig.add_axes([.04, .035, .94, .255]); un = d.n_at(utf, T); ua = max(0, un - last); o_, h_, l_, c_ = (x[ua:un] for x in d.arr[utf])
    UP, UPW = read.upper_swings(d, T, tf); P = read.upper.pivots_k(pd.DataFrame(dict(o=o_, h=h_, l=l_, c=c_)), w)
    show = max(ua, un - (260 if utf == "H4" else 300)); near = [(p, ua + i) for p, i in P if abs(p - px) <= UPW + 1e-9]
    if near: show = max(ua, min(show, max(i for _, i in near) - 20))
    lo, hi = candles(ax, d, utf, show, un); lo, hi = min(lo, px), max(hi, px); pad = .08 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
    ax.axhspan(px - UPW, px + UPW, color="#f0b400", alpha=.3); ax.axhline(px, color="black", ls="--", lw=1.2)
    for p, i in P:
        j = ua + i - show
        if j < 0: continue
        hit = abs(p - px) <= UPW + 1e-9; ax.plot(j, p, "D" if hit else ".", ms=10 if hit else 6, mfc="#f0b400" if hit else "#555", mec="black" if hit else "#555", zorder=7)
    ax.set_title(f"条件1 上の足で引けるか: {I.TFJ[utf]}足の山谷(黒点)。黄色の帯=線±{100 * UPW:.1f}pips(4時間足ATRの1/4)に山谷があれば○(ひし形) → 帯の中の山谷 {len(near)}個" + ("(絵より古い物を含む)" if near and min(i for _, i in near) < show else ""), loc="left", fontsize=13)
    ans = "4つ全部 ○" if f == ["○"] * 4 else f"{f.count('○')}/4 → ×"
    fig.text(.02, .983, f"{m.name}  実験・観測専用・入ってよいではない   手順BC  {m.source} {m.id} {m.side} {jst(T)}(日本時間 {str(T + JST)[:4]}年)   線: {SHORT[k]} {px:.3f} {TF}足", fontsize=15, color="#b00")
    fig.text(.02, .962, f"答え {ans}    1 上の足で引ける={f[0]}    2 止め3回以上={f[1]}({ns}回)    3 キリ番20pips以内={f[2]}({gap:.1f}pips)    4 抜け3回未満={f[3]}({nb}回)", fontsize=18)
    fig.text(.02, .944, f"この行の K23: 前の答え(v6)={row['bc_K23_v6']}  場面の線が3つ以上={row['bc_K23_a3']}  どれかの線が4つ全部={row['bc_K23_any4']}({row['bc_K23_any4_lines']})。線の中身: {nm}。数え方と数字は AI の仮。" + ("抜けていない線なので今までの全部を数える。" if lt is None else ""), fontsize=13)
    OUT.mkdir(parents=True, exist_ok=True); tmp = T_.WORK / f"{m.name}.png"; fig.savefig(tmp, dpi=75); plt.close(fig)
    p = OUT / f"{m.name}.png"; Image.open(tmp).convert("RGB").quantize(64).save(p, optimize=True)
    print(m.name, k, tf, px, f, ns, nb, p.stat().st_size)


if __name__ == "__main__":
    if sys.argv[1] == "key": make_key()
    else:
        d = T_.load(); K = AF.read_tab(KEY)
        for m in K.itertuples():
            if m.name in sys.argv[2:]: draw(d, m)
