"""実験。観測専用 / READY通知不可 / 売買未使用。項目の絵(場面の足+右に答え)。T より後の足は描かない。入る所・損切り・利確の線は描かない。
python -B item_pics.py DIR [--out unseen1] B001 ...      1組目(I_)。--out の後に --two でも可
python -B item_pics.py DIR --two B001 ...                2組目(J_)
python -B item_pics.py DIR --waves                        大きい波の6枚(waves/)

picture_gate(scripts/picture_gate.py、利確が2倍に足りない場面を「入る」と描かせない)について: この絵には入る値段・損切り・利確が無いので、
headline() に渡す値段が無い。代わりに no_trade_marks() で、そういう線の名前が絵に混ざったら止める。"""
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
WAVES = OUT / "waves"
NAME = dict(K07="4つの足の流れを記録", K08="上の足に逆らわない", K13="6つの足の形(ダウ)", K14="入る向きの構造が生きている", K15="入る足の流れと同じ向き",
            K17="線の条件(所有者の決まり)", K18="一番急か一番外からの線", K20="足した条件で線が消えていない", K22="斜めの線を引いて使う", K23="すぐ後ろの水平線の4条件",
            K25="狭くなる型の中では入らない", K27="抜けの3つの印", K28="抜けの確認(0.3ATRと次の足)", K38="型の名前",
            K24="線でなく帯で待つ", K29="3つの根拠がそろう", K30="根拠の数が2以上", K31="根拠A 戻り50〜61.8%", K33="根拠B 首を抜けた反転の型", K34="二つの山(底)の差",
            K36="根拠C 役割が変わった線", K40="根拠の帯の中の反転の足", K41="足の型の名前", K42="確認足(実体ATR1倍)", K43="抜けた後の戻り")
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
    hit = I.k14_break(x); hidden = None
    if hit:
        j = p.x(hit[0])
        if j < 0 or not (p.lo <= hit[1] <= p.hi): hidden = hit[0]
        else:                                                   # 印は字の箱より上に描く(隠れないように)。字は離して線でつなぐ
            j = min(j, p.n - p.a); v = -1 if sg > 0 else 1; va = "bottom" if v > 0 else "top"
            p.ax.plot(j, hit[1], "x", ms=13, mec=P.RED, mew=3, zorder=6)
            p.label("終値で割った足", (j, hit[1]), P.RED, 12, [(dx, v * dy, "center", va) for dy in (44, 70, 100) for dx in (0, -70, 70)] + P.around(sg < 0, "center"))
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
    return hidden


def no_trade_marks(fig):
    for t in fig.findobj(P.plt.Text):
        assert not t.get_text().startswith(("入る ", "入る所", "損切り ", "損切り線", "利確 ", "利確線")), t.get_text()


NO_HEAD = "。、,.))」』】%・:"


def _word(c):
    return c.isascii() and (c.isalnum() or c == ".")


def kinsoku(s, cut):
    """s[:cut] で折る時、次の行が「。」などで始まらない・英数字の語(pips・FOMC・数字)が割れない所まで cut を戻す。戻せなければそのまま。"""
    k = cut
    while k > 1 and k < len(s) and (s[k] in NO_HEAD or (_word(s[k - 1]) and _word(s[k]))): k -= 1
    fixed = k < len(s) and s[k] not in NO_HEAD and not (_word(s[k - 1]) and _word(s[k]))
    return k if fixed and s[:k].strip() else cut


def wrap(t, width):
    out = []
    while len(t) > width:
        k = t.rfind(" ", 0, width + 1); k = kinsoku(t, k if k > width * .6 else width)
        out.append(t[:k].rstrip()); t = t[k:].lstrip()
    return out + ([t] if t else [])


def panel(fig, A, items=None, top=.955):
    r = fig.canvas.get_renderer(); y = [top]; right = fig.bbox.x1 - 8

    def line(s, col="black", fs=13, step=.0182):
        t = fig.text(.615, y[0], s, color=col, fontsize=fs); cut = len(s)
        while cut > 1 and t.get_window_extent(r).x1 > right: cut -= 1; t.set_text(s[:cut])
        if cut < len(s):
            k = max(s.rfind(" ", 0, cut), s.rfind("。", 0, cut) + 1, s.rfind("(", 0, cut))
            if k > cut * .6: cut = k
            cut = kinsoku(s, cut)
            t.set_text(s[:cut].rstrip()); y[0] -= step
            line("   " + s[cut:].lstrip(), col, fs, step); return
        y[0] -= step

    for k in items or I.ITEMS:
        a, why = A[k]
        line(f"{k} {NAME[k]} : {a}", COL.get(a, "#e65100"), 15, .0185)
        line("   " + why, "#212121", 12.5, .0163)
        y[0] -= .004
    return y[0]


def after(s):
    return f"  抜けた足の {s['after']} 本後{s.get('note', '')}" if s.get("after") else ""


def one(c, s, out_dir=None):
    x, A = I.answer(c, s); R = x["R"]
    fig = plt.figure(figsize=(26, 16)); fig.canvas.draw()
    fig.text(.008, .972, f"{s['id']}  14項目{after(s)}  {P.jst(R['T'], '%Y-%m-%d %H:%M')}(日本時間)時点。試運転。入る場面とは限らない    実験。観測専用 / READY通知不可 / 売買未使用", fontsize=21)
    fig.text(.035, .93, "絵の時刻は日本時間。右の文は UTC(−9時間)。◇山1・谷2=形(K13)に使った山谷。灰の点線=ほかの候補の線。橙=すぐ後ろの水平線。○×は記録で止めない。勝ち負けは見ていない", fontsize=13)
    hidden = chart(fig, x)
    if hidden: A = dict(A, K14=(A["K14"][0], A["K14"][1] + f"。終値で割った最初の足 {hidden} UTC(絵の窓の外)"))
    bottom = panel(fig, A); no_trade_marks(fig)
    folder = OUT / out_dir if out_dir else OUT
    folder.mkdir(parents=True, exist_ok=True); out = folder / f"I_{s['id']}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(s["id"], out.stat().st_size, "文の下端", round(bottom, 3), flush=True)


def mark_time(p, t, px, text, color, up, marker="o", size=13):
    """時刻 t の足に印。まだ閉じていない足なら次の場所、枠より左なら描かない。-> 描いたか"""
    j = p.x(t)
    if j < 0 or not (p.lo <= px <= p.hi): return False
    j = min(j, p.n - p.a)
    p.ax.plot(j, px, marker, ms=size, mfc="none", mec=color, mew=2.4)
    ha = "right" if j > .82 * (p.n - p.a) else "center"
    p.label(text, (j, px), color, 12, [(0, 14 if up else -14, ha, "bottom" if up else "top")] + P.around(up, ha))
    return True


MARK = "①②③④"


def numbered(p, d, marks):
    """4つの足の印。近い足が重なるので番号にし、上下・左右に散らして引き出し線でつなぐ。凡例は左上か左下。marks = [(名前, 時刻, 番号, 上か)]"""
    _, h, l, c = d.arr["M5"]; seen = []
    for word, t, k, up in marks:
        i = int(np.searchsorted(d.end["M5"], np.datetime64(t, "ns"))); j = p.x(t)
        seen.append(f"{MARK[k]}{word} {P.jst(t, '%H:%M')}")
        if j < 0 or not (p.lo <= c[i] <= p.hi): seen[-1] += "(枠の外)"; continue
        j = min(j, p.n - p.a); above = (k % 2 == 0) == up; y = float(h[i] if above else l[i])
        p.ax.annotate(MARK[k], (j, y), xytext=((-30, -14, 14, 30)[k], (34 if above else -34) * (1 if k < 2 else 1.9)), textcoords="offset points",
                      ha="center", va="center", fontsize=19, color="black", zorder=8, arrowprops=dict(arrowstyle="-", color="black", lw=1),
                      bbox=dict(boxstyle="circle,pad=0.05", fc="white", ec="none", alpha=.9))
    p.ax.text(.005, .995, "  ".join(seen), transform=p.ax.transAxes, ha="left", va="top", fontsize=13, zorder=9, bbox=dict(fc="white", ec="#999999", alpha=.95))


def chart2(fig, x):
    d, R, tf, sg = x["d"], x["R"], x["tf"], x["sg"]; T = np.datetime64(R["T"], "ns"); n = d.n_at(tf, T)
    e, kind = I.scene_line(x); A = I.scene_atr(x)
    nk = I._neck(x); opp = nk["name"] == "なし" and I._neck(x, True)["name"] != "なし"
    if opp: nk = I._neck(x, True)
    need = [n - 90] + ([int(e["ln"][0]) - 4] if e is not None else [])
    if nk["name"] != "なし": need.append(int(np.searchsorted(d.end[tf], np.datetime64(nk["a_t"], "ns"))) - 6)
    p = P.Panel(fig, [.035, .385, .565, .52], d, tf, T, max(min(need), n - 300)); P.swings(p, T)
    h_, l_ = d.arr[tf][1], d.arr[tf][2]
    if e is not None:
        ln = e["ln"]; col = P.PUR if sg > 0 else P.BLUE; xs = np.arange(max(int(ln[0]), p.a), p.n + 1); y = v6h.at(ln, xs)
        p.ax.plot(xs - p.a, y, color=col, lw=2.4); p.ax.fill_between(xs - p.a, y - .25 * A, y + .25 * A, color=col, alpha=.14, lw=0)
        j = max(int(ln[0]), p.a) + (p.n - max(int(ln[0]), p.a)) // 3
        p.label("場面の線と帯±0.25ATR(K24)", (j - p.a, float(v6h.at(ln, j))), col, 13, [(0, 16, "center", "bottom")] + P.around(True, "center"))
        if x.get("marks") is not None:                          # D46: 抜けた足・確かめた足・戻った足・返した足
            numbered(p, d, x["marks"])
        else:
            if e["brk_t"] and e["state"] != "抜けていない":
                t = e.get("dec_t") or e["brk_t"]; i = int(np.searchsorted(d.end["M5"], np.datetime64(t, "ns")))
                mark_time(p, t, float(d.arr["M5"][3][i]), "抜けた足(K43)", "black", sg > 0, "s")
            if e["back_t"]:
                i = int(np.searchsorted(d.end["M5"], np.datetime64(e["back_t"], "ns")))
                mark_time(p, e["back_t"], float(d.arr["M5"][3][i]), "返した足(K43)", "black", sg < 0, "D")
    if nk["name"] != "なし":
        g = "#2e7d32"; x0 = max(p.x(nk["a_t"]), 0)
        p.hline(nk["neck_px"], "", g, 1.8, "-.", x0=x0)
        p.label(f"首(K33){'・逆の型' if opp else ''}", (x0, nk["neck_px"]), g, 12, [(-6, 0, "right", "center"), (0, 8, "left", "bottom"), (0, -8, "left", "top")])
        up = nk["name"].startswith(("二つの山", "三尊"))
        for k, (t, px) in enumerate(((nk["a_t"], nk["a_px"]), (nk["b_t"], nk["b_px"]))):
            mark_time(p, t, px, f"{'山' if up else '底'}{k + 1}", g, up, "D", 10)
    q = I._role(x)[0]
    if q is not None:
        if p.hline(q["px"], "", ORG, 2.0): p.label("役割が変わった線(K36)", (3, q["px"]), ORG, 12, [(0, 4, "left", "bottom"), (0, -4, "left", "top")])
    m = I.k40_star(x)                                          # D47: ☆ は表の K40 と同じ足。○でない時は描かない
    if m is not None: mark_time(p, m["t"], m["tip"], f"反転の足{m['tf']}(K40)", "#ad1457", sg < 0, "*", 16)
    p.ax.plot(p.n - p.a, R["close_px"], "<", ms=11, color="black")
    p.ax.set_title(f"{P.TFJ[tf]}(場面の足)  入る向き={'買い' if sg > 0 else '売り'}  型={R['pattern'][tf]['name']}  今の終値 {R['close_px']:.3f}", fontsize=16, loc="left")
    P.place(fig, p)


def wave_panel(fig, x, rect=(.035, .045, .565, .27), role=True):
    """4時間足の波と戻りの帯(K31)。役割の線の3つの足(K36)もここに。"""
    d, R, sg = x["d"], x["R"], x["sg"]; T = np.datetime64(R["T"], "ns"); n = d.n_at("H4", T); w = R["wave"]["H4"]
    q = I._role(x)[0] if role else None
    need = [n - 90]
    if w["ok"]: need.append(int(np.searchsorted(d.end["H4"], np.datetime64(w["start_t"], "ns"))) - 4)
    if q is not None: need.append(int(np.searchsorted(d.end["H4"], np.datetime64(q["role_marks"][-2:][0], "ns"))) - 6)
    p = P.Panel(fig, list(rect), d, "H4", T, max(min(need), n - 420))
    wa = I.wave_a(x); vb = I.void_at(x, w, "H4"); va = I.void_at(x, wa, "H4")
    if w["ok"]:
        x0, x1 = max(p.x(w["start_t"]), 0), p.x(w["end_t"])
        p.ax.plot([x0, x1], [w["start_px"], w["end_px"]], color=P.BRN, lw=1.6)                        # B は実線
        if vb is None: p.ax.fill_between([x1, p.n - p.a + 4], w["band_lo_px"], w["band_hi_px"], color="#fbc02d", alpha=.35, lw=0)
        p.mark(w["end_t"], w["end_px"], f"端 {w['end_px']:.3f}", P.BRN, w["dir"] > 0, "D", 9)
        if p.lo <= w["start_px"] <= p.hi: p.mark(w["start_t"], w["start_px"], f"B始点 {w['start_px']:.3f}{'(始点は探した範囲の端)' if w.get('edge') else ''}", P.BRN, w["dir"] < 0, "D", 9)
        mid = (w["band_lo_px"] + w["band_hi_px"]) / 2
        if vb is None and p.lo <= mid <= p.hi: p.label("Bの帯50〜61.8%(K31)", (p.n - p.a, mid), "#8d6e00", 12, [(0, 0, "right", "center"), (-120, 0, "right", "center")])
        if not wa["same"]:
            xa = max(p.x(wa["start_t"]), 0)
            p.ax.plot([xa, x1], [wa["start_px"], wa["end_px"]], color="#00838f", lw=2, ls=":")           # A は点線
            if va is None: p.ax.fill_between([x1, p.n - p.a + 4], wa["band_lo_px"], wa["band_hi_px"], color="#00838f", alpha=.25, lw=0)
            if p.lo <= wa["start_px"] <= p.hi: p.mark(wa["start_t"], wa["start_px"], f"A始点 {wa['start_px']:.3f}", "#00838f", w["dir"] < 0, "D", 9)
            mid = (wa["band_lo_px"] + wa["band_hi_px"]) / 2
            if va is None and p.lo <= mid <= p.hi: p.label("Aの帯", (p.n - p.a, mid), "#00838f", 12, [(0, 16, "right", "bottom"), (-120, 16, "right", "bottom")])
    if q is not None and p.hline(q["px"], "", ORG, 1.6):
        M = [(t, "止") for t in q["role_marks"][-2:]] + [(q["role_brk_t"], "抜")] + ([(q["conf_t"], "返")] if q["conf_t"] else [])
        for k, (t, word) in enumerate(M):                      # 近い足が重なるので、字は左へ順にずらす
            j = p.x(t)
            if j < 0: continue
            j = min(j, p.n - p.a); p.ax.plot(j, q["px"], "o", ms=11, mfc="none", mec=ORG, mew=2.4)
            p.label(word, (j, q["px"]), ORG, 13, [(-26 * (len(M) - k) - x0, dy, "center", va) for dy, va in ((-30, "top"), (30, "bottom")) for x0 in (40, 80)])
    p.ax.set_title(f"4時間足  波({ARROW.get(w['dir'], '無し')})  B=流れ全部(灰の実線・薄橙の帯){' / A=B と同じ' if wa['same'] else ' / A=最後の一区切り(青の点線・薄緑の帯)'}" + ("" if vb is None and va is None else "。失効: " + "・".join(k for k, v in (("B", vb), ("A", va)) if v is not None) + "(帯は描かない)") + (("。" if vb is None and va is None else "\n")) + ("橙=役割が変わった線(止=止めた足・抜=抜けた足・返=戻って返した足)" if role else "橙の線は描かない"), fontsize=14, loc="left")
    P.place(fig, p)


ARROW = {1: "上", -1: "下", 0: "様子見"}


def role_zoom(fig, x, rect=(.635, .04, .355, .175)):
    """K36 が ○ の時だけ。4時間足では印が重なるので、止めた足・抜けた足・返した足の周りを細かい足で出す。"""
    if I.k36(x)[0] != I.OK: return
    d = x["d"]; q = I._role(x)[0]; T = np.datetime64(x["R"]["T"], "ns")
    M = [(t, "止") for t in q["role_marks"][-2:]] + [(q["role_brk_t"], "抜"), (q["conf_t"], "返")]
    t0, t1 = np.datetime64(M[0][0], "ns"), np.datetime64(M[-1][0], "ns")
    tf = "M5" if d.n_at("M5", t1) - d.n_at("M5", t0) <= 200 else "M15"
    end = d.end[tf]; n = d.n_at(tf, T); z = min(n, d.n_at(tf, t1) + 24)
    p = P.Panel(fig, list(rect), d, tf, end[z - 1], d.n_at(tf, t0) - 24)
    p.hline(q["px"], "", ORG, 1.4)
    for k, (t, word) in enumerate(M):
        j = p.x(t); _, h, l, _ = d.arr[tf]; up = k % 2 == 0
        y = float(h[p.a + j] if up else l[p.a + j]); p.ax.plot(j, q["px"], "o", ms=9, mfc="none", mec=ORG, mew=2)
        p.ax.annotate(f"{word} {P.jst(t, '%m/%d %H:%M')}", (j, q["px"]), xytext=(0, (22, -30, 40, -48)[k]), textcoords="offset points",
                      ha="center", color=ORG, fontsize=11, arrowprops=dict(arrowstyle="-", color=ORG, lw=.8))
    p.ax.set_title(f"K36 の拡大({'5' if tf == 'M5' else '15'}分足): 役割が変わった線 {q['px']:.3f}", fontsize=12, loc="left")


def two(c, s, out_dir=None):
    x, A = I.answer(c, s); R = x["R"]; x["marks"] = s.get("marks")
    fig = plt.figure(figsize=(26, 16)); fig.canvas.draw()
    if s.get("title"):
        fig.text(.008, .972, f"{s['id']}  {s['title']}  {P.jst(R['T'], '%Y-%m-%d %H:%M')}(日本時間)  試運転    実験。観測専用 / READY通知不可 / 売買未使用", fontsize=19)
        fig.text(.035, .935, "時刻は日本時間(右の文は UTC)。線は場面の時刻の線を固定(K24・K40・K43 はこの線)。K29〜K36 の型はこの時刻の読み直し。勝ち負けは見ていない", fontsize=13)
    else:
        fig.text(.008, .972, f"{s['id']}  2組目11項目{after(s)}  {P.jst(R['T'], '%Y-%m-%d %H:%M')}(日本時間)時点。試運転。入る場面とは限らない    実験。観測専用 / READY通知不可 / 売買未使用", fontsize=21)
        fig.text(.035, .935, "絵の時刻は日本時間。右の文は UTC(−9時間)。○×は記録で止めない。勝ち負けは見ていない", fontsize=13)
    chart2(fig, x); wave_panel(fig, x)
    g = I.axes(x)
    fig.text(.615, .95, "根拠: " + "  ".join(f"{I.AXIS_NAMES[k]}={v}" for k, v in g.items()), fontsize=13)
    bottom = panel(fig, A, I.ITEMS2, .92)
    a, t = I.k31_a(x)
    fig.text(.615, bottom - .012, f"K31_A(別の記録。答えは上の B) : {a}   K30_A={I.k30_a(x)}  K29_A={I.k29_a(x)}", fontsize=14, color="#00838f", va="top")
    for k, line in enumerate(wrap(t, 75)):
        fig.text(.627, bottom - .033 - .015 * k, line, fontsize=11.5, va="top")
    bottom -= .08; role_zoom(fig, x); no_trade_marks(fig)
    folder = OUT / out_dir if out_dir else OUT
    folder.mkdir(parents=True, exist_ok=True); out = folder / f"J_{s['id']}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(s["id"], out.stat().st_size, "文の下端", round(bottom, 3), flush=True)


def waves(c):
    """所有者が ○ を付けた波 1〜5(M169)と M167 の時刻を、新しい読みで1枚ずつ。"""
    V = I.pd.read_csv(HERE.parents[0] / "triple2_draft/round2/waves.csv").iloc[:5]
    cases = [(f"W{i + 1}", str(r.decision_close_utc).replace(" ", "T"), f"所有者が ○ を付けた波 {i + 1} 番(M169): {r.start} → {r.end}") for i, r in V.iterrows()]
    cases.append(("M167", "2023-05-03T16:55", "M167 の絵: B = 129.64→137.77(A = 133.02→137.77)"))
    d = I.read.prep(c)
    for nm, t, want in cases:
        T = np.datetime64(t, "ns"); R = I.read.read(c, T); w = R["wave"]["H4"]; x = dict(d=d, R=R, sg=w["dir"], tf="M15")
        a = I.wave_a(x); fig = plt.figure(figsize=(20, 10)); fig.canvas.draw()
        fig.text(.008, .965, f"{nm}  {P.jst(R['T'], '%Y-%m-%d %H:%M')}(日本時間)時点の 4時間足の波。実験。観測専用 / READY通知不可 / 売買未使用", fontsize=17)
        fig.text(.035, .928, want, fontsize=14)
        old = R["wave_old"]
        fig.text(.035, .898, f"新しい読み B: {w['start_px']:.3f}({w['start_t']})→{w['end_px']:.3f}({w['end_t']}) 深さ{100 * w['depth']:.0f}%   "
                 f"A: {a['start_px']:.3f}→{a['end_px']:.3f}{'(B と同じ)' if a['same'] else ''}   前の読み: {old.get('start_px', 0):.3f}→{old.get('end_px', 0):.3f}   "
                 f"大きい流れと{'逆' if R['wave_vs_flow'] else '同じ'}(時刻は UTC)", fontsize=12.5)
        wave_panel(fig, x, rect=(.045, .06, .93, .79), role=False); no_trade_marks(fig)
        out = WAVES / f"{nm}.png"; WAVES.mkdir(parents=True, exist_ok=True); fig.savefig(out, dpi=75); plt.close(fig)
        dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(nm, out.stat().st_size, flush=True)


if __name__ == "__main__":
    m1, c = I.test_read.load(sys.argv[1]); S = {s["id"]: s for s in I.scenes()}
    ids = sys.argv[2:]; out_dir = None
    if ids[0] == "--waves": waves(c); ids = []
    if ids and ids[0] == "--out": out_dir, ids = ids[1], ids[2:]
    draw = one
    if ids and ids[0] == "--two": draw, ids = two, ids[1:]
    for bid in ids: draw(c, S[bid], out_dir)
