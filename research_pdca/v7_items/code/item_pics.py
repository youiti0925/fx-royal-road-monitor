"""実験。観測専用 / READY通知不可 / 売買未使用。14項目の絵(場面の足1枚+右に答え)。T より後の足は描かない。入る・損切り・利確は描かない。
python -B item_pics.py DIR [--out unseen1] B001 ..."""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


I = _load("v7items", HERE / "code/items.py")
P = _load("v7pics", HERE.parent / "v7_reading/code/pics.py")
read, np, pd, v6h, plt, dr = I.read, I.np, I.pd, I.v6h, P.plt, P.dr
from PIL import Image                                        # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_items"
NAME = dict(K07="4つの足の流れを記録", K08="上の足に逆らわない", K13="6つの足の形(ダウ)", K14="入る向きの構造が生きている", K15="入る足の流れと同じ向き",
            K17="線の条件(所有者の決まり)", K18="一番急か一番外からの線", K20="足した条件で線が消えていない", K22="斜めの線を引いて使う", K23="すぐ後ろの水平線の4条件",
            K25="狭くなる型の中では入らない", K27="抜けの3つの印", K28="抜けの確認(0.3ATRと次の足)", K38="型の名前")
ORG = "#ef6c00"
COL = {"○": "#1b8a5a", "×": "#c62828"}


def chart(fig, x):
    d, R, tf, sg = x["d"], x["R"], x["tf"], x["sg"]; T = np.datetime64(R["T"], "ns"); n = d.n_at(tf, T)
    e, kind = I.scene_line(x)
    swing = [I.confirmed(d, tf, up, n)[-2:] for up in (True, False)]
    S = R["slant"][tf]; pats = [q for k in ("upper", "lower") for q in S[k] if q["pat"]]
    lines = pats + ([e] if e is not None and not e["pat"] else [])
    need = [n - 90] + [int(q["ln"][0]) - 4 for q in lines] + [q[0] - 4 for q in swing if q]
    p = P.Panel(fig, [.035, .06, .565, .84], d, tf, T, max(min(need), n - 300))
    P.swings(p, T)
    for q in lines:                                            # 場面の線は太い実線、もう一方は細い破線
        ln = q["ln"]; up = any(q is y for y in S["upper"]); col = P.PUR if up else P.BLUE; main = q is e
        xs = np.arange(max(int(ln[0]), p.a), p.n + 1)
        p.ax.plot(xs - p.a, v6h.at(ln, xs), color=col, lw=3 if main else 1.4, ls="-" if main else (0, (6, 3)))
        for j, mk in [(ln[0], "o"), (ln[2], "o")] + [(j, "s") for j in ln[4]]:
            if j >= p.a: p.ax.plot(j - p.a, d.arr[tf][1 if up else 2][j], mk, ms=11 if mk == "o" else 8, mfc="none", mec=col, mew=2)
        if main:
            j = max(int(ln[0]), p.a) + (p.n - max(int(ln[0]), p.a)) // 3
            tries = [(0, 14 if up else -14, "center", "bottom" if up else "top")] + P.around(up, "center")
            if p.n - int(ln[0]) < .4 * (p.n - p.a):             # 短い線は、始点の左に書く(足と重ならないように)
                j = int(ln[0]); tries = [(-16, 0, "right", "center"), (-16, 18, "right", "bottom")] + tries
            p.label(f"場面の線({kind})", (j - p.a, float(v6h.at(ln, j))), col, 14, tries)
    w = I._window(x)                                           # K18: 同じ窓で引けるほかの候補を薄く描く
    if w:
        o_, h_, l_, _ = d.arr[tf]; hi = sg > 0
        for q in w[3]:
            if (q["a"], q["b"]) == (int(e["ln"][0]), int(e["ln"][2])): continue
            xs = np.arange(max(q["a"], p.a), p.n + 1); base = (h_ if hi else l_)[q["a"]]
            p.ax.plot(xs - p.a, base + q["slope"] * (xs - q["a"]), color="#9e9e9e", lw=.9, ls=":", zorder=1)
    for up, idx, word in ((True, swing[0], "山"), (False, swing[1], "谷")):   # K13 で使った山谷
        for k, j in enumerate(idx):
            if j >= p.a:
                px = float(d.arr[tf][1 if up else 2][j])
                p.mark(str(d.end[tf][j])[:16], px, f"{word}{k + 1}", "#455a64", up, "D", 9)
    lv = I._level(x)
    if lv:
        if not p.hline(lv["px"], "", ORG, 2.2): p.ax.text(0, p.lo if lv["px"] < p.lo else p.hi, f"後ろの水平線 {lv['px']:.3f} は枠の外", color=ORG, fontsize=13, va="bottom" if lv["px"] < p.lo else "top")
        else: p.label("水平線(K23)", (3, lv["px"]), ORG, 13, [(0, 3, "left", "bottom"), (0, -3, "left", "top"), (90, 3, "left", "bottom"), (90, -3, "left", "top")] + P.around(sg < 0, "left"))
    q = R["pull_low" if sg > 0 else "rally_high"]
    if q["found"] and p.lo <= q["px"] <= p.hi:
        p.mark(q["t"], q["px"], f"{'押し安値' if sg > 0 else '戻り高値'}(K14)", P.RED, sg < 0, "o", 15)
    nk = R["neck"][tf]["bottoms" if sg > 0 else "tops"]
    if nk["name"] != "なし" and p.lo <= nk["neck_px"] <= p.hi:
        p.hline(nk["neck_px"], "", "#2e7d32", 1.4, "-.", x0=max(p.x(nk["a_t"]), 0))
        p.label("首", (max(p.x(nk["a_t"]), 0), nk["neck_px"]), "#2e7d32", 12, [(-30, 0, "right", "center"), (0, 8, "left", "bottom")] + P.around(True, "left"))
    now = R["close_px"]; nx = p.n - p.a; p.ax.plot(nx, now, "<", ms=11, color="black"); note = "今の終値"
    if e is not None and e["brk_t"] and e["state"] != "抜けていない":
        t = e["brk_t"]; j = d.n_at(tf, np.datetime64(t, "ns") - np.timedelta64(5, "m"))
        if p.a <= j < p.n: p.mark(str(d.end[tf][j])[:16], float(d.arr[tf][3][j]), "抜けた足", "black", sg > 0, "s", 15); note = ""
        elif j >= p.n: note = "今の終値(抜けた足は未確定)"
    if note: p.label(note, (nx, now), "black", 12, [(0, -80 if sg < 0 else 80, "right", "top" if sg < 0 else "bottom")] + P.around(sg > 0, "right"))
    p.ax.set_title(f"{P.TFJ[tf]}(場面の足)  入る向き={'買い' if sg > 0 else '売り'}  型={R['pattern'][tf]['name']}  今の終値 {now:.3f}", fontsize=17, loc="left")
    P.place(fig, p)


def panel(fig, A):
    r = fig.canvas.get_renderer(); y = [.955]; right = fig.bbox.x1 - 8

    def line(s, col="black", fs=13, step=.0182):
        t = fig.text(.615, y[0], s, color=col, fontsize=fs); cut = len(s)
        while cut > 1 and t.get_window_extent(r).x1 > right: cut -= 1; t.set_text(s[:cut])
        if cut < len(s):
            k = max(s.rfind(" ", 0, cut), s.rfind("。", 0, cut) + 1, s.rfind("(", 0, cut))
            if k > cut * .6: cut = k
            t.set_text(s[:cut].rstrip()); y[0] -= step
            line("   " + s[cut:].lstrip(), col, fs, step); return
        y[0] -= step

    for k in I.ITEMS:
        a, why = A[k]
        line(f"{k} {NAME[k]} : {a}", COL.get(a, "#e65100"), 15, .0185)
        line("   " + why, "#212121", 12.5, .0163)
        y[0] -= .004
    return y[0]


def one(c, s, out_dir=None):
    x, A = I.answer(c, s); R = x["R"]
    fig = plt.figure(figsize=(26, 16)); fig.canvas.draw()
    fig.text(.008, .972, f"{s['id']}  14項目  {P.jst(R['T'], '%Y-%m-%d %H:%M')}(日本時間)時点。試運転。入る場面とは限らない    実験。観測専用 / READY通知不可 / 売買未使用", fontsize=21)
    fig.text(.035, .93, "絵の時刻は日本時間。右の文は UTC(−9時間)。◇山1・谷2=形(K13)に使った山谷。灰の点線=ほかの候補の線。橙=すぐ後ろの水平線。○×は記録で止めない。勝ち負けは見ていない", fontsize=13)
    chart(fig, x); bottom = panel(fig, A)
    folder = OUT / out_dir if out_dir else OUT
    folder.mkdir(parents=True, exist_ok=True); out = folder / f"I_{s['id']}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(s["id"], out.stat().st_size, "文の下端", round(bottom, 3), flush=True)


if __name__ == "__main__":
    m1, c = I.test_read.load(sys.argv[1]); S = {s["id"]: s for s in I.scenes()}
    ids = sys.argv[2:]; out_dir = None
    if ids[0] == "--out": out_dir, ids = ids[1], ids[2:]
    for bid in ids: one(c, S[bid], out_dir)
