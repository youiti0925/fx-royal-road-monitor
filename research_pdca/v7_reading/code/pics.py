"""実験。観測専用 / READY通知不可 / 売買未使用。
読み read(c, T) の絵。T より後の足は描かない。python -B pics.py DIR B001 B002 ...  /  contact(まとめ)"""
import sys, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))
import read                                                  # noqa: E402
import v6h                                                   # noqa: E402
from v6h import v6, np, pd                                   # noqa: E402
import test_read                                             # noqa: E402
import draw_m as dm                                          # noqa: E402  (字の設定を借りる)
from PIL import Image                                        # noqa: E402

sp = importlib.util.spec_from_file_location("draw3", HERE.parent / "v6_three_ways/code/draw.py"); dr = importlib.util.module_from_spec(sp); sp.loader.exec_module(dr)
plt = dm.plt
OUT = HERE.parents[1] / "docs/research/v7_reading"
GRN, RED, BLUE, PUR, ORG, BRN = "#1b8a5a", "#c62828", "#1565c0", "#7b1fa2", "#e65100", "#6d4c41"
TFJ = dict(H4="4時間足", H1="1時間足", M15="15分足", M5="5分足")
ARROW = {1: "上", -1: "下", 0: "なし"}
SHAPE = {1: "上", -1: "下", 0: "レンジ"}


def jst(t, fmt="%m/%d %H:%M"):
    return format(pd.Timestamp(t) + v6.JST, fmt) if t else "まだ"


class Panel:
    def __init__(self, fig, rect, d, tf, T, first):
        self.d, self.tf = d, tf; n = d.n_at(tf, T); a = max(0, first)
        self.a, self.n = a, n; self.movable = []
        ax = self.ax = fig.add_axes(rect)
        o, h, l, c = (x[a:n] for x in d.arr[tf]); xs = np.arange(len(o))
        col = np.where(c >= o, dr.GRN, dr.RED)
        ax.vlines(xs, l, h, colors=col, lw=.8)
        ax.vlines(xs, np.minimum(o, c), np.maximum(o, c) + 1e-4, colors=col, lw=max(1.2, 520 / max(len(o), 1)))
        pad = .06 * (h.max() - l.min()); self.lo, self.hi = float(l.min() - pad), float(h.max() + pad)
        ax.set_ylim(self.lo, self.hi); ax.set_xlim(-2, len(o) + 7)
        t = list(range(0, len(o), max(1, len(o) // 6))); ax.set_xticks(t)
        ax.set_xticklabels([jst(d.end[tf][a + i]) for i in t], fontsize=12); ax.tick_params(axis="y", labelsize=12)

    def x(self, t):
        return int(np.searchsorted(self.d.end[self.tf], np.datetime64(t, "ns"), "left")) - self.a

    def mark(self, t, px, text, color, up=True, marker="o", size=14):
        x = self.x(t)
        if x < 0: x, text = 0, text + "(枠の左外)"
        self.ax.plot(x, px, marker, ms=size, mfc="none", mec=color, mew=2.4)
        ha = "left" if x < 12 else "right" if x > .82 * (self.n - self.a) else "center"
        self.label(text, (x, px), color, 13, [(0, 12 if up else -12, ha, "bottom" if up else "top")] + around(up, ha))

    def label(self, text, xy, color, fs, tries):
        """後で place() が、tries の中から他の字と重ならない置き方を選ぶ。"""
        dx, dy, ha, va = tries[0]
        t = self.ax.annotate(text, xy, textcoords="offset points", xytext=(dx, dy), ha=ha, va=va, color=color, fontsize=fs,
                             bbox=dict(fc="white", ec="none", alpha=.75, pad=.5), arrowprops=dict(arrowstyle="-", lw=.6, color=color, shrinkA=0, shrinkB=4), annotation_clip=True)
        t.arrow_patch.set_visible(False); self.movable.append((t, tries))

    def hline(self, px, text, color, lw=1.2, ls="-", x0=0, right=True):
        if not (self.lo <= px <= self.hi): return False
        self.ax.plot([x0, self.n - self.a + 1], [px, px], color=color, lw=lw, ls=ls)
        if text.startswith("役割"):
            end = self.n - self.a + 6.5
            self.label(text, (end, px), color, 11, [(dx, dy, "right", va) for dx in (0, -90, -180, -270, -360) for dy, va in ((1, "bottom"), (-1, "top"))])
        else: self.ax.text(self.n - self.a + 1.5 if right else x0, px, text, color=color, fontsize=11, va="center")
        return True


def around(up, ha):
    """元の場所が塞がっている時に試す置き方(点の近くから順に)。"""
    first = 1 if up else -1; out = []
    for dy in (12, 30, 48, 68, 90, 114):
        for sign in (first, -first):
            for dx, h in ((0, ha), (14, "left"), (-14, "right"), (70, "left"), (-70, "right")):
                out.append((dx, sign * dy, h, "bottom" if sign > 0 else "top"))
    return out


def place(fig, p):
    """図の中の字を1つずつ置き直して、重なりを減らす。"""
    r = fig.canvas.get_renderer(); box = p.ax.get_window_extent(r)
    moving = {id(t) for t, _ in p.movable}
    used = [t.get_window_extent(r) for t in p.ax.texts if id(t) not in moving and t.get_text()]

    def cost(b):
        out = max(0, box.x0 - b.x0) + max(0, b.x1 - box.x1) + max(0, box.y0 - b.y0) + max(0, b.y1 - box.y1)
        hit = sum(max(0, min(b.x1, u.x1) - max(b.x0, u.x0)) * max(0, min(b.y1, u.y1) - max(b.y0, u.y0)) for u in used)
        return hit + 1000 * out

    for t, tries in p.movable:
        best = None
        for k, (dx, dy, ha, va) in enumerate(tries):
            t.set_position((dx, dy)); t.set_ha(ha); t.set_va(va); t.update_positions(r); t.update_bbox_position_size(r)
            c = cost(t.get_bbox_patch().get_window_extent(r))
            if best is None or c < best[0]: best = (c, k)
            if c == 0: break
        dx, dy, ha, va = tries[best[1]]
        t.set_position((dx, dy)); t.set_ha(ha); t.set_va(va); t.update_positions(r); t.update_bbox_position_size(r)
        t.arrow_patch.set_visible(abs(dy) > 30 or 30 < abs(dx) < 80)
        used.append(t.get_bbox_patch().get_window_extent(r))


def swings(p, T):
    d, tf = p.d, p.tf; H, L = read.pivots(d, tf); _, h, l, _ = d.arr[tf]
    for P, px, m, off in ((H, h, "v", 1), (L, l, "^", -1)):
        q = [j for j in P if p.a <= j and j + read.WING[tf] <= p.n - 1]
        p.ax.plot([j - p.a for j in q], [px[j] + off * .012 * (p.hi - p.lo) for j in q], m, ms=6, color="#616161", ls="none")


def waveline(p, w, label=True):
    if not w.get("ok"): return
    x0, x1 = p.x(w["start_t"]), p.x(w["end_t"])
    if x0 >= 0: p.ax.plot([x0, x1], [w["start_px"], w["end_px"]], color=BRN, lw=1.4, ls="--")
    up = w["dir"] > 0
    if p.lo <= w["start_px"] <= p.hi: p.mark(w["start_t"], w["start_px"], f"流れの始点 {w['start_px']:.3f}", BRN, not up, "D", 11)
    else: p.ax.text(0, p.lo if up else p.hi, f"流れの始点は枠の外: {jst(w['start_t'])} {w['start_px']:.3f}", color=BRN, fontsize=12, va="bottom" if up else "top")
    p.mark(w["end_t"], w["end_px"], f"端 {w['end_px']:.3f}", BRN, up, "D", 11)


def pick(S):
    """片側で絵に出す線: 抜けを読んでいる一番新しい線と、今も引ける一番新しい線。"""
    a = next((x for x in S if x["state"] != "抜けていない"), None); b = next((x for x in S if x["alive_now"]), None)
    return [x for i, x in enumerate((a, b)) if x is not None and not (i == 1 and x is a)]


def shown(S):
    """片側で絵と文に出す線: pick の2本と、型の線。"""
    a = pick(S); return a + [x for x in S if x["pat"] and not any(x is y for y in a)]


def far(R, tf, x):
    """型に使わず、今の値段から ATR の3倍より遠い線は絵に描かない(右の文には出す)。"""
    return not x["pat"] and x["dist_atr"] > 3


def necklines(p, R):
    """首の線。候補は細く、成立は太く。字は描いた後に place_necks() で他の字と重ならない所へ置く。"""
    p.necktext = []
    for k, x in R["neck"][p.tf].items():
        if x["name"] == "なし" or not (p.lo <= x["neck_px"] <= p.hi): continue
        x0 = max(p.x(x["a_t"]), 0)
        p.ax.plot([x0, p.n - p.a + 1], [x["neck_px"]] * 2, color="#00838f", lw=2.6 if x["kind"] == "成立" else 1.0, ls="-.")
        for t, px in ((x["a_t"], x["a_px"]), (x["b_t"], x["b_px"])):
            if p.x(t) >= 0: p.ax.plot(p.x(t), px, "P", ms=12 if x["kind"] == "成立" else 8, color="#00838f", mec="black")
        again = f" {x['brk_no']}回目" if x["brk_no"] > 1 else ""
        p.necktext.append((max(p.x(x["b_t"]), x0), x["neck_px"], f"{x['name']}の首{x['neck_px']:.3f}({x['kind']}): {x['state']}{again}", k))


def place_necks(fig, p):
    r = fig.canvas.get_renderer()
    used = [t.get_window_extent(r) for t in p.ax.texts if t.get_text()]
    box = p.ax.get_window_extent(r); w = p.ax.get_xlim()[1] - p.ax.get_xlim()[0]
    for x, y, s, k in p.necktext:
        first = -1 if k == "tops" else 1
        tries = [(dx, sign * dy) for dy in (8, 26, 44, 62, 80, 98) for sign in (first, -first) for dx in (0, -.2, -.4, -.6)]
        t = p.ax.annotate(s, (x, y), textcoords="offset points", xytext=(0, 0), ha="center", va="center", color="#00838f", fontsize=12,
                          bbox=dict(fc="white", ec="#00838f", lw=.6, alpha=.85, pad=1))
        for dx, dy in tries:
            t.xy = (min(max(x + dx * w, .18 * w), .72 * w), y); t.set_position((0, dy)); t.update_positions(r)
            b = t.get_window_extent(r)
            if b.y0 >= box.y0 and b.y1 <= box.y1 and not any(b.overlaps(u) for u in used): break
        used.append(t.get_window_extent(r))


def slant_lines(p, R, T):
    d, tf = p.d, p.tf; out = []
    q = R["pattern"][tf]
    if q["name"] == read.NO_NAME: p.ax.set_title(p.ax.get_title(loc="left") + "  " + q["name"], fontsize=16, loc="left")
    elif q["name"] != "なし":                                          # 型の時だけ黄色の帯
        for ln in (q["U"], q["Dn"]):
            xs = np.arange(max(int(ln[0]), p.a), p.n + 1)
            p.ax.plot(xs - p.a, v6h.at(ln, xs), color="#f9a825", lw=9, alpha=.45, zorder=1)
        p.ax.set_title(p.ax.get_title(loc="left") + f"  型={q['name']}(黄の2本)", fontsize=16, loc="left")
    for side, col, nm in (("upper", PUR, "上の線"), ("lower", BLUE, "下の線")):
        for i, x in enumerate(shown(R["slant"][tf][side])):
            out.append((nm, x, x["state"] != "抜けていない"))
            if far(R, tf, x): continue
            ln = x["ln"]; a = int(ln[0]); xs = np.arange(max(a, p.a), p.n + 1); ys = v6h.at(ln, xs)
            broke = x["state"] != "抜けていない"
            p.ax.plot(xs - p.a, ys, color=col, lw=2.6 if broke else 1.6, ls="-" if broke else (0, (6, 3)))
            for j in [ln[0], ln[2]]: 
                if j >= p.a: p.ax.plot(j - p.a, d.arr[tf][1 if side == "upper" else 2][j], "o", ms=11, mfc="none", mec=col, mew=2)
            for j in ln[4]:
                if j >= p.a: p.ax.plot(j - p.a, d.arr[tf][1 if side == "upper" else 2][j], "s", ms=8, mfc="none", mec=col, mew=1.6)
    return out


def horizontal(p, R):
    """役割が変わった線(近い2本)。無ければ、調べた線(上下の近い2本ずつ)。"""
    now = R["close_px"]; L = R["levels"]
    role = sorted([x for x in L if x["role"] and p.lo <= x["px"] <= p.hi], key=lambda x: x["dist_pips"])[:2]
    for x in role:
        col = ORG
        p.hline(x["px"], f"役割{x['px']:.3f}{x['role_state']}", col, 2.4, "-" if x["role_state"] == "成立" else (0, (8, 3)))
        for t in x["role_marks"][-3:]:
            if p.x(t) >= 0: p.ax.plot(p.x(t), x["px"], "o", ms=12, mfc="none", mec=col, mew=2.4)
        if p.x(x["role_brk_t"]) >= 0: p.mark(x["role_brk_t"], x["px"], "抜けた足", col, x["role"] > 0, "s", 13)
        if x["conf_t"] and p.x(x["conf_t"]) >= 0: p.mark(x["conf_t"], x["px"], "床になった" if x["role"] > 0 else "天井になった", col, x["role"] < 0, "D", 12)
    for x in table_lines(R):
        if x not in role: p.hline(x["px"], f"{x['px']:.3f}", "#9e9e9e", 1.0, ":")


def shape_word(R, tf):
    return "崩れた" if R.get("shape_broken", {}).get(tf) else SHAPE[R["shape"][tf]]


def table_lines(R):
    now = R["close_px"]; L = R["levels"]
    pool = lambda s: sorted([x for x in L if s * (x["px"] - now) > 0], key=lambda x: (x["dist_pips"], x["tf"]))[:2]
    return pool(1)[::-1] + pool(-1)


def view_text(R, tf, short=False):
    """読みの流れ。様子見の時は元の向きと一番深い戻り、様子見が終わった時はその理由も書く。"""
    deep, back = R["view_deep"][tf], R["view_back"][tf]
    if R["view_conflict"].get(tf) and (not deep or back):
        return f"様子見(大きい波は{ARROW[R['flow_h4_held']]}、今の波は{ARROW[R['flow'][tf]]})"
    if not deep: return ARROW[R["view"][tf]]
    pc = round(100 * R["view_deep_pct"][tf])
    if back:
        v = R["view"][tf]
        return f"{ARROW[v]}(一度 {pc}% 戻した後、高値も安値も切り{'上げ' if v > 0 else '下げ'})"
    was = R["flow_h4_held"] if tf == "H4" else R["flow"][tf]
    return f"様子見(元は{ARROW[was]}、{pc}%戻し)" if short else f"様子見(元は{ARROW[was]}、終値で {pc}% 戻した)"


def one(c, d, bid, t):
    T = np.datetime64(t.replace(" ", "T"), "ns"); R = read.read(c, T)
    fig = plt.figure(figsize=(32, 20))
    fig.text(.008, .978, f"{bid}  読み  {jst(T, '%Y-%m-%d %H:%M')}(日本時間)時点  終値 {R['close_px']:.3f}(時刻は足が閉じた時。後の足は描かない)    実験。観測専用 / READY通知不可 / 売買未使用", fontsize=24)
    W = R["wave"]; panels = {}
    for tf, rect in (("H4", [.03, .535, .31, .40]), ("H1", [.375, .535, .31, .40]), ("M15", [.03, .045, .31, .44]), ("M5", [.375, .045, .31, .44])):
        n = d.n_at(tf, T); w = W[tf]
        want = dict(H4=150, H1=170, M15=130, M5=120)[tf]; limit = dict(H4=260, H1=300, M15=300, M5=300)[tf]
        first = n - want
        def idx(s): return int(np.searchsorted(d.end[tf], np.datetime64(s, "ns"), "left"))
        need = [idx(w["start_t"]) - 6] if w.get("ok") else []
        if tf in ("M15", "M5"):
            need += [int(x["ln"][0]) - 4 for side in ("upper", "lower") for x in shown(R["slant"][tf][side]) if not far(R, tf, x)]
        if tf == "M5":
            need += [idx(R[k]["t"]) - 6 for k in ("pull_low", "rally_high") if R[k]["found"]]
        for v in need:
            if n - v <= limit: first = min(first, v)
        p = panels[tf] = Panel(fig, rect, d, tf, T, first)
        swings(p, T)
        title = f"{TFJ[tf]}  形={shape_word(R, tf)} 流れ={view_text(R, tf)}" + (f"(M166だけなら {ARROW[R['flow'][tf]]})" if tf == "H4" else "")
        if w.get("ok"):
            title += ("\n" if R["view_deep"][tf] or R["view_conflict"].get(tf) else "  ") + f"波 {w['pips']:.0f}pips 今の戻り{round(100 * w['now_ret'])}%"
            lo_, hi_ = w["band_lo_px"], w["band_hi_px"]
            if hi_ >= p.lo and lo_ <= p.hi: p.ax.axhspan(max(lo_, p.lo), min(hi_, p.hi), color="#ffd54f", alpha=.28)
            else: title += f"  帯 {lo_:.2f}〜{hi_:.2f}(枠の外)"
        p.ax.set_title(title, fontsize=16, loc="left")
        waveline(p, w)
        if tf in ("M15", "M5"):
            horizontal(p, R)
            drawn = slant_lines(p, R, T)
            necklines(p, R)
            if tf == "M5":
                for k, nm, up in (("pull_low", "直近の押し安値", False), ("rally_high", "直近の戻り高値", True)):
                    q = R[k]
                    if q["found"]: p.mark(q["t"], q["px"], f"{nm} {q['px']:.3f}" + ("(割れた)" if q["broken"] and not up else "(超えた)" if q["broken"] else ""), RED, up, "o", 16)
            for side in ("upper", "lower"):
                for x in [x for x in shown(R["slant"][tf][side]) if not far(R, tf, x)]:
                    for key, nm, mk in (("touch_t", "触れた足", "X"), ("back_t", "返した足", "*")):
                        if x[key]:
                            j = int(np.searchsorted(d.end["M5"], np.datetime64(x[key], "ns"), "left"))
                            px = float(d.arr["M5"][2 if side == "upper" else 1][j]) if key == "touch_t" else float(d.arr["M5"][3][j])
                            if tf == "M5": p.mark(x[key], px, nm, "black", side != "upper", mk, 13)
    # 右の文
    y = [.945]
    def line(s, col="black", fs=14.5, step=.0182):
        t = fig.text(.70, y[0], s, color=col, fontsize=fs); cut = len(s)
        r = fig.canvas.get_renderer()
        while cut > 1 and t.get_window_extent(r).x1 > fig.bbox.x1 - 8:          # 右端で切れる時は折り返す
            cut -= 1; t.set_text(s[:cut])
        if cut < len(s):
            k = max(s.rfind(" ", 0, cut), s.rfind("(", 1, cut))
            if k > cut // 2: cut = k
            t.set_text(s[:cut].rstrip()); y[0] -= step
            line("        " + s[cut:].lstrip(), col, fs, step); return
        y[0] -= step
    head = lambda s: line(s, "black", 17, .021)
    head("流れ(足ごと)")
    for group in ((("週", "W"), ("日", "D"), ("4時間", "H4")), (("1時間", "H1"), ("15分", "M15"), ("5分", "M5"))):
        line("  ".join(f"{a} {view_text(R, k, True)}" for a, k in group))
    line("形(最後の山2つ・谷2つ) " + "  ".join(f"{a} {shape_word(R, k)}" for a, k in (("週", "W"), ("日", "D"), ("4時間", "H4"), ("1時間", "H1"), ("15分", "M15"), ("5分", "M5"))))
    head("今の流れの始点 → 端(どれを使うかは決めていない)")
    for tf in ("H4", "H1", "M15", "M5"):
        w = W[tf]
        if not w.get("ok"): line(f"{TFJ[tf]} 波なし" + ("(1本の足の中で高値と安値の順番が合わない)" if w.get("one_bar") else "")); continue
        line(f"{TFJ[tf]} {ARROW[w['dir']]} {w['start_px']:.3f}({jst(w['start_t'])})→{w['end_px']:.3f}({jst(w['end_t'])}) {w['pips']:.0f}pips" + ("  ★1本の中の波" if w["one_bar"] else "") + (f"  始点を移した(元 {w['start0_px']:.3f})" if w["moved"] else ""), BRN, 13.5)
        line(f"    50〜61.8%の帯 {w['band_lo_px']:.3f}〜{w['band_hi_px']:.3f}  今の戻り {round(100 * w['now_ret'])}%  端の後の一番深い戻り {max(0, round(100 * w['depth']))}%  帯の中={'はい' if w['in_band'] else 'いいえ'}", BRN, 13.5)
    head("直近の押し安値・戻り高値(5分足)")
    for k, nm in (("pull_low", "押し安値"), ("rally_high", "戻り高値")):
        q = R[k]
        line(f"{nm} {q['px']:.3f}  足 {jst(q['t'])}  終値で{'割れた/超えた' if q['broken'] else 'まだ割れていない/超えていない'}" if q["found"] else f"{nm} 無し", RED)
    head("役割が変わった線(近い2本)")
    role = sorted([x for x in R["levels"] if x["role"]], key=lambda x: x["dist_pips"])[:2]
    lo_, hi_ = min(panels[k].lo for k in ("M15", "M5")), max(panels[k].hi for k in ("M15", "M5"))
    for x in role:
        if not lo_ <= x["px"] <= hi_:
            line(f"{x['px']:.3f} 遠い({x['dist_pips']}pips先。絵の外)", ORG); continue
        side = "下の支え" if x["role"] > 0 else "上の抵抗"
        now_is = f"終値が線の{'下' if x['role'] > 0 else '上'}に {x['beyond_pips']}pips。試し中" if x["beyond_pips"] > 0 else f"今は{side} {x['dist_pips']}pips先"
        line(f"{x['px']:.3f}({TFJ[x['tf']]}の山谷) {x['role_state']}  {now_is}", ORG)
        line(f"    {'床' if x['role'] > 0 else '天井'}になった足 {jst(x['conf_t'])}", ORG, 13)
        line(f"    前に止めた所 {', '.join(jst(t) for t in x['role_marks'][-3:])}({len(x['role_marks'])}回)  抜けた足 {jst(x['role_brk_t'])}", ORG, 13)
    if not role: line("無し(灰色の点線が調べた線)", ORG)
    head(f"水平の線の4条件(近い上下2本ずつ。まとめた後 {len(R['levels'])} 本)")
    for x in table_lines(R):
        line(f"{x['px']:.3f} {TFJ[x['tf']]} 上の足{'○' if x['f1_upper'] else '×'} 止め{x['stops']}回{'○' if x['f2_touch3'] else '×'} "
             f"キリ番まで{x['round_pips']}p{'○' if x['f3_round'] else '×'} 抜け{x['breaks']}回{'○' if x['f4_breaks_lt3'] else '× 賞味期限切れ'}", "#424242", 13.5)
        line(f"    上で止め{x['stops_from_above']} 下で止め{x['stops_from_below']} 5分足の行き来{x['m5_cross']} 最後に触れて{x['since']}本 まとめた元{x['merged_n']}本", "#424242", 12.5, .0165)
    head("斜めの線(実線=抜けを読んでいる線、破線=まだ)")
    for tf in ("M15", "M5"):
        for side, nm, col in (("upper", "上の線", PUR), ("lower", "下の線", BLUE)):
            S = shown(R["slant"][tf][side])
            if not S: line(f"{TFJ[tf]} {nm} 無し", col, 13.5)
            for x in S:
                line(f"{TFJ[tf]} {('型なしの組の' if R['pattern'][tf]['name'] == read.NO_NAME else '型の') if x['pat'] else ''}{nm} 今 {x['now_px']:.3f} 触れ{x['touches']}回 最後から{x['since']}本 はみ出し{x['poke_pips']}p 遠さ{x['dist_atr']:.1f}ATR: {x['state']}" + (f"({x['brk_no']}回目の抜け)" if x["brk_no"] > 1 else "") + (" (絵に無し)" if far(R, tf, x) else ""), col, 13)
                if x["state"] != "抜けていない": line(f"    抜けた足 {jst(x['brk_t'])}  線に触れた足 {jst(x['touch_t'])}  返した足 {jst(x['back_t'])}", col, 13)
    head("型")
    for tf in ("M15", "M5"):
        q = R["pattern"][tf]; nk = R["neck"][tf]
        line(f"{TFJ[tf]} 線の型: {q['name']}" + (f"({q['ago']}本前の時点)" if q["ago"] > 0 else "") + (f"  両方ある間の触れ 上{q['touch_u_shared']} 下{q['touch_d_shared']}" if q["name"] not in ("なし", read.NO_NAME) else ""), fs=13.5)
        line("    首の型: " + "  ".join(f"{v['name']}({v['kind']}) 首{v['neck_px']:.3f} {v['state']}" if v["name"] != "なし" else f"{'山側' if k == 'tops' else '底側'}なし" for k, v in nk.items()), fs=13.5)
    head("近い壁")
    line("  ".join(f"{nm} {R['walls'][k]['px']:.3f}({R['walls'][k]['what']} {R['walls'][k]['pips']}p)" for k, nm in (("above", "上"), ("below", "下"))), fs=13)
    fig.canvas.draw()
    for k in ("H4", "H1", "M15", "M5"):
        place(fig, panels[k])
        if k in ("M15", "M5"): place_necks(fig, panels[k])
    out = OUT / f"R_{bid}.png"; fig.savefig(out, dpi=75); plt.close(fig)
    dr.fixed(Image.open(out).convert("RGB"), out, 300_000); print(bid, out.stat().st_size, "右の下端", round(y[0], 3), flush=True)


def contact():
    files = sorted(OUT.glob("R_B*.png"))
    for i in range(len(files) // 2):
        ims = [Image.open(p).convert("RGB") for p in files[2 * i:2 * i + 2]]
        page = Image.new("RGB", (ims[0].width, sum(m.height for m in ims) + 8), "black"); yy = 0
        for m in ims: page.paste(m, (0, yy)); yy += m.height + 8
        out = OUT / f"R_contact_{i + 1:02d}.png"; print(out.name, dr.fixed(page, out, 300_000), out.stat().st_size)


if __name__ == "__main__":
    if sys.argv[1] == "contact": contact()
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        m1, c = test_read.load(sys.argv[1]); d = read.prep(c); T = dict(test_read.times())
        for bid in sys.argv[2:]: one(c, d, bid, T[bid])
