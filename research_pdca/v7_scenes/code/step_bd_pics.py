"""実験。観測専用 / READY通知不可 / 売買未使用。手順BD(D50): 3つの根拠(戻りの帯・型・役割が替わった帯)を1枚に描く。売買の線は描かない。
選び方: K30(A=4時間足の波、近さ=1時間足ATR)2以上から6枚、K31○で同じK30が1から3枚、1時間足の波の案だけ○(h1_h○でk31_h×)から3枚。種を決めて無作為、時刻は互いに24時間以上離す。
python -B step_bd_pics.py DIR list / DIR draw BD01 ... / DIR k29 / DIR h / DIR bd3 / DIR row 名前 id src (診断用の1枚を DIR に描く)"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


AO = _load("v7stepbdpo", HERE / "code/step_ao_pics.py")
BD = _load("v7stepbdpt", HERE / "code/step_bd_table.py")
G, S, read, np, pd, END, TAB, plt, JST, jst = AO.G, AO.S, AO.read, AO.np, AO.pd, AO.END, AO.TAB, AO.plt, AO.JST, AO.jst
I, CACHE = BD.I, BD.CACHE
BM = _load("v7stepbdpm", HERE / "code/step_bd_more.py")
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bd"
ORANGE, PURPLE, BLUE, RED = "#e08a00", "#8a2be2", "#1546d0", "#c000c0"


def table():
    return G.read_tab(TAB / "step_bd_table.csv.gz")


def picks():
    X = table(); T = pd.to_datetime(X.time_utc); n = X.K30_h4_h1.astype(int)
    sets = (("K30が2以上", n >= 2, 6), ("K31○でK30が1", (X.K31 == "○") & (n == 1), 3), ("1時間足の波の案だけ○", (X.h1_h == "○") & (X.K31 == "×"), 3))
    rng = np.random.default_rng(20270101); got = []
    for label, m, k in sets:
        c = 0
        for i in rng.permutation(np.flatnonzero(m.values)):
            if c == k: break
            if all(abs(T[i] - T[j]) >= pd.Timedelta(hours=24) for _n, _l, j in got):
                got.append((f"BD{len(got) + 1:02d}", label, int(i))); c += 1
    return [(name, label, X.iloc[i]) for name, label, i in got]


def draw(d, out, work, name, label, r):
    from PIL import Image
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; tf = r.tf; now = float(r.now)
    R = read.read_data(d, T); x = dict(R=R, d=d, tf=tf, sg=sg)
    neck = I._neck(x); neck_ok = I._neck_answer(x)[0] == "○"; line = None if neck_ok else I._pattern_break(x)[2]
    fig = plt.figure(figsize=(16, 20)); ax = [fig.add_axes([.05, y, .91, .25]) for y in (.615, .33, .045)]
    for a_, ptf, count in zip(ax, ("H4", "H1", tf), (130, 130, 130)):
        o_, h, l, c, e = G.bars(d, ptf, T); n = len(c); a = max(0, n - count); w = n - a
        for i in range(a, n):
            col = "#0a8a3a" if c[i] >= o_[i] else "#c22"
            a_.vlines(i - a, l[i], h[i], color=col, lw=.7); a_.add_patch(plt.Rectangle((i - a - .33, min(o_[i], c[i])), .66, max(abs(c[i] - o_[i]), 1e-4), color=col, lw=0))
        lo_, hi_ = float(l[a:].min()), float(h[a:].max()); pad = .12 * (hi_ - lo_); ylo, yhi = lo_ - pad, hi_ + pad
        notes = []

        def band(lo, hi, col, text, xpos):
            nonlocal ylo, yhi
            if hi < ylo - (yhi - ylo) * .35 or lo > yhi + (yhi - ylo) * .35: notes.append(f"{text} {lo:.3f}〜{hi:.3f} は絵の外"); return
            ylo, yhi = min(ylo, lo - .03), max(yhi, hi + .03)
            a_.axhspan(lo, max(hi, lo + .005), color=col, alpha=.18, zorder=0)
            a_.text(xpos * w, (lo + hi) / 2, text, color=col, fontsize=12, va="center", zorder=11, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=col, lw=.8))

        def point(t, px, col, mk, text):
            t = np.datetime64(t, "ns")
            if a and t <= e[a - 1]: notes.append(f"{text} {jst(t)} {px:.3f} は左の外"); return
            xx = min(int(np.searchsorted(e, t, "left")), n - 1) - a
            a_.plot(xx, px, mk, ms=11, color=col, mec="black", zorder=9); a_.annotate(text, (xx, px), textcoords="offset points", xytext=(5, 6), fontsize=11, color=col, zorder=12)

        if r.A_lo: band(float(r.A_lo), float(r.A_hi), ORANGE, f"帯A(4時間足の波の50〜61.8%) K31={r.K31}", .01)
        if r.h1_lo: band(float(r.h1_lo), float(r.h1_hi), PURPLE, f"帯A'(1時間足の波) h1={r.h1_h}", .30)
        if r.C_lo: band(float(r.C_lo), float(r.C_hi), BLUE, f"帯C 替わった帯({G.I.TFJ[r.C_tf]}足) K36={r.K36}", .62)
        if ptf == "H4" and r.A_from_t: point(r.A_from_t, float(r.A_from_px), ORANGE, "s", "A始"); point(r.A_to_t, float(r.A_to_px), ORANGE, "s", "A端")
        if ptf == "H1" and r.h1_from_t: point(r.h1_from_t, float(r.h1_from_px), PURPLE, "s", "A'始"); point(r.h1_to_t, float(r.h1_to_px), PURPLE, "s", "A'端")
        if ptf in ("H1", "H4") and r.C_brk_t:
            point(r.C_brk_t, float(r.C_lo if sg > 0 else r.C_hi), BLUE, "*", "Cを抜けた")
        if ptf == tf:
            if neck["name"] != "なし" and "a_px" in neck:
                point(neck["a_t"], neck["a_px"], RED, "o", "型の点1"); point(neck["b_t"], neck["b_px"], RED, "o", "型の点2")
                x0 = max(0, int(np.searchsorted(e, np.datetime64(neck["a_t"], "ns"), "left")) - a)
                a_.plot([x0, w - 1], [neck["neck_px"]] * 2, color=RED, lw=2); a_.text(max(0, x0 - .34 * w), neck["neck_px"], f"首 {neck['neck_px']:.3f} {neck['name']}({neck['kind']})", color=RED, fontsize=12, va="top")
            if line is not None:
                ln = line["ln"]; xs = np.arange(max(a, int(ln[0])), n); ys = [float(read.v6h.at(ln, i)) for i in xs]
                a_.plot(xs - a, ys, color=RED, lw=2, ls="-"); a_.text(xs[0] - a, ys[0], f"抜けた型の線({R['pattern'][tf]['name']})", color=RED, fontsize=12)
            for k, col in (("m5", "#777"), ("m15", "#222")):
                px = r[f"past_{k}_px"]
                if px and ylo < float(px) < yhi:
                    a_.axhline(float(px), color=col, lw=.8, ls=":"); a_.text(w * (1.005 if k == "m5" else .88), float(px), f"前の首{k} {float(px):.3f}", color=col, fontsize=9, va="center")
        a_.plot(n - 1 - a, now, "o", ms=8, color="black", zorder=10); a_.axhline(now, color="black", lw=.7, ls=":")
        a_.annotate(f"今 {now:.3f}", (n - 1 - a, now), textcoords="offset points", xytext=(9, 0), va="center", fontsize=11, zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.6))
        a_.set_ylim(ylo, yhi); a_.set_xlim(-2, w * 1.1)
        step = max(1, w // 8); a_.set_xticks(range(0, w, step)); a_.set_xticklabels([jst(e[a + i]) for i in range(0, w, step)], fontsize=10)
        a_.set_title(f"{G.I.TFJ[ptf]}足 {w}本(日本時間)" + ("   " + " / ".join(notes) if notes else ""), loc="left", fontsize=11)
    fig.text(.02, .982, f"{name}  手順BD  実験・観測専用・入ってよいではない   {r.src} {r.id} {r.side} {str(T + JST)[:16].replace('T', ' ')}(日本時間)   選び方: {label}", fontsize=15, color="#b00")
    fig.text(.02, .960, f"A 戻りの帯 K31={r.K31}(帯まで {r.A_pips or '-'}pips)  1時間足の波の案={r.h1_h}(帯まで {r.h1_pips or '-'}pips)", fontsize=16, color="#7a4a00")
    fig.text(.02, .943, f"B 型 K33(首)={r.K33}  根拠B(首か型の抜け)={r.B}(線まで {r.B_pips or '-'}pips)   C 替わった帯 K36={r.K36}(帯まで {r.C_pips or '-'}pips)", fontsize=16, color="#00506a")
    who = lambda pre: "  ".join(f"{lab}={r[f'K30_{pre}_{p}']}({r[f'who_{pre}_{p}'] or '-'})" for p, lab in (("m15", "15分ATR内"), ("h1", "1時間ATR内"), ("w", "3値の幅")))
    fig.text(.02, .925, f"K30  A=4時間足: {who('h4')}   |  A=1時間足: {who('h1')}", fontsize=13)
    fig.text(.02, .909, f"前の答え K29={r.K29_old} K30={r.K30_old}({r.K30_old_n}個)    今の値段 {r.now}  1時間足ATR {r.atr1h_pips}pips  15分足ATR {r.atr15_pips}pips", fontsize=13)
    fig.text(.02, .893, "橙=帯A  紫=帯A'  青=帯C(役割が替わった帯)  赤=型(首・型の線)  点線の灰=記録だけの前の首  黒丸=今。帯の色が付いていても答えが×の物がある(札の = を見る)", fontsize=12)
    if new: fig.text(.02, .893, new["line2"], fontsize=13.5, color="#b00")
    p = out / f"{name}.png"; fig.savefig(work / f"{name}_t.png", dpi=75); plt.close(fig)
    Image.open(work / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, r.id, label, p.stat().st_size)


H_IDS = "R0224 R0251 R2506 X0023 X2532 X2902 X3413 X3989 X4018 X4150 X6765".split()


def draw_h(d, out, work, name, r, new=None):
    """2回目: 1時間足の波の案でK29が○の行。1時間足の波の帯を濃く、4時間足の帯を薄く。型の拡大の段と、型から今までの段。"""
    from PIL import Image
    T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1; tf = r.tf; now = float(r.now)
    neck = line = None
    if r.pat_by == "首": neck = read.necks(d, T, tf)["bottoms" if sg > 0 else "tops"]
    else: line, _n = BM.pattern_line(d, T, sg, tf)
    start_t = r.pat_start_t or r.line_a_t; end_t = r.pat_end_t or r.line_brk_t
    e0 = G.bars(d, tf, T)[4]; n0 = len(e0); a0 = BM.bar_i(d, tf, start_t); b0 = min(BM.bar_i(d, tf, end_t if r.pat_by == "首" else str(d.end[tf][BM.bar_i(d, tf, end_t)])), n0 - 1)
    span = max(b0 - a0, 1); w = max(3 * span, 12); s0 = a0 - (w - span) // 2; s1 = min(s0 + w, n0); s0 = max(0, s1 - w)
    if r.pat_by != "首": s1 = min(b0 + 18, n0); s0 = s1 - 54                   # 型の線の行は、抜けた所を大きくする(線は幅いっぱい)
    wide = max(n0 - a0 + 20, 80)
    panels = (("H4", n0, None), ("H1", n0, None), (tf, None, (s0, s1)), (tf, n0, None))
    fig = plt.figure(figsize=(16, 24)); ys0 = (.685, .478, .265, .045)
    for k, ((ptf, _u, win), y) in enumerate(zip(panels, ys0)):
        a_ = fig.add_axes([.05, y, .91, .175])
        o_, h, l, c, e = G.bars(d, ptf, T); n = len(c)
        a, z = win if win else (max(0, n - (130 if k < 2 else wide)), n); width = z - a
        for i in range(a, z):
            col = "#0a8a3a" if c[i] >= o_[i] else "#c22"
            a_.vlines(i - a, l[i], h[i], color=col, lw=.8); a_.add_patch(plt.Rectangle((i - a - .33, min(o_[i], c[i])), .66, max(abs(c[i] - o_[i]), 1e-4), color=col, lw=0))
        lo_, hi_ = float(l[a:z].min()), float(h[a:z].max()); pad = .15 * (hi_ - lo_) + .01; ylo, yhi = lo_ - pad, hi_ + pad
        notes = []

        def band(lo, hi, col, al, text, xpos):
            nonlocal ylo, yhi
            reach = (yhi - ylo) * (.35 if k != 2 else .15)
            if hi < ylo - reach or lo > yhi + reach: notes.append(f"{text} {lo:.3f}〜{hi:.3f} は絵の外"); return
            ylo, yhi = min(ylo, lo - .01), max(yhi, hi + .01)
            a_.axhspan(lo, max(hi, lo + .003), color=col, alpha=al, zorder=0)
            a_.text(xpos * width, (lo + hi) / 2, text, color=col, fontsize=11, va="center", zorder=11, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=col, lw=.8))

        def point(t, px, col, mk, text, dy=6, dx=4):
            i = int(np.searchsorted(e, np.datetime64(t, "ns"), "left")); i = min(i, n - 1)
            if not a <= i < z: notes.append(f"{text} {jst(np.datetime64(t, 'ns'))} {px:.3f} は絵の外"); return
            a_.plot(i - a, px, mk, ms=10, color=col, mec="black", zorder=9); a_.annotate(text, (i - a, px), textcoords="offset points", xytext=(dx, dy), fontsize=11, color=col, zorder=12)

        if r.h1_lo: band(float(r.h1_lo), float(r.h1_hi), PURPLE, .35, "帯A\'(1時間足の波・濃い)", .01)
        if r.A_lo: band(float(r.A_lo), float(r.A_hi), ORANGE, .08, "帯A(4時間足の波・薄い)", .24)
        if r.C_lo: band(float(r.C_lo), float(r.C_hi), BLUE, .16, f"帯C 替わった帯 K36={r.K36}", .47)
        if ptf == "H4" and r.A_from_t: point(r.A_from_t, float(r.A_from_px), ORANGE, "s", "A始"); point(r.A_to_t, float(r.A_to_px), ORANGE, "s", "A端")
        if ptf == "H1" and r.h1_from_t: point(r.h1_from_t, float(r.h1_from_px), PURPLE, "s", "A\'始"); point(r.h1_to_t, float(r.h1_to_px), PURPLE, "s", "A\'端")
        if k >= 2:
            if neck is not None:
                i0 = int(np.searchsorted(e, np.datetime64(neck["a_t"], "ns"), "left")); i1 = int(np.searchsorted(e, np.datetime64(neck["b_t"], "ns"), "left"))
                far = float(r.pat_far); seg = (h if sg < 0 else l)[i0:i1 + 1]; j = i0 + int(np.argmax(-sg * seg))
                x0 = max(0, i0 - a); a_.plot([x0, width - 1], [neck["neck_px"]] * 2, color=RED, lw=2)
                a_.text(width - .5, neck["neck_px"], f"首 {neck['neck_px']:.3f}", color=RED, fontsize=12, va="center", zorder=12, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec=RED, lw=.8))
                point(neck["a_t"], neck["a_px"], RED, "o", "型の点1", -14 if sg > 0 else 6); point(neck["b_t"], neck["b_px"], RED, "o", "型の点2", -14 if sg > 0 else 6)
                if a <= j < z:
                    a_.annotate("", (j - a, far), (j - a, neck["neck_px"]), arrowprops=dict(arrowstyle="<->", color="black", lw=1.4), zorder=12)
                    if k == 2: a_.text(j - a + .3, (far + neck["neck_px"]) / 2, f"高さ {r.pat_height_pips}pips", fontsize=13, zorder=13, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="black", lw=.6))
            else:
                ln = line["ln"]; xs = np.arange(max(a, int(ln[0])), min(z, int(np.searchsorted(e, np.datetime64(r.line_brk_t, "ns"), "left")) + 12))
                a_.plot(xs - a, [float(read.v6h.at(ln, i)) for i in xs], color=RED, lw=2); xl = next((i for i in xs if float(read.v6h.at(ln, i)) > ylo + .04 * (yhi - ylo)), xs[-1]); a_.text(xl - a, float(read.v6h.at(ln, xl)), f"抜けた型の線({r.pat_name})", color=RED, fontsize=12, zorder=12)
                point(r.line_brk_t, float(d.arr["M5"][3][d.n_at("M5", np.datetime64(r.line_brk_t, "ns")) - 1]), RED, "X", f"抜けた終値(線から{r.line_brk_out_pips}pips)", -30 if sg > 0 else 22, -170)
        if k >= 2 and new and new.get("line") is not None:
            ln2 = new["line"]["ln"]; xs = np.arange(max(a, int(ln2[0])), z)
            a_.plot(xs - a, [float(read.v6h.at(ln2, i)) for i in xs], color="#6b3a00", lw=1.8, ls="--")
        if z == n:
            a_.plot(n - 1 - a, now, "o", ms=7, color="black", zorder=10); a_.axhline(now, color="black", lw=.7, ls=":")
            a_.annotate(f"今 {now:.3f}", (n - 1 - a, now), textcoords="offset points", xytext=(9, 0 if k < 2 else 13 if neck is None or now >= neck["neck_px"] else -15), va="center", fontsize=11, zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="black", lw=.6))
        a_.set_ylim(ylo, yhi); a_.set_xlim(-1 - width * .01, width * 1.1)
        step = max(1, width // 8); a_.set_xticks(range(0, width, step)); a_.set_xticklabels([jst(e[a + i]) for i in range(0, width, step)], fontsize=10)
        title = f"{G.I.TFJ[ptf]}足 {width}本(日本時間)" + ("  ← 型の拡大" if k == 2 else "  ← 型の前から今まで" if k == 3 else "")
        a_.set_title(title + ("   " + " / ".join(notes) if notes else ""), loc="left", fontsize=11)
    dash = lambda v: v if v != "" else "-"
    fig.text(.02, .986, f"{name}  手順BD {3 if new else 2}回目  実験・観測専用・入ってよいではない   {r.src} {r.id} {r.side} {str(T + JST)[:16].replace('T', ' ')}(日本時間)   " + (new["title"] if new else "1時間足の波の案で K29=○"), fontsize=12 if new else 15, color="#b00")
    fig.text(.02, .970, f"A\' h1={r.h1_h}(帯まで{dash(r.h1_pips)}pips) / A 4時間足 K31={r.K31}(帯まで{dash(r.A_pips)}pips)   B={r.B}({r.pat_by}・線まで{dash(r.B_pips)}pips)   C K36={r.K36}(帯まで{dash(r.C_pips)}pips)", fontsize=14, color="#00506a")
    if neck is not None: t1 = f"型の高さ: {r.pat_name} 首{r.pat_neck}→一番遠い点{r.pat_far} = {r.pat_height_pips}pips(15分足ATRの{r.pat_height_atr15}倍・1時間足ATRの{r.pat_height_atr1h}倍)"
    else: t1 = f"型の線の抜け: {r.pat_name} 抜けた終値は線から{r.line_brk_out_pips}pips、その後一番出て{r.line_out_max_pips}pips"
    fig.text(.02, .954, t1 + f"   今は{'首' if neck is not None else '線'}より{r.now_beyond_pips}pips先(負=内側に戻り)・状態={r.pat_state}", fontsize=12.5)
    for i, (key, lab) in enumerate((("A1", "帯A\'(1時間足の波の端より後)"), ("C1", "帯C(1時間足の波の端より後)"), ("A", "帯A(4時間足の波の端より後)"), ("C", "帯C(4時間足の波の端より後)"))):
        q = lambda f: dash(r[f"{key}_{f}"])
        fig.text(.02 + .49 * (i % 2), .939 - .014 * (i // 2), f"{lab}: 直近24本中{q('in24')}本・72本中{q('in72')}本が帯に居た。初めて着いて{q('hours_since')}時間", fontsize=12)
    fig.text(.02, .908, "紫=帯A\'(濃い) 橙=帯A(薄い) 青=帯C 赤=型 黒丸=今。横ばいの本数は、波の端の足より後の1時間足で帯に触れた数(時間は週末も入る)", fontsize=12)
    if new: fig.text(.02, .893, new["line2"], fontsize=13.5, color="#b00")
    p = out / f"{name}.png"; fig.savefig(work / f"{name}_t.png", dpi=75); plt.close(fig)
    Image.open(work / f"{name}_t.png").convert("RGB").quantize(96).save(p, optimize=True); print(name, r.id, r.pat_by, f"型の幅の割合 {min(1.0, span / (s1 - s0)):.2f}", p.stat().st_size)


if __name__ == "__main__":
    work, cmd = Path(sys.argv[1]), sys.argv[2]; work.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    if cmd == "list":
        P = pd.DataFrame([dict(pic=n, set=l, src=r.src, id=r.id, time_utc=r.time_utc, side=r.side, K31=r.K31, h1=r.h1_h, K33=r.K33, B=r.B, K36=r.K36, K30_h4_h1=r.K30_h4_h1, who=r.who_h4_h1) for n, l, r in picks()])
        P.to_csv(TAB / "step_bd_key.csv", index=False); print(P.to_string(index=False)); sys.exit()
    m1, c = S.load(CACHE); assert str(m1.t.max()) < END; d = read.prep(c)
    if cmd == "draw":
        for name, label, r in picks():
            if name in sys.argv[3:]: draw(d, OUT, work, name, label, r)
    if cmd == "k29":                                            # 追加: K29 が○になる行(4時間足の波・1時間足ATR内)を全部描く
        X = table()
        for k, (_i, r) in enumerate(X[X.K29_h4_h1 == "○"].iterrows()): draw(d, OUT, work, f"BDK{k + 1}", "追加: K29が○の行(全部)", r)
    if cmd == "h":                                               # 2回目: 1時間足の波の案で K29○ の残り11行
        X = G.read_tab(TAB / "step_bd_table2.csv.gz")
        for k, i in enumerate(H_IDS):
            r = X[(X.id == i) & (X.src == ("半年分" if i[0] == "R" else "追加2年分"))].iloc[0]; assert r.K29_h1_h1 == "○"
            draw_h(d, OUT, work, f"BDH{k + 1:02d}", r)
    if cmd == "bd3":                                             # 3回目: k33_now で×に変わった行6と○のままの行6(無作為・24時間以上離す)
        X = G.read_tab(TAB / "step_bd_table2.csv.gz"); N = G.read_tab(TAB / "step_bd3_table.csv.gz"); assert (N.id == X.id).all()
        T_ = pd.to_datetime(X.time_utc)
        key = pd.read_csv(TAB / "step_bd_key.csv", dtype=str)
        seen = [T_[(X.id == r.id) & (X.src == r.src)].iloc[0] for r in key.itertuples()] + list(T_[X.K29_h4_h1 == "○"]) + [T_[X.id == i].iloc[0] for i in H_IDS]
        rng = np.random.default_rng(20270102); got = []
        for lab, pool in (("×に変わった", np.flatnonzero((X.K33 == "○") & (N.k33_now == "×"))), ("○のまま", np.flatnonzero((X.K33 == "○") & (N.k33_now == "○")))):
            c = 0
            for i in rng.permutation(pool):
                if c == 6: break
                if all(abs(T_[i] - t) >= pd.Timedelta(hours=24) for t in seen): seen.append(T_[i]); got.append((lab, int(i))); c += 1
        klist = []
        for k, (lab, i) in enumerate(got):
            r, q = X.iloc[i], N.iloc[i]; name = f"BD3_{k + 1:02d}"; line = None
            T = np.datetime64(r.time_utc, "ns"); sg = 1 if r.side == "買い" else -1
            if q.k33_now == "×":
                e, _n = BM.pattern_line(d, T, sg, r.tf)
                if e is not None and q.b_now == "○": line = e
            new = dict(line=line, title=f"前 K33=○ → 新 k33_now={q.k33_now}(首より{r.now_beyond_pips}pips先)",
                       line2=f"前: K33=○ B={r.B} K30(4H波/1H波)={r.K30_h4_h1}/{r.K30_h1_h1} → 新: k33_now={q.k33_now} 緩い案={q.k33_now_tol} b_now={q.b_now} K30={q.k30_now_h4}/{q.k30_now_h1} K29={q.k29_now_h4}/{q.k29_now_h1}" + ("  茶の点線=○に残る型の線" if line else ""))
            draw_h(d, OUT, work, name, r, new)
            klist.append(dict(pic=name, group=lab, id=r.id, src=r.src, time_utc=r.time_utc, now_beyond_pips=r.now_beyond_pips, k33_now=q.k33_now, k33_now_tol=q.k33_now_tol, b_now=q.b_now))
        pd.DataFrame(klist).to_csv(TAB / "step_bd3_key.csv", index=False); print(pd.DataFrame(klist).to_string(index=False))
    if cmd == "row":
        X = table(); r = X[(X.id == sys.argv[4]) & (X.src == sys.argv[5])].iloc[0]; draw(d, work, work, sys.argv[3], "診断", r)
