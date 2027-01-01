"""実験。観測専用 / READY通知不可 / 売買未使用。手順BAの2回目の絵: 前(損切りs2・利確t2、薄く)と後(s5・t6、濃く)。勝ち負けは描かない(T より後の足を使わない)。
BA2_01〜12 は BA01〜12 と同じ行。BA2_13〜24 は首4・斜め(型の線)4・水平4 を、種 RandomState(2403) の順に、BA の行・互いの行と24時間より離して取る(答えや向きでは選ばない)。
python -B step_ba2_pics.py DIR list  |  DIR BA2_01 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


B = _load("v7stepba2t", HERE / "code/step_ba2_table.py")
P1 = _load("v7stepba2p1", HERE / "code/step_ba_pics.py")
A, plt = B.A, P1.plt
read, np, pd, I, M, TAB = A.read, A.np, A.pd, A.I, A.M, A.TAB
picture_gate = A.gate                                   # scripts/picture_gate.py(見出しと赤の見送りを決める)
OUT = ROOT / "docs/research/v7_scenes/step_ba2"
JST = np.timedelta64(9, "h")


def picks():
    old = P1.picks()
    R = pd.concat([pd.read_csv(TAB / f"step_ba2_{n}.csv.gz", comment="#", usecols=["id", "line_class"]).merge(
        pd.read_csv(TAB / f"step_ba_{n}.csv.gz", comment="#", usecols=["id", "time_utc"]), on="id").assign(src=n) for n in A.NAMES], ignore_index=True)
    out = {f"BA2_{k[2:]}": (r.id, r.src) for k, r in old.items()}
    times = [np.datetime64(r.time_utc, "ns") for r in old.values()]
    rng = np.random.RandomState(2403); n = 12
    for cls in ("首", "斜め・型の線", "水平"):
        q = R[R.line_class == cls].reset_index(drop=True); got = 0
        for i in rng.permutation(len(q)):
            T = np.datetime64(q.time_utc.iat[i], "ns")
            if all(abs(T - e) > np.timedelta64(24, "h") for e in times):
                times.append(T); got += 1; n += 1; out[f"BA2_{n:02d}"] = (q.id.iat[i], q.src.iat[i])
            if got == 4: break
    return out


def draw(ctx, folder, name, key):
    from PIL import Image
    m1, c, d, src = ctx; rid, sname = key; X, Gr = src[sname]
    x = next(X[X.id == rid].itertuples(index=False)); b = A.one(m1, c, d, x, Gr, detail=True); det = b["_"]
    o = B.more(m1, c, d, x, Gr, b, detail=True); ex = o["_"]; r, sg, T = ex["r"], ex["sg"], ex["T"]
    E = b["entry"]; S0, T0 = b["s2_px"], b["t2_px"]
    S1 = o["s5_px"] if o["s5_ok"] == "置ける" else None; T1 = None if o["t6_px"] == "" else o["t6_px"]
    n5 = d.n_at("M5", T)
    if r.type == "1":
        e, _w, ltf = M.row_line(d, T, r, sg); _i, _n, fn = I._after_break(dict(R=dict(T=str(T)[:19]), d=d, tf=ltf, sg=sg), e)
        start5 = d.n_at("M5", d.end[ltf][int(e["ln"][0])])
    else:
        fn = lambda j: float(r.line_px); start5 = 0
    jt = int(np.searchsorted(d.end["M5"], np.datetime64(r.after_touch_t, "ns"), "left"))
    fig = plt.figure(figsize=(20, 21))
    for tf, count, ja, H, y in (("H1", 120, "1時間足", .245, .672), ("M15", 96, "15分足", .245, .395), ("M5", 48, "5分足", .335, .022)):
        ax = fig.add_axes([.04, y, .68, H]); n = d.n_at(tf, T); a = max(0, n - count)
        o_, h, l, cl = (v[a:n] for v in d.arr[tf]); ends = d.end[tf][a:n]; w = n - a
        for i in range(w):
            col = "#0a8a3a" if cl[i] >= o_[i] else "#c22"
            ax.vlines(i, l[i], h[i], color=col, lw=.8); ax.add_patch(plt.Rectangle((i - .33, min(o_[i], cl[i])), .66, max(abs(cl[i] - o_[i]), 1e-4), color=col, lw=0))
        lo, hi = float(min(l.min(), E)), float(max(h.max(), E))
        must = [p for p in (S0, S1) if p is not None]
        if tf == "M5" and ex["deep"] is not None: must.append(ex["deep"])
        lo, hi = min([lo] + must), max([hi] + must); span = hi - lo
        if tf == "H1" and T1 is not None and lo - 1.5 * span <= T1 <= hi + 1.5 * span: lo, hi = min(lo, T1), max(hi, T1)
        pad = .08 * (hi - lo); y0, y1 = lo - pad, hi + pad; ax.set_ylim(y0, y1); ax.set_xlim(-2, w + 1)
        # (名前, 値段, 色, 線の形, 太さ, 濃さ)
        lines = [("入る値段", E, "black", "-", 2.0, 1)]
        lines.append(("前: 損切りs2", S0, "#e00000", "-", 1.6, .35))
        if T0 != "": lines.append((f"前: 利確t2 {b['t2_src']}", T0, "#1546d0", "-", 1.6, .35))
        if S1 is not None: lines.append((f"後: 損切りs5 {o['s5_src']}", S1, "#e00000", "-", 3.0, 1))
        if T1 is not None: lines.append((f"後: 利確t6 {o['t6_src']}", T1, "#1546d0", "-", 3.4, 1))
        if o["t5_px"] != "" and o["t5_px"] != T1: lines.append((f"t5 {o['t5_src']}(24時間にまたいだ)", o["t5_px"], "#a000c0", "--", 1.4, 1))
        if o["near15_px"] != "": lines.append(("near15 15分足の小さい山谷(記録だけ)", o["near15_px"], "#008080", ":", 1.4, 1))
        if ex["deep"] is not None: lines.append(("deep 抜けた足〜返した足の一番深い端", round(ex["deep"], 3), "#7a4a00", "--", 1.4, 1))
        wp = o["K10s_wall_px"]; lines.append((f"K10の壁 {o['K10s_wall_src']}", wp, "#555", "-.", 1.2, 1))
        if r.type in "23": lines.append(("右の肩(底)", float(r.b_px), "#c000a0", ":", 1.6, 1))
        items = []                                       # 名前は全部、右の外の1列に。枠の外の線は端に寄せて ↑↓ を付ける
        for nm, px, col, ls, lw, al in lines:
            pips = "" if nm == "入る値段" else f" {100 * sg * (px - E):+.1f}pips"
            vis = y0 <= px <= y1
            if vis: ax.axhline(px, color=col, ls=ls, lw=lw, alpha=al, zorder=3)
            mark = "" if vis else ("↑枠の上 " if px > y1 else "↓枠の下 ")
            items.append((float(px), f"{mark}{nm} {px:.3f}{pips}", col, al, vis))
        items.sort(key=lambda q: q[0])
        step = (y1 - y0) / (36 if tf == "M5" else 25); ys = []; last = -1e9
        for q in items: last = max(float(np.clip(q[0], y0, y1)), last + step); ys.append(last)
        top = y1
        for i in range(len(ys) - 1, -1, -1): ys[i] = min(ys[i], top); top = ys[i] - step
        for (px, text, col, al, vis), ty in zip(items, ys):
            ax.annotate(text, xy=(w + 1, float(np.clip(px, y0, y1))), xytext=(w + 2.5 * (w / 60), ty), fontsize=12, color=col, alpha=max(al, .6), va="center", annotation_clip=False,
                        arrowprops=dict(arrowstyle="-", color=col, lw=.6, alpha=al) if vis else None)
        jj = [d.n_at("M5", t) - 1 for t in ends]; xs = [i for i, j in enumerate(jj) if j >= start5]
        if xs: ax.plot(xs, [float(fn(jj[i])) for i in xs], color="#ff7f00", lw=2.2, zorder=4)
        ax.text(w * .4, float(np.clip(fn(n5 - 1), y0, y1)), f"場面の線({r.name})", color="#c05000", fontsize=12, va="bottom", zorder=11)
        for t, label, yy in ((ex["brk"], "抜けた足", .16), (d.end["M5"][jt], "戻って触れた足", .09), (T, "返した足", .02)):
            i = int(np.searchsorted(ends, t, "left"))
            if t >= ends[0] and i <= w:
                i = min(i, w - 1); ax.axvline(i, color="#666", lw=.7, ls=":")
                ax.text(i, y0 + yy * (y1 - y0), label, fontsize=11, color="#333", ha="right")
        ax.set_title(ja, fontsize=14, loc="left")
        step_x = max(1, w // 8); ax.set_xticks(range(0, w, step_x)); ax.set_xticklabels([str(ends[i] + JST)[5:16].replace("T", " ") for i in range(0, w, step_x)], fontsize=10)
    fig.text(.01, .995, f"{name} 実験・観測専用・入ってよいではない  {rid}  {str(T + JST)[:16].replace('T', ' ')} 日本時間  {x.side}  {o['line_class']}", fontsize=18, va="top")
    if S1 is None: head, red = "後: s5 が置けない → 見送り", True
    elif T1 is None: head, red = "後: 利確の線が無い → 見送り", True
    else: head, red = f"後(s5×t6): {picture_gate.headline(sg, E, S1, T1)}", not picture_gate.check(sg, E, S1, T1)[0]
    fig.text(.01, .979, head, fontsize=19, va="top", color="#d00000" if red else "black")
    if T0 != "": fig.text(.01, .964, f"前(s2×t2): {picture_gate.headline(sg, E, S0, T0)}", fontsize=13, va="top", color="#777")
    fig.text(.01, .952, f"K53(s5) {o['K53_s5']} / s2 は deep の内側 {o['s2_inside_deep']} / s5 は内側 {o['s5_inside_deep']} / K10 壁まで {o['K10s_wall_pips']}pips: 場面の足 {o['K10s_tf']} 1時間 {o['K10s_h1']} 4時間 {o['K10s_h4']} 日足 {o['K10s_d']} / 5分足ATR {b['atr_m5_pips']}pips", fontsize=13, va="top")
    p = Path(folder) / f"{name}.png"; p.parent.mkdir(parents=True, exist_ok=True); fig.savefig(p, dpi=72); plt.close(fig)
    Image.open(p).convert("RGB").quantize(colors=128).save(p, optimize=True)
    print(name, rid, sname, x.side, o["line_class"], o["K56_s5_t6"], o["rr_s5_t6"], p.stat().st_size, flush=True)


if __name__ == "__main__":
    folder = sys.argv[1]; P = picks()
    if sys.argv[2] == "list":
        for k, v in P.items(): print(k, *v)
    else:
        m1, c, d = A.load(); src = {n: A.source(n) for n in A.NAMES}
        for k in sys.argv[2:]: draw((m1, c, d, src), folder, k, P[k])
