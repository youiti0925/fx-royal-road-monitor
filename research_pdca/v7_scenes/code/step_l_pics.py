"""実験。観測専用 / READY通知不可 / 売買未使用。手順L: K29 と K23 の答えを目で確かめる絵。項目の決まりは変えない。場面の記録だけ。
python -B step_l_pics.py DIR key            (tables/step_l_key.csv を作る)
python -B step_l_pics.py DIR draw L01 ...   (docs/research/v7_scenes/step_l/ に描く。DIR は c.pkl の置き場所)
下の図は items45_pics.one の5分足の絵そのもの(上に題、下に数えた足の絵を足す)。"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
END = "2024-02-01"


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


V = _load("v7items45pics", HERE / "code/items45_pics.py")
M = _load("v7items45", HERE / "code/items45.py")
B, S, P, read, np, pd, plt, dr, I = V.B, V.S, V.P, V.read, V.np, V.pd, V.plt, V.dr, M.I
import matplotlib.figure                                    # noqa: E402
from PIL import Image                                       # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_l"
KEY = HERE / "tables/step_l_key.csv"
H = np.timedelta64(1, "h")
BLUE, PUR, ORG, BLK = dr.BLUE, dr.PUR, "#e65100", "#000000"


def table(suf):
    T = B.read_csv(HERE / f"tables/items45_{suf}.csv.gz")
    return T[T.time_utc < END].assign(source=f"items45_{suf}")


def even(T, n):
    T = T.sort_values(["time_utc", "side"])
    return T.iloc[[int((i + .5) * len(T) / n) for i in range(n)]] if len(T) > n else T


def make_key():
    a, b = table("halfyear"), table("2y_extra"); both = pd.concat([a, b])
    k29 = both[both.K29 == "○"].sort_values("time_utc"); yes = both[both.K23 == "○"]; no = a[a.K23 == "×"]
    print("K29 ○", len(k29), "K23 ○", len(yes), "K23 × (半年分)", len(no))
    rows = [(r, "K29") for r in k29.itertuples()] + [(r, "K23") for r in even(yes, 6).itertuples()] + [(r, "K23") for r in even(no, 6).itertuples()]
    out = [dict(name=f"L{i:02d}", source=r.source, id=r.id, time_utc=r.time_utc, side=r.side, item=k, answer=getattr(r, k)) for i, (r, k) in enumerate(rows, 1)]
    pd.DataFrame(out).to_csv(KEY, index=False); print(pd.DataFrame(out).to_string(index=False))


def scene(d, r, suf):
    """items45.one と同じ順で、この行の読み・場面の足・水平の線を作り直す。"""
    L = B.read_csv(HERE / f"tables/scene_lines_{suf}.csv"); L = L[L.time_utc < END]
    g = L[(L.after_outcome == "戻って返した") & (L.after_back_t == r.time_utc) & (L.side == r.side)]
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; R = read.read_data(d, T)
    order = M.ranked(d, T, g, sg, M.RANK)
    now_row, now_e = M.slant_entry(R, order, sg)
    base = now_row if now_e is not None else M.ranked(d, T, g, sg, {"2": 0, "3": 0, "4": 1, "1": 2})[0]
    tf = base.tf if base.tf in ("M15", "M5") else "M15"
    flat = [q for q in order if q.type == "4"] or [q for q in order if q.type in "23"]
    k23 = None if not flat else (flat[0].tf if flat[0].tf in read.LEVEL_LOOK else "M15", float(flat[0].line_px))
    return L, T, sg, dict(R=R, d=d, tf=tf, sg=sg), k23


def candles(ax, d, tf, a, z):
    o, h, l, c = (v[a:z] for v in d.arr[tf]); xs = np.arange(len(o)); col = np.where(c >= o, dr.GRN, dr.RED)
    ax.vlines(xs, l, h, colors=col, lw=.6); ax.vlines(xs, np.minimum(o, c), np.maximum(o, c) + 1e-4, colors=col, lw=max(1.0, 700 / max(len(o), 1)))
    ax.set_xlim(-len(o) * .01, len(o) * 1.09)
    t = list(range(0, len(o), max(1, len(o) // 8))); ax.set_xticks(t); ax.set_xticklabels([P.jst(d.end[tf][a + i]) for i in t], fontsize=11)
    ax.tick_params(axis="y", labelsize=11)
    return float(l.min()), float(h.max())


def ix(d, tf, t):
    return int(np.searchsorted(d.end[tf], np.datetime64(t, "ns"), "left"))


def tag(ax, x, y, text, col, up, k=0, ms=9, marker="o", fs=11):
    """点に丸を付け、番号を上下へ少しずつずらして書く。"""
    ax.plot(x, y, marker, ms=ms, mfc="none", mec=col, mew=1.8, zorder=6)
    dy = (13 + 14 * (k % 3)) * (1 if up else -1)
    ax.annotate(text, (x, y), textcoords="offset points", xytext=(0, dy), ha="center", va="bottom" if up else "top", color=col, fontsize=fs,
                arrowprops=dict(arrowstyle="-", ls=":", lw=.8, color=col, shrinkA=0, shrinkB=4), zorder=7)


def level(ax, n, y, text, col, ls="-", lw=1.4, va="bottom"):
    ax.plot([0, n], [y, y], color=col, ls=ls, lw=lw, zorder=4)
    ax.text(0, y, text, color=col, fontsize=11.5, va=va, ha="left", bbox=dict(fc="white", ec="none", alpha=.8, pad=.5), zorder=7)


def base_picture(d, r, L, work, overlay):
    """items45_pics.one の絵に、保存の直前に overlay(fig, パネル) を足す。"""
    got = {}

    class Panel(P.Panel):
        def __init__(self, *a, **k):
            super().__init__(*a, **k); got["p"] = self
    old_panel, old_save, old_fixed, old_out = V.P.Panel, matplotlib.figure.Figure.savefig, V.dr.fixed, V.OUT

    def save(fig, *a, **k):
        overlay(fig, got["p"]); return old_save(fig, *a, **k)
    V.P.Panel, matplotlib.figure.Figure.savefig, V.dr.fixed, V.OUT = Panel, save, (lambda *a: None), work
    try:
        V.one(d, r, L)
    finally:
        V.P.Panel, matplotlib.figure.Figure.savefig, V.dr.fixed, V.OUT = old_panel, old_save, old_fixed, old_out
    return Image.open(work / f"{r.id}.png").convert("RGB")


def banner(lines, work):
    fig = plt.figure(figsize=(22, .34 * len(lines) + .2))
    for k, (s, col, fs) in enumerate(lines): fig.text(.008, 1 - (.1 + .34 * k) / (.34 * len(lines) + .2), s, fontsize=fs, color=col, va="top")
    fig.savefig(work / "banner.png", dpi=75); plt.close(fig)
    return Image.open(work / "banner.png").convert("RGB")


def stack(images, path):
    out = Image.new("RGB", (max(i.width for i in images), sum(i.height for i in images)), "white"); y = 0
    for i in images: out.paste(i, (0, y)); y += i.height
    for w in (out.width, 1500, 1400, 1300):
        x = out if w == out.width else out.resize((w, round(out.height * w / out.width)), Image.LANCZOS)
        x.quantize(colors=128, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000: break
    print(path.name, x.size, path.stat().st_size, flush=True)


# ---------------- K23 ----------------
def k23_detail(d, T, tf, px):
    """I.score4 と同じ数え方で、数えた足も返す。"""
    off = d.off.get(tf, 0); n = d.n_at(tf, T); o, h, l, c = (v[off:n] for v in d.arr[tf]); atr = d.X["atr"][tf][:n - off]; a = max(0, len(c) - read.LEVEL_LOOK[tf])
    got, _ = read.v5.touch_events(o, h, l, c, atr, px, a, len(c))
    side = np.where(c[a:] > px + read.Z, 1, np.where(c[a:] < px - read.Z, -1, 0)); at = np.flatnonzero(side != 0); s = side[at]
    br = [(off + a + int(at[k]), int(s[k])) for k in range(1, len(s)) if s[k] != s[k - 1]]
    utf, k, last = ("D", 5, 800) if tf == "H4" else ("H4", 2, 600)                    # read.upper_swings と同じ
    nu = d.n_at(utf, T); u0 = max(0, nu - last); uo, uh, ul, uc = (v[u0:nu] for v in d.arr[utf])
    sw = read.upper.pivots_k(pd.DataFrame(dict(o=uo, h=uh, l=ul, c=uc)), k)
    UP, W = read.upper_swings(d, T, tf)
    assert np.allclose(UP, [p for p, _ in sw])
    hit = [(u0 + i, p, abs(p - uh[i]) < 1e-9) for p, i in sw if abs(p - px) <= W + I.EPS]
    near = min((abs(p - px) for p, _ in sw), default=None)
    q = I.score4(d, T, tf, px)
    assert q["stops"] == len(got) and q["breaks"] == len(br)
    return dict(q=q, a=off + a, z=n, touches=[(off + i, s_) for i, s_ in got], breaks=br, utf=utf, u0=u0, nu=nu, hit=hit, W=W, near=near)


def draw_k23(d, r, suf, work, name):
    L, T, sg, x, k23 = scene(d, r, suf); tf, px = k23; D = k23_detail(d, T, tf, px); q = D["q"]; f = q["f"]; TF = I.TFJ
    why = I.text4(px, f, q["stops"], q["breaks"])
    assert why in r.K23_why and r.K23_why.startswith(f"{px:.3f}(") and f"{TF[tf]}足で数える" in r.K23_why, (why, r.K23_why)
    assert I.yn(all(f)) == r.K23
    rnd = float(np.round(px)); far = 100 * abs(px - rnd)
    ce = [("1 上の足で引ける", f"{TF[D['utf']]}足の山谷が線の±{100 * D['W']:.1f}pips内に {len(D['hit'])}個" + ("" if D["hit"] else f"(一番近い物は{100 * D['near']:.1f}pips)"), f[0]),
          ("2 止め3回以上", f"{q['stops']}回", f[1]), ("3 キリ番20pips以内", f"{rnd:.3f}まで {far:.1f}pips", f[2]), ("4 抜け3回未満", f"{q['breaks']}回", f[3])]
    bad = [n.split()[0] for n, _, v in ce if not v]
    lines = [(f"{name}  K23(水平の線の4条件)= {r.K23}   {r.id} {r.side} {r.time_jst[:16]}(日本時間)   数えた線 {px:.3f}({TF[tf]}足で数える)" + (f"   ×の条件: {'・'.join(bad)}" if bad else "   4つとも○"), BLK, 17),
             ("   ".join(f"条件{n} = {I.yn(v)}({t})" for n, t, v in ce[:2]), BLK, 14), ("   ".join(f"条件{n} = {I.yn(v)}({t})" for n, t, v in ce[2:]), BLK, 14),
             (f"番号: 1=上の足の山谷(紫) / 2-n=止めと数えた触れ(青。帯に触れた最初の足) / 3=キリ番(橙) / 4-n=終値が線の反対側へ移った足(黒の×)。数える範囲は{TF[tf]}足 {D['z'] - D['a']}本(上限{read.LEVEL_LOOK[tf]}本)。帯=線の±{100 * read.Z:.0f}pips", BLK, 12)]

    def marks(ax, to_x, lo_i, fs=11):
        _, h, l, c = d.arr[tf]; out = 0
        for n, (i, s) in enumerate(D["touches"], 1):
            xx = to_x(i)
            if xx is None: out += 1; continue
            tag(ax, xx, float(l[i] if s > 0 else h[i]), f"2-{n}", BLUE, s < 0, n, fs=fs)
        for n, (i, s) in enumerate(D["breaks"], 1):
            xx = to_x(i)
            if xx is None: continue
            ax.plot(xx, float(c[i]), "x", ms=8, color=BLK, mew=1.8, zorder=6)
            ax.annotate(f"4-{n}", (xx, float(c[i])), textcoords="offset points", xytext=(0, (9 + 11 * (n % 3)) * (1 if s > 0 else -1)), ha="center", va="bottom" if s > 0 else "top", color=BLK, fontsize=fs - 1.5, zorder=7)

    def overlay(fig, p):
        lo, hi = min(p.lo, px - .03), max(p.hi, px + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi); n = p.n - p.a
        level(p.ax, n, px, f"K23が数えた線 {px:.3f}", BLK, "--", 1.6)
        if lo <= rnd <= hi: level(p.ax, n, rnd, f"3 キリ番 {rnd:.3f}(線から{far:.1f}pips)", ORG, ":", 1.8, "top")

        def to_x(i):
            j = p.x(str(d.end[tf][i])[:19])
            return j if 0 <= j < n else None
        marks(p.ax, to_x, p.a)
    top = base_picture(d, r, L, work, overlay)
    fig = plt.figure(figsize=(22, 18.5))
    za = max(D["a"], D["z"] - 160)                                     # 直近の拡大(番号が混むので)
    zx = fig.add_axes([.04, .355, .95, .28]); candles(zx, d, tf, za, D["z"]); o_, h_, l_, c_ = d.arr[tf]; pad = .2 * (h_[za:D["z"]].max() - l_[za:D["z"]].min())
    zx.set_ylim(min(l_[za:D["z"]].min(), px - .03) - pad, max(h_[za:D["z"]].max(), px + .03) + pad); m = D["z"] - za
    zx.axhspan(px - read.Z, px + read.Z, color="#808080", alpha=.2); level(zx, m, px, f"数えた線 {px:.3f}", BLK, "--", 1.5)
    if zx.get_ylim()[0] <= rnd <= zx.get_ylim()[1]: level(zx, m, rnd, f"3 キリ番 {rnd:.3f}", ORG, ":", 2, "top")
    marks(zx, lambda i: i - za if za <= i < D["z"] else None, za, 12)
    zx.set_title(f"上の絵の右端の拡大: 直近の{TF[tf]}足 {m}本(この中の番号だけ。前の番号は上の絵)", fontsize=13, loc="left")
    ax = fig.add_axes([.04, .675, .95, .30]); lo, hi = candles(ax, d, tf, D["a"], D["z"]); n = D["z"] - D["a"]
    lo, hi = min(lo, px, rnd if far <= 60 else px), max(hi, px, rnd if far <= 60 else px); pad = .12 * (hi - lo); ax.set_ylim(lo - pad, hi + pad)
    ax.axhspan(px - read.Z, px + read.Z, color="#808080", alpha=.2); level(ax, n, px, f"数えた線 {px:.3f}", BLK, "--", 1.5)
    if lo - pad <= rnd <= hi + pad: level(ax, n, rnd, f"3 キリ番 {rnd:.3f}(線から{far:.1f}pips)", ORG, ":", 2, "top")
    else: ax.text(.99, .02, f"3 キリ番 {rnd:.3f} は線から{far:.1f}pips(枠の外)", transform=ax.transAxes, ha="right", color=ORG, fontsize=12)
    marks(ax, lambda i: i - D["a"] if D["a"] <= i < D["z"] else None, D["a"])
    ax.set_title(f"数える足の全部: {TF[tf]}足 {n}本(時刻まで。右端=この場面の時刻)。条件2(2-n)と条件4(4-n)", fontsize=13, loc="left")
    utf = D["utf"]; first = min([i for i, _, _ in D["hit"]], default=D["nu"] - 200); a = max(D["u0"], min(first - 10, D["nu"] - 120))
    bx = fig.add_axes([.04, .035, .95, .275]); lo, hi = candles(bx, d, utf, a, D["nu"]); pad = .1 * (hi - lo); bx.set_ylim(min(lo, px) - pad, max(hi, px) + pad)
    bx.axhspan(px - D["W"], px + D["W"], color=PUR, alpha=.12); level(bx, D["nu"] - a, px, f"数えた線 {px:.3f}(薄紫=±{100 * D['W']:.1f}pips)", BLK, "--", 1.2)
    for k, (i, p_, high) in enumerate(D["hit"]):
        tag(bx, i - a, p_, f"1\n{p_:.3f}" if len(D["hit"]) <= 6 else "1", PUR, high, k, ms=10)
    bx.set_title(f"条件1: 上の足({TF[utf]}足。数える範囲は直近{D['nu'] - D['u0']}本、絵は{D['nu'] - a}本)の山谷のうち、線の近くの物に 1" + ("" if D["hit"] else " → 1個も無い"), fontsize=13, loc="left")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    stack([banner(lines, work), top, Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


# ---------------- K29 ----------------
def draw_k29(d, r, suf, work, name):
    L, T, sg, x, _k = scene(d, r, suf)
    ans, why = I.k29(x); assert ans == r.K29 and why == r.K29_why, (why, r.K29_why)
    A, Bpx, C = I._axis_prices(x); w = x["R"]["wave"]["H4"]; neck_ok = I._neck_answer(x)[0] == I.OK
    nk = I._neck(x) if neck_ok else None; q = I._role(x)[0]; tf = x["tf"]
    bname = f"B 首({nk['name']}・{I.TFJ[tf]}足)" if neck_ok else "B 型の線"
    gap = lambda p: 100 * max(A[0] - p, p - A[1], 0.0)
    now = x["R"]["close_px"]
    lines = [(f"{name}  K29(3つの根拠がそろう)= {r.K29}   {r.id} {r.side} {r.time_jst[:16]}(日本時間)   今の終値 {now:.3f}", BLK, 17),
             (f"距離: A帯〜B {gap(Bpx):.1f}pips / A帯〜C {gap(C):.1f}pips / B〜C {100 * abs(Bpx - C):.1f}pips  (K29 は3つが○かだけを見る。距離は答えに使わない)", "#c62828", 15),
             (f"根拠A=K31 4時間足の波の50〜61.8%の帯 {A[0]:.3f}〜{A[1]:.3f}(波 {w['start_px']:.3f}→{w['end_px']:.3f}、端の後の一番深い戻り{100 * w['depth']:.0f}%。今の終値は帯の端から{gap(now):.1f}pips)", ORG, 13),
             (f"根拠B=K33 {bname} {Bpx:.3f}" + (f"(山谷 {nk['a_px']:.3f}・{nk['b_px']:.3f})" if neck_ok else "") + f"    根拠C=K36 役割が変わった線 {C:.3f}({I.TFJ[q['tf']]}足の山谷。状態 {q['role_state']})", BLUE, 13)]

    def overlay(fig, p):
        lo, hi = min(p.lo, Bpx - .03, C - .03), max(p.hi, Bpx + .03, C + .03); p.lo, p.hi = lo, hi; p.ax.set_ylim(lo, hi); n = p.n - p.a
        level(p.ax, n, Bpx, f"{bname} {Bpx:.3f}", BLUE, "-", 2, "bottom" if Bpx >= C else "top")
        level(p.ax, n, C, f"C 役割が変わった線 {C:.3f}", PUR, "--", 2, "bottom" if C > Bpx else "top")
        where = "下" if A[1] < lo else "上" if A[0] > hi else "枠の中"
        if where == "枠の中": p.ax.axhspan(*A, color=ORG, alpha=.18)
        p.ax.text(.99, .02 if where != "上" else .96, f"A 帯 {A[0]:.3f}〜{A[1]:.3f} はこの枠の{where}(真ん中の足の絵と下の4時間足の絵)", transform=p.ax.transAxes, ha="right", color=ORG, fontsize=12.5)
    top = base_picture(d, r, L, work, overlay)
    fig = plt.figure(figsize=(22, 13))
    # 15分足: B の山谷と C の足
    marks = [t for t in q["role_marks"][-2:]]
    ts = [np.datetime64(t, "ns") for t in marks] + ([np.datetime64(nk["a_t"], "ns")] if neck_ok else [])
    a = ix(d, "M15", min(ts)) - 24; z = d.n_at("M15", T)
    ax = fig.add_axes([.04, .53, .95, .43]); lo, hi = candles(ax, d, "M15", a, z); lo, hi = min(lo, Bpx, C), max(hi, Bpx, C); pad = .14 * (hi - lo); ax.set_ylim(lo - pad, hi + pad); n = z - a
    level(ax, n, Bpx, f"{bname} {Bpx:.3f}", BLUE, "-", 2, "bottom" if Bpx >= C else "top"); level(ax, n, C, f"C 役割が変わった線 {C:.3f}", PUR, "--", 2, "bottom" if C > Bpx else "top")
    at = lambda t: ix(d, "M15", t) - a
    _, h15, l15, c15 = d.arr["M15"]
    for k, t in enumerate(marks, 1):
        i = a + at(t); above = bool(c15[i] > C)
        tag(ax, at(t), float(l15[i] if above else h15[i]), f"C 止め{k}", PUR, not above, k)
    for k, (t, word) in enumerate(((q["role_brk_t"], "C 抜けた足"), (q["conf_t"], "C 戻って返した足"))):
        if t: tag(ax, at(t), float(c15[a + at(t)]), word, PUR, k == 0, k + 1, marker="D")
    if neck_ok:
        for k, (px_, t) in enumerate(((nk["a_px"], nk["a_t"]), (nk["b_px"], nk["b_t"])), 1):
            tag(ax, at(t), px_, f"B 山谷{k} {px_:.3f}", BLUE, sg < 0, k)
    ax.set_title("15分足(右端=この場面の時刻)。B の山谷と首、C の止めた足・抜けた足・戻って返した足", fontsize=13, loc="left")
    # 4時間足: A の波と帯
    z = d.n_at("H4", T); a = ix(d, "H4", w["start_t"]) - 20
    bx = fig.add_axes([.04, .05, .95, .41]); lo, hi = candles(bx, d, "H4", a, z); lo, hi = min(lo, A[0], Bpx, C), max(hi, A[1], Bpx, C); pad = .08 * (hi - lo); bx.set_ylim(lo - pad, hi + pad); n = z - a
    bx.axhspan(*A, color=ORG, alpha=.2); level(bx, n, A[1], f"A 帯の上 {A[1]:.3f}", ORG, "-", 1, "bottom"); level(bx, n, A[0], f"A 帯の下 {A[0]:.3f}", ORG, "-", 1, "top")
    level(bx, n, Bpx, f"B {Bpx:.3f}", BLUE, "-", 1.5, "bottom" if Bpx >= C else "top"); level(bx, n, C, f"C {C:.3f}", PUR, "--", 1.5, "bottom" if C > Bpx else "top")
    for k, (t, px_, word) in enumerate(((w["start_t"], w["start_px"], "波の始まり"), (w["end_t"], w["end_px"], "波の端"))):
        tag(bx, ix(d, "H4", t) - a, px_, f"A {word} {px_:.3f}", ORG, (w["dir"] > 0) == (k == 1), 0, ms=11)
    bx.set_title(f"4時間足。A の波(始まり→端)と戻りの帯。B・C の線との離れ", fontsize=13, loc="left")
    fig.savefig(work / "more.png", dpi=75); plt.close(fig)
    stack([banner(lines, work), top, Image.open(work / "more.png").convert("RGB")], OUT / f"{name}.png")


if __name__ == "__main__":
    folder, cmd = Path(sys.argv[1]), sys.argv[2]
    if cmd == "key": make_key()
    else:
        m1, c = S.load(folder); assert str(m1.t.max()) < END, m1.t.max(); d = read.prep(c)
        K = pd.read_csv(KEY, dtype=str); work = folder / "work"; work.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
        tables = {s: table(s.replace("items45_", "")) for s in K.source.unique()}
        for k in K[K.name.isin(sys.argv[3:])].itertuples(index=False):
            row = k[0]; T_ = tables[k.source]; r = next(T_[T_.id == k.id].itertuples())
            (draw_k29 if k.item == "K29" else draw_k23)(d, r, k.source.replace("items45_", ""), work, row)
