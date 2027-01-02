"""実験。観測専用 / READY通知不可 / 売買未使用。4組目の絵。場面の時刻より後の足は描かない。checks.py all から呼ぶ。

picture_gate(scripts/picture_gate.py。利確が2倍に足りない場面を「入る」と描かせない)について: この絵には入る値段・損切りの値段・利確が無いので、
headline() に渡す値段が無い。代わりに no_trade_marks() で、そういう線の名前が絵に混ざったら止める。"""
import os
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
P_ = HERE.parent


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


C = sys.modules.get("__main__") if hasattr(sys.modules.get("__main__"), "assemble") else _load("v7checks", HERE / "code/checks.py")
V = _load("v7pics_reading", P_ / "v7_reading/code/pics.py")
read, np, pd, plt, dr = C.read, C.np, C.pd, V.plt, V.dr
from PIL import Image                                        # noqa: E402
OUT = HERE.parents[1] / "docs/research/v7_checks"
IDS = ("B001", "B003", "B007", "B009", "B011", "B012")
COL = {"○": "#1b8a5a", "×": "#c62828", "分からない": "#e65100", "まだ": "#6a1b9a"}
MA20, MA75, BBC, ORG, PUR = "#1565c0", "#8e24aa", "#90a4ae", "#ef6c00", "#6d4c41"
WAVE = "#ad1457"
ABAND = "#4fc3f7"
LINE = "#2e7d32"


def overlay(p, I):
    """平均線(20・75)とボリンジャー±2σ。"""
    xs = np.arange(p.n - p.a)
    for key, col, lw, ls in (("s20", MA20, 1.4, "-"), ("s75", MA75, 1.4, "-"), ("up", BBC, 1.0, "--"), ("dn", BBC, 1.0, "--")):
        v = I[key].values[-(p.n - p.a):]
        p.ax.plot(xs, v, color=col, lw=lw, ls=ls, zorder=1)


def lines_for(f, reach_text):
    """絵に描く上の足の線: 戻りの先に一番近い4時間足と日足の線。届いたと書いた線は橙の太線。"""
    out = []
    if f["extreme"] is None: return out
    for name, L in (("4時間足の線", f["h4_lines"]), ("日足の線", f["d_lines"])):
        if not L: continue
        px = min(L, key=lambda v: (abs(v - f["extreme"]), v))
        hit = f"{name} {px:.3f}(" in reach_text.split("届いた物:")[-1]
        for v in L:                                            # 届いた線が一番近い線でない時(手前の線は抜けている)
            if f"{name} {v:.3f}(戻りの先から" in reach_text: px, hit = v, True
        out.append((name, px, hit, abs(px - f["extreme"]) * 100))
    return out


def level(p, px, text, color, lw, ls, up, outside):
    """枠の中なら線と名前。外なら outside に足す(後でまとめて1か所に書く)。"""
    if not p.hline(px, "", color, lw, ls):
        outside.setdefault(px < p.lo, []).append((text, color)); return
    a, b = ("bottom", "top") if up else ("top", "bottom")
    s = 1 if up else -1
    tries = [(dx, k * s * dy, "left", a if k > 0 else b) for dy in (4, 14, 26, 40) for k in (1, -1) for dx in range(0, 760, 40)]
    p.label(text, (3, px), color, 13, tries)
    p.movable[-1][0].is_level = True


def wave_of(f, tf):
    return f["wave"] if tf == "H4" else f["dwave"]["wave"] if tf == "D" else None


def draw_wave(p, tf, w, sg, void):
    """その足の波(始点→端)と戻りの帯。失効していれば帯は塗らず、線だけ引いて失効と書く。"""
    lo, hi = w["band_lo_px"], w["band_hi_px"]
    a, b = p.x(w["start_t"].replace(" ", "T")), p.x(w["end_t"].replace(" ", "T"))
    p.ax.plot([a, b], [w["start_px"], w["end_px"]], color=WAVE, lw=2.6, marker="o", ms=9, mfc="white", mew=2.4, zorder=4)
    word = f"{C.TFJ[tf]}の波 {w['start_px']:.3f}→{w['end_px']:.3f}({'上げ' if w['dir'] > 0 else '下げ'}{'。入る向きと逆' if w['dir'] != sg else ''}) 端の後の戻り{100 * w['depth']:.0f}%"
    if void is not None:
        word += f"。失効(終値で{100 * void:.0f}%)"
        for y in (lo, hi):
            if p.lo <= y <= p.hi: p.ax.plot([b, p.n - p.a], [y, y], color="#9e9e9e", lw=1, ls="--")
    elif hi >= p.lo and lo <= p.hi:
        p.ax.axhspan(max(lo, p.lo), min(hi, p.hi), color="#ffd54f", alpha=.28)
    word += f"\n50〜61.8%の帯 {lo:.3f}〜{hi:.3f}" + ("(失効したので帯は無い)" if void is not None else "")
    p.ax.annotate(word, (.012, .97), xycoords="axes fraction", ha="left", va="top", color=WAVE, fontsize=13, bbox=dict(fc="white", ec="none", alpha=.88, pad=1))


HARD = (ORG, "#616161", WAVE, LINE, "#9e9e9e")                     # 字がまたいではいけない線


def shapes(p):
    """絵の中の、字を避ける物(画面の点の場所): 大事な線の点、ほかの線の点、足の四角。"""
    from matplotlib.colors import to_hex
    hard, soft = [], []
    for ln in p.ax.lines:
        xy = p.ax.transData.transform(np.column_stack(ln.get_data(orig=False)).astype(float))
        if len(xy) > 1 and ln.get_linestyle() != "None":
            xy = np.vstack([a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 3)))[:, None] for a, b in zip(xy[:-1], xy[1:])])
        mark = ln.get_marker() not in ("None", "", None)
        if mark:                                              # 丸や四角の大きさの分も避ける
            r = ln.get_markersize() * p.ax.figure.dpi / 72 / 2
            xy = np.vstack([xy + (dx, dy) for dx in (-r, 0, r) for dy in (-r, 0, r)])
        (hard if to_hex(ln.get_color()) in HARD or mark else soft).append(xy)
    o, h, l, c = (x[p.a:p.n] for x in p.d.arr[p.tf]); xs = np.arange(len(h))
    lo, hi = p.ax.transData.transform(np.column_stack([xs, l])), p.ax.transData.transform(np.column_stack([xs, h]))
    return hard, np.vstack(soft) if soft else np.empty((0, 2)), (lo[:, 0], lo[:, 1], hi[:, 1])


def area(b, u):
    return max(0, min(b.x1, u.x1) - max(b.x0, u.x0)) * max(0, min(b.y1, u.y1) - max(b.y0, u.y0))


def crossed(b, hard):
    return sum(bool(((xy[:, 0] > b.x0) & (xy[:, 0] < b.x1) & (xy[:, 1] > b.y0) & (xy[:, 1] < b.y1)).any()) for xy in hard)


def leader(b, a):
    """字の箱 b から指す点 a への引き出し線の点(箱の中は除く)。"""
    c = np.array([(b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2])
    xy = c + (a - c) * np.linspace(0, 1, 200)[:, None]
    return xy[~((xy[:, 0] >= b.x0) & (xy[:, 0] <= b.x1) & (xy[:, 1] >= b.y0) & (xy[:, 1] <= b.y1))]


def place_clear(fig, p):
    """動かせる字を、他の字・大事な線・足と重ならない場所に置く。-> 残った重なりの数。"""
    r = fig.canvas.get_renderer(); box = p.ax.get_window_extent(r); hard, soft, (cx, cl, ch) = shapes(p)
    moving = {id(t) for t, _ in p.movable}
    fixed = [t for t in p.ax.texts if id(t) not in moving and t.get_text()]
    for t in fixed:                                           # まだ描いていない字は箱の場所が古いので合わせる
        t.update_positions(r) if hasattr(t, "update_positions") else None
        if t.get_bbox_patch() is not None: t.update_bbox_position_size(r)
    used = [(t.get_bbox_patch() or t).get_window_extent(r) for t in fixed]
    lead = []                                                 # 置いた引き出し線

    def put(t, c):
        t.set_position(c[:2]); t.set_ha(c[2]); t.set_va(c[3]); t.update_positions(r); t.update_bbox_position_size(r)
        return t.get_bbox_patch().get_window_extent(r)

    for t, tries in p.movable:
        best = None; point = p.ax.transData.transform(np.asarray(t.xy, float))
        lines = lambda b, c: (leader(b, point) if not getattr(t, "is_level", False) and (abs(c[1]) > 30 or abs(c[0]) > 30) else None)
        for c in tries:
            b = put(t, c)
            out = max(0, box.x0 - b.x0) + max(0, b.x1 - box.x1) + max(0, box.y0 - b.y0) + max(0, b.y1 - box.y1)
            near = (cx > b.x0) & (cx < b.x1)
            candle = float(np.clip(np.minimum(ch[near], b.y1) - np.maximum(cl[near], b.y0), 0, None).sum())
            dots = int(((soft[:, 0] > b.x0) & (soft[:, 0] < b.x1) & (soft[:, 1] > b.y0) & (soft[:, 1] < b.y1)).sum())
            cost = 1e6 * out + 100 * sum(area(b, u) for u in used) + 3000 * crossed(b, hard) + 8 * candle + dots + 6 * abs(c[1]) + (.05 if getattr(t, "is_level", False) else 2.5) * abs(c[0])
            seg = lines(b, c)
            cost += 3000 * (crossed(b, lead) + (0 if seg is None else sum(crossed(u, [seg]) for u in used)))
            if best is None or cost < best[0]: best = (cost, c)
        used.append(put(t, best[1]))
        seg = lines(used[-1], best[1])
        if seg is not None: lead.append(seg)
        t.arrow_patch.set_visible(not getattr(t, "is_level", False) and (abs(best[1][1]) > 30 or abs(best[1][0]) > 30))
    bad = sum(area(a, b) > 4 for i, a in enumerate(used) for b in used[i + 1:])
    return bad + sum(crossed(b, hard) > 0 for b in used) + sum(crossed(b, lead) for b in used)


def chart(fig, rect, d, tf, T, f, reach_text, want, title):
    n = d.n_at(tf, T)
    w = wave_of(f, tf)
    if w is not None and w["dir"] != 0 and w["ok"]:                   # 波の始点が見える所まで足を出す
        want = max(want, n - int(np.searchsorted(d.end[tf], np.datetime64(w["start_t"].replace(" ", "T"), "ns"), "left")) + 8)
    want = min(want, n)
    p = V.Panel(fig, rect, d, tf, T, n - want)
    I = C.M.indicators(C.bars(d, tf, T))
    overlay(p, I)
    if tf in ("H4", "D"):
        if w["dir"] != 0 and w["ok"]:
            void = f["dwave"]["void"] if tf == "D" else f["h4_void"]
            p.lo, p.hi = min(p.lo, w["start_px"] - .5), p.hi + .30 * (p.hi - p.lo)          # 左上の波の説明の場所を空ける
            p.ax.set_ylim(p.lo, p.hi)
            draw_wave(p, tf, w, f["sg"], void)
        else:
            title += "  波は読めない(流れが様子見、または波の形にならない)"
    band = f.get("a_band")                                    # A と B が違う時だけ A の帯(水色)
    if band is not None and tf != "D":
        lo, hi = max(band["lo"], p.lo), min(band["hi"], p.hi)
        word = f"A の帯 {band['lo']:.3f}〜{band['hi']:.3f}"
        if hi > lo:
            p.ax.axhspan(lo, hi, color=ABAND, alpha=.25, zorder=0)
            p.label(word, (3, hi), "#01579b", 13, [(dx, dy, "left", "bottom" if dy > 0 else "top") for dy in (4, -4, 18, -18) for dx in range(0, 760, 40)])
            p.movable[-1][0].is_level = True
        else:
            title += f"  {word}は枠の外"
    L = lines_for(f, reach_text); outside = {}
    span = p.hi - p.lo                                        # 下の隅の文(枠の外・緑の線)の場所を空ける
    below = sum(px < p.lo for _, px, _, _ in L) + (1 if tf not in ("H4", "D") and f["line"] is not None else 0)
    # 場面の絵は下の緑の線の文の分も空ける
    p.lo -= (.085 if tf == "D" else .075) * span * (max(below, .6) + (0 if tf in ("H4", "D") else .5)); p.hi += .06 * span * sum(px > p.hi for _, px, _, _ in L)
    p.ax.set_ylim(p.lo, p.hi)
    for name, px, hit, dist in L:
        word = f"{name} {px:.3f} {'届いた' if hit else '届いていない'}(戻りの先から{dist:.1f}pips)"
        up = all(px >= q for _, q, _, _ in L)                  # 上の線の名前は上へ、下の線の名前は下へ(重ならないように)
        level(p, px, word, ORG if hit else "#616161", 2.4 if hit else 1.2, "-" if hit else ":", up, outside)
    for below, items in outside.items():
        for i, (word, color) in enumerate(items):
            p.ax.annotate(f"{word} は枠の外({'下' if below else '上'})", (0, 0 if below else 1), xycoords="axes fraction", textcoords="offset points",
                          xytext=(6, 5 + 19 * i if below else -5 - 19 * i - (44 if tf in ("H4", "D") else 0)), color=color, fontsize=13, va="bottom" if below else "top",
                          bbox=dict(fc="white", ec="none", alpha=.85, pad=.5))
    if tf != "D" and f["extreme"] is not None and f["extreme_t"]:            # 日足では小さすぎるので戻りの先は描かない
        word = f"戻りの先({'押し安値' if f['sg'] > 0 else '戻り高値'}) {f['extreme']:.3f}"
        if f["base_broken"] == "yes": word = f"戻りの先(割れた後の一番深い所) {f['extreme']:.3f}"
        j = p.x(f["extreme_t"])
        if j >= 0 and p.lo <= f["extreme"] <= p.hi:
            up = f["sg"] < 0; va = "bottom" if up else "top"; k = 1 if up else -1
            p.ax.plot(j, f["extreme"], "o", ms=14, mfc="none", mec="#c62828", mew=2.4)
            p.label(word, (j, f["extreme"]), "#c62828", 13, [(dx, s * k * dy, "right", va if s > 0 else ("top" if va == "bottom" else "bottom")) for dy in (24, 44, 66, 90, 120) for s in (1, -1) for dx in (0, -80, -180, -300, -420, -560)])
    p.ax.plot(p.n - p.a, f["close"], "<", ms=11, color="black")
    p.ax.set_title(title, fontsize=15, loc="left")
    if tf == "D":
        p.ax.set_xticklabels([V.jst(d.end[tf][p.a + int(i)], "%Y/%m/%d") for i in p.ax.get_xticks()], fontsize=12)
    return p, I


def slant(p, ln, tf, k17):
    """v7_items の scene_line の線そのもの(足の番号と値段)。今の足の番号まで延ばし、今の値を数字で書く。"""
    if ln is None: return
    a, pa, b, sl = ln["ln"]; end, now = ln["n"], ln["now"]
    lim = p.ax.get_ylim(); right = p.ax.get_xlim()[1]
    p.ax.plot([a - p.a, end - p.a], [pa, now], color=LINE, lw=2.0, zorder=2)
    p.ax.plot([a - p.a, b - p.a], [pa, pa + sl * (b - a)], "s", ms=8, mfc="none", mec=LINE, mew=2, ls="none")
    p.ax.plot(end - p.a, now, "D", ms=6, color=LINE, zorder=3)
    p.ax.set_ylim(lim); p.ax.set_xlim(right=right)
    p.ax.annotate(f"緑の線=場面の斜めの線({ln['kind']}。四角=両端{'。左の端は枠の外' if a < p.a else ''}) 今の値 {now:.3f} K17={k17}", (.995, .012), xycoords="axes fraction",
                  ha="right", va="bottom", color=LINE, fontsize=13, bbox=dict(fc="white", ec="none", alpha=.85, pad=.5))


def oscillators(fig, p, I, d, tf):
    n = p.n - p.a; xs = np.arange(n)
    ax = fig.add_axes([.035, .135, .565, .08]); ax2 = fig.add_axes([.035, .03, .565, .07])
    mac, sig, his = (I[k].values[-n:] for k in ("mac", "sig", "his"))
    ax.bar(xs, his, color=np.where(his >= 0, dr.GRN, dr.RED), alpha=.5)
    ax.plot(xs, mac, color="black", lw=1.2); ax.plot(xs, sig, color=ORG, lw=1.2); ax.axhline(0, color="#9e9e9e", lw=.8)
    ax.set_title(f"MACD({V.TFJ[tf]}) 黒=MACD 橙=シグナル 棒=ヒストグラム", fontsize=13, loc="left")
    r = I["rsi"].values[-n:]
    ax2.plot(xs, r, color="black", lw=1.2); ax2.set_ylim(0, 100)
    for y in (30, 70): ax2.axhline(y, color="#9e9e9e", lw=.8, ls="--")
    ax2.set_yticks([30, 70]); ax2.set_title(f"RSI({V.TFJ[tf]}) 今 {r[-1]:.1f}", fontsize=13, loc="left")
    for a in (ax, ax2):
        a.set_xlim(p.ax.get_xlim()); a.tick_params(labelsize=11); a.set_xticks(p.ax.get_xticks()); a.set_xticklabels([])
    ax2.set_xticklabels([t.get_text() for t in p.ax.get_xticklabels()], fontsize=11)


class Text:
    """右の欄。右端で切れないように折り返す。"""
    def __init__(self, fig, x=.617, top=.945):
        self.fig, self.x, self.y = fig, x, top; self.r = fig.canvas.get_renderer()

    def line(self, s, color="black", fs=13, step=.0162, indent=""):
        t = self.fig.text(self.x, self.y, indent + s, color=color, fontsize=fs); right = self.fig.bbox.x1 - 8
        cut = len(s)
        while cut > 1 and t.get_window_extent(self.r).x1 > right: cut -= 1; t.set_text(indent + s[:cut])
        if cut < len(s):
            k = max(s.rfind(" ", 0, cut), s.rfind("。", 0, cut) + 1, s.rfind("、", 0, cut) + 1, s.rfind("(", 1, cut))
            if k > cut * .5: cut = k
            t.set_text(indent + s[:cut].rstrip()); self.y -= step
            self.line(s[cut:].lstrip(), color, fs, step, "    "); return
        self.y -= step


def short(why):
    """絵の文は短く。全文は checks_131.csv。"""
    return why.split("。集めていない")[0]


def panel(fig, row, has_a, a_text=None):
    t = Text(fig)
    head = lambda s: (t.line(s, "black", 16, .0195))
    g = lambda k: row[k]
    done = lambda k: g(k) + ("(記録した)" if g(k) == "○" else "")          # K01・K45・K47 は味方の意味ではない
    head("大きい方向(K01)  " + done("K01"))
    for part in g("K01_why").split("。集めていない")[0].split(" / "): t.line(part, "#212121", 11.5, .0143)
    t.line("集めていない: " + C.NOT_COLLECTED, "#757575", 11, .0143)
    head(f"上の足が届いたか(K09)  B={g('K09')}  A={g('K09_A')}")
    t.line(g("K09_why"), "#212121", 11.5, .0143)
    if a_text: t.line(a_text, "#01579b", 11.5, .0143)
    if not has_a: t.line("A の帯(K31_A)は v7_items の表にまだ来ていない。A の答えは線だけで出せる時は○、他は分からない(材料が無い)", "#757575", 11, .0143)
    head(f"指標の読み(K45) {done('K45')} / 8項目(K47) {done('K47')}")
    t.line(g("K45_why"), "#212121", 11.5, .0143)
    t.y -= .003
    for k in C.EIGHT:
        a = g(f"K47_{k}"); r = g(f"K47_{k}_reason")
        t.line(f"{k}: {a}" + (f"({r})" if r else ""), COL.get(a, "black"), 13.5, .0158)
        t.line(g(f"K47_{k}_why"), "#424242", 11, .0136, "    ")
    head(f"割れ(K48) {g('K48')}  ×は{g('K48_against')}個。記録だけで止めない")
    head(f"5軸(K49) {g('K49')}  ○は{g('K49_lo')}" + (f"〜{g('K49_hi')}" if g("K49_hi") != g("K49_lo") else "") + "個")
    t.line("  ".join(f"{k}{g(f'K49_{k}')}" for k in C.AXES), "#212121", 13, .0158)
    t.line("線の軸: " + g("K49_線_why"), "#212121", 11.5, .0145)
    t.line(f"{g('K49_why').split('。', 1)[1]} / 指標2軸を外すと区分は{g('K44_axis_change')}(K44)", "#212121", 11.5, .0145)
    head(f"6つの質問(K50) {g('K50')}" + ("(待つ)" if g("K50") in ("×", "まだ") else ""))
    for k in C.QS:
        a = g(f"K50_{k}"); r = g(f"K50_{k}_reason")
        t.line(f"{k}: {a}" + (f"({r})" if r else ""), COL.get(a, "black"), 13, .0152)
        if k == C.QS[1] or (k == C.QS[2] and a == "×"): t.line(g(f"K50_{k}_why").split("。上の足の向き=")[0], "#424242", 11, .0136, "    ")
    return t.y


def no_trade_marks(fig):
    for t in fig.findobj(plt.Text):
        assert not t.get_text().startswith(("入る ", "入る所", "損切り ", "損切り線", "利確 ", "利確線")), t.get_text()


def one(c, f, row, bid, other):
    has_a = "K31_A" in other
    d = read.prep(c); T = np.datetime64(f["T"].replace(" ", "T"), "ns"); tf = f["tf"]
    fig = plt.figure(figsize=(26, 18)); fig.canvas.draw()
    fig.text(.006, .982, f"{bid}  大きい方向とまとめの点検  {V.jst(f['T'], '%Y-%m-%d %H:%M')}(日本時間)時点  入る向き={'買い' if f['sg'] > 0 else '売り'}  "
                         "試運転。入る場面とは限らない    実験。観測専用 / READY通知不可 / 売買未使用", fontsize=19)
    fig.text(.006, .962, "青=平均線20 紫=平均線75 灰の破線=ボリンジャー±2σ 橙の太線=届いた上の足の線 灰の点線=届いていない線 緑=場面の斜めの線 桃色=日足・4時間足の波(始点→端)、黄=その戻りの帯(50〜61.8%)。水色=A の帯(A と B が違う時)。時刻は日本時間。○×は記録で止めない。勝ち負けは見ていない", fontsize=12.5)
    reach_text = row["K09_why"]
    note = C.a_note(row, f.get("a_wave"))
    f = dict(f, a_band=f.get("a_wave") if note else None)
    pd_, _ = chart(fig, [.035, .767, .565, .172], d, "D", T, f, reach_text, 120, f"日足  流れ={C.ARROW[f['view']['D']]}  形={C.shape_name(f['shape'], f.get('shape_word'), 'D').split('(')[0]}")
    ph, _ = chart(fig, [.035, .537, .565, .188], d, "H4", T, f, reach_text, 130, f"4時間足  流れ={C.ARROW[f['view']['H4']]}  形={C.shape_name(f['shape'], f.get('shape_word'), 'H4').split('(')[0]}")
    p, I = chart(fig, [.035, .25, .565, .24], d, tf, T, f, reach_text, 160, f"{V.TFJ[tf]}(場面の足)  形={C.shape_name(f['shape'], f.get('shape_word'), tf).split('(')[0]}  今の終値 {f['close']:.3f}")
    slant(p, f["line"], tf, other.get("K17"))
    left = [place_clear(fig, q) for q in (pd_, ph, p)]
    oscillators(fig, p, I, d, tf)
    bottom = panel(fig, row, has_a, note); no_trade_marks(fig)
    OUT.mkdir(parents=True, exist_ok=True); out = OUT / f"C_{bid}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(bid, out.stat().st_size, "文の下端", round(bottom, 3), "字の重なり(日足・4時間・場面)", left, flush=True)


def six(c, S, others, table, ids=IDS):
    rows = {r["id"]: r for r in table.to_dict("records")}
    for bid in ids: one(c, S[bid], rows[bid], bid, others.get(bid, {}))
