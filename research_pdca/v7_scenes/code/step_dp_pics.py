"""実験。観測専用 / READY通知不可 / 売買未使用。手順DP の絵: 3つの根拠の軸(K30)と、K33・K34。入る時刻までに閉じた足だけ。勝ち負けは読まない。
場面は主の線の行から種 20270105 で選ぶ。同じ名前の絵があれば _v2 を付けて新しく作る。
python -B code/step_dp_pics.py K30|K33|K34 [何枚目 ..]   (番号を省くと全部)"""
import importlib.util
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; TAB = HERE / "tables"; ROOT = HERE.parents[1]
OUT = ROOT / "docs/research/v7_scenes/step_dp"


def _load(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


gate = _load("dppg", ROOT / "scripts/picture_gate.py")
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
OK, NG, SEED = "○", "×", 20270105
TFJ = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足")
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Noto Sans CJK JP", "IPAGothic", "IPAexGothic", "WenQuanYi Zen Hei") if f in have] or ["sans-serif"]


def plan(kind):
    rng = np.random.RandomState(SEED)
    pick = lambda z, n=1: list(rng.choice(z.id.values, n, replace=False))
    I = rd("step_ck_items.csv.gz"); m = I[(I["数える組"] == "主") & (I["形"] == "e2")]
    if kind == "K30":
        X = rd("step_dp_axes.csv.gz"); X = X[(X["数える組"] == "主") & (X["形"] == "e2")]
        on = lambda a, b: X[(X.K30_axes == OK) & (X.axis_n == "2") & (X["ax_" + a] == OK) & (X["ax_" + b] == OK)]
        far = lambda a, k: X[(X[k] == OK) & (X["ax_" + a] == NG) & (X[a + "_dist_pips"] != "")]
        return pick(on("fib", "flip")) + pick(on("pat", "flip")) + pick(on("fib", "pat")) + pick(far("fib", "K31"), 2) + pick(far("pat", "K33"))
    W = rd("step_ck_reasons.csv.gz"); why = W[W["item"] == kind].set_index("id").numbers
    if kind == "K33":
        s = m.id.map(why).fillna("")
        cat = [m[(m.K33 == NG) & s.str.contains(p)] for p in (r"^二つの山\(底\)・三尊\(逆三尊\)が無い", r"^入る向きの型は無い。逆の型 \S+\(成立\)", r"\(候補\) 首")]
        return pick(m[m.K33 == OK], 3) + [i for z in cat for i in pick(z)]
    return pick(m[m.K34 == OK], 3) + pick(m[m.K34 == NG], 3)


class Chart:
    def __init__(self, fig, box, d, tf, T, count, title):
        n = d.n_at(tf, T); self.a = max(0, n - count); self.n = n; self.tf = tf; self.d = d
        o, h, l, c = (x[self.a:n] for x in d.arr[tf]); self.ax = ax = fig.add_axes(box); k = len(o); self.k = k
        for j in range(k):
            col = "#c0392b" if c[j] >= o[j] else "#2471a3"
            ax.vlines(j, l[j], h[j], color=col, lw=.7); ax.add_patch(plt.Rectangle((j - .35, min(o[j], c[j])), .7, max(abs(c[j] - o[j]), .002), color=col))
        self.lo, self.hi = float(l.min()), float(h.max()); self.right = []
        ax.set_xlim(-1, k + k * .34)
        ticks = sorted({int(j) for j in np.linspace(0, k - 1, 6)}); ax.set_xticks(ticks)
        ax.set_xticklabels([str(d.end[tf][self.a + j])[2:16].replace("T", " ") for j in ticks], fontsize=8); ax.tick_params(axis="y", labelsize=8)
        ax.set_title(f"{TFJ[tf]}(右端=入る前に閉じた足)  {title}", fontsize=11, loc="left")

    def x(self, t):
        return int(np.searchsorted(self.d.end[self.tf], np.datetime64(t, "ns"))) - self.a

    def need(self, *v):
        self.lo, self.hi = min(self.lo, *v), max(self.hi, *v)

    def level(self, y, text, color, ls="-", lw=1.2, stretch=True):
        if stretch: self.need(y)
        self.ax.hlines(y, -1, self.k, color=color, ls=ls, lw=lw); self.right.append((y, text, color))

    def band(self, lo, hi, text, color):
        self.need(lo, hi); self.ax.add_patch(plt.Rectangle((-1, lo), self.k + 1, hi - lo, color=color, alpha=.18, lw=0)); self.right.append(((lo + hi) / 2, text, color))

    def point(self, j, y, text, up, color="#000", off=None):
        if j < 0: return
        self.ax.plot([j], [y], "v" if up else "^", color=color, ms=9, zorder=5)
        self.ax.annotate(text, (j, y), off or (0, 9 if up else -15), textcoords="offset points", ha="center", fontsize=9, color=color, zorder=6,
                         arrowprops=dict(arrowstyle="-", color=color, lw=.7) if off else None,
                         bbox=dict(fc="white", ec="none", alpha=.75, pad=.5))

    def close(self):
        pad = .09 * (self.hi - self.lo); lo, hi = self.lo - pad, self.hi + pad; self.ax.set_ylim(lo, hi)
        gap = (hi - lo) * 13 / (self.ax.get_position().height * self.ax.figure.get_figheight() * 72)   # 字1行ぶん
        inside = sorted((q for q in self.right if lo <= q[0] <= hi), key=lambda q: q[0]); pos = []
        for q in inside: pos.append(max(q[0], (pos[-1] + gap) if pos else lo + gap / 2))
        top = hi - gap / 2
        for j in range(len(pos) - 1, -1, -1):
            pos[j] = min(pos[j], top); top = pos[j] - gap
        for (y, text, color), p in zip(inside, pos):
            self.ax.plot([self.k, self.k + self.k * .02], [y, p], color=color, lw=.7)
            self.ax.text(self.k + self.k * .025, p, text, va="center", fontsize=8.5, color=color)


def trade_lines(ch, px, sl, tp):
    ch.level(px, f"入る {px:.3f}", "#000", "-", 1.4); ch.level(sl, f"損切り {sl:.3f}", "#c0392b", "--")
    span = ch.hi - ch.lo
    if tp > ch.hi + .35 * span or tp < ch.lo - .35 * span:
        ch.ax.text(.005, .97 if tp > ch.hi else .02, f"利確 {tp:.3f} は枠の{'上' if tp > ch.hi else '下'}の外", transform=ch.ax.transAxes, fontsize=9, color="#1e8449", va="top" if tp > ch.hi else "bottom")
    else:
        ch.level(tp, f"利確 {tp:.3f}", "#1e8449", "--")


class Ctx:
    def __init__(self):
        self.K = _load("dppk36", HERE / "code/step_cx2_k36.py"); self.BI2 = _load("dppbi2", HERE / "code/step_bi2_table.py")
        self.H = _load("dppbf5", HERE / "code/step_bf5_table.py"); self.d = self.K.context(); self.read = self.BI2.read
        self.cy = rd("step_cy_trades.csv.gz").set_index("id"); self.I = rd("step_ck_items.csv.gz").set_index("id")
        W = rd("step_ck_reasons.csv.gz"); self.why = {k: W[W["item"] == k].set_index("id").numbers.to_dict() for k in ("K33", "K34")}

    def row(self, i):
        r = self.I.loc[i]; side = self.cy.at[i, "向き"]
        T = np.datetime64(r["入る時刻_utc"][:16], "ns"); sg = 1 if side == "買い" else -1
        return T, sg, side, float(r["入る値段"]), float(r["損切り"]), float(r["利確"])

    def pattern(self, i, T, sg):
        """K33 の文の型(または逆の型)を、首の値段が合う足で引き直す。-> (足, necks の1件, その型の向き sg) か None"""
        why = self.why["K33"].get(i, ""); m = re.search(r"(二つの山|二つの底|三尊|逆三尊)\((?:成立|候補)\) 首([\d.]+)", why)
        if not m: return None
        top = m[1] in ("二つの山", "三尊")
        for tf in ("M5", "M15", "H1"):
            q = self.read.necks(self.d, T, tf)["tops" if top else "bottoms"]
            if q["name"].startswith(m[1]) and abs(q["neck_px"] - float(m[2])) < .0015: return tf, q, top
        return None

    def neck_marks(self, ch, q, top, T):
        """山(底)2つか3つ、首、首を終値で抜けた足、次の足。-> 文の部品"""
        d, tf = self.d, ch.tf; _o, h, l, c = d.arr[tf]; n = d.n_at(tf, T); s = 1 if top else -1
        atr = float(d.X["atr"][tf][n - 1 - d.off.get(tf, 0)])
        ia, ib = (int(np.searchsorted(d.end[tf], np.datetime64(q[k], "ns"))) for k in ("a_t", "b_t"))
        word = "山" if top else "底"; peaks = h if top else l
        if "三尊" in q["name"]:
            im = ia + 1 + int(np.argmax(s * peaks[ia + 1:ib])); pts = [(ia, "肩1"), (im, "頭"), (ib, "肩2")]
        else:
            pts = [(ia, word + "1"), (ib, word + "2")]
        for j, name in pts:
            ch.point(j - ch.a, float(peaks[j]), name, top, "#00695c"); ch.need(float(peaks[j]))
        ch.level(q["neck_px"], f"首 {q['neck_px']:.3f}", "#00838f", "-.", 1.4)
        br = np.flatnonzero(s * (q["neck_px"] - c[ib + 1:n]) > 1e-9)
        if not len(br): return dict(done=False, text="首を終値で抜けた足はまだ無い", atr=atr)
        j = ib + 1 + int(br[0]); w = s * (q["neck_px"] - float(c[j])) / atr
        v = -1 if top else 1                                   # 字は抜けた向きの側へ、左にずらして2つを離す
        ch.point(j - ch.a, float(c[j]), "抜けた足", not top, "#6a1b9a", (-62, 12 * v))
        if j + 1 < n:
            same = s * (float(c[j]) - float(c[j + 1])) > 0
            ch.point(j + 1 - ch.a, float(l[j + 1] if top else h[j + 1]), "次の足", not top, "#e65100", (-48, 34 * v))
            nx = "次の足は同じ向き" if same else "次の足は戻った"
        else: nx = "次の足はまだ"
        return dict(done=True, atr=atr, text=f"首を終値で抜けた(抜けの幅 {100 * s * (q['neck_px'] - float(c[j])):.1f}pips = ATRの{w:.2f}本)、{nx}")


def save(fig, kind, i, judge, sub, head):
    fig.text(.008, .985, judge, fontsize=13.5, fontweight="bold", va="top")
    fig.text(.008, .952, sub, fontsize=10.5, va="top")
    fig.text(.008, .924, f"DP_{kind} {i} 実験・観測専用・入ってよいではない。入った後は描かない。  {head}", fontsize=10, va="top", color="#444")
    OUT.mkdir(parents=True, exist_ok=True); path = OUT / f"DP_{kind}_{i}.png"; k = 1
    while path.exists():
        k += 1; path = OUT / f"DP_{kind}_{i}_v{k}.png"
    fig.savefig(path, dpi=90); plt.close(fig); Image.open(path).convert("RGB").quantize(128).save(path, optimize=True)
    print(path, path.stat().st_size // 1000, "KB", flush=True); print("  ", judge, flush=True)


def jst(T):
    return str(T + np.timedelta64(9, "h"))[:16].replace("T", " ") + "(日本時間)"


def k30(X, i, P):
    d = X.d; T, sg, side, px, sl, tp = X.row(i); p = P.loc[i]; atr = float(p.atr_h1_pips)
    pat = X.pattern(i, T, sg) if p.K33 == OK else None
    tfs = ["H4", "H1"] + ([pat[0]] if pat and pat[0] != "H1" else [])
    fig = plt.figure(figsize=(16, 12 if len(tfs) == 3 else 9.5))
    boxes = [[.05, .62, .93, .24], [.05, .335, .93, .235], [.05, .05, .93, .235]] if len(tfs) == 3 else [[.05, .49, .93, .37], [.05, .055, .93, .37]]
    ch = [Chart(fig, b, d, tf, T, {"H4": 90, "H1": 120}.get(tf, 130), {"H4": "戻りの波と帯", "H1": "役割の線と型の首"}.get(tf, "型の山と首")) for b, tf in zip(boxes, tfs)]
    # 戻りの波(K31 の C の波)
    fib = None
    w = X.read.wave_big(d, "H4", T)
    if p.K31 == OK and w["dir"] != 0 and w["ok"]:
        q = X.BI2.k31(d, T, sg, f"{w['depth']:.3f}"); s, e = float(q["k31C_start_px"]), float(q["k31C_end_px"]); fib = sorted((e + .5 * (s - e), e + .618 * (s - e)))
        c4 = ch[0]; n = c4.n; _o, h, l, _c = d.arr["H4"]; up = e > s
        endj = int(np.searchsorted(d.end["H4"], np.datetime64(w["end_t"], "ns"))); a = max(0, endj - 260)
        hit = np.flatnonzero(np.abs((l if up else h)[a:endj + 1] - s) < .002); sj = a + int(hit[-1]) if len(hit) else None
        for c_ in ch[:2]:
            c_.band(*fib, f"戻り50〜61.8% {fib[0]:.3f}〜{fib[1]:.3f}", "#ef6c00")
        c4.need(s, e)
        ej = min(endj, n - 1) - c4.a
        if sj is not None and sj >= c4.a:
            c4.ax.plot([sj - c4.a, ej], [s, e], color="#ef6c00", lw=1.3, ls=":")
            c4.point(sj - c4.a, s, f"波の始まり {s:.3f}", not up, "#bf360c")
        else:
            c4.level(s, f"波の始まり {s:.3f}(左の外の足)", "#bf360c", ":")
        if ej >= 0: c4.point(ej, e, f"波の終わり {e:.3f}", up, "#bf360c")
    # 役割の線(K36)
    if p.K36 == OK:
        o = X.K.kept(d, T, sg); rp = o["rp"]; lo, hi = float(rp["lo"]), float(rp["hi"])
        for c_ in ch:
            c_.band(lo, hi, f"役割が変わった帯({TFJ[rp['tf']]}) {lo:.3f}〜{hi:.3f}", "#8e24aa")
    # 型の首
    if pat:
        tf, q, top = pat; c_ = ch[tfs.index(tf)]; X.neck_marks(c_, q, top, T)
        for other in ch:
            if other is not c_: other.level(q["neck_px"], f"型の首({TFJ[tf]}) {q['neck_px']:.3f}", "#00838f", "-.", 1.4)
    for c_ in ch:
        trade_lines(c_, px, sl, tp); c_.close()

    def part(a, item, name):
        if p[item] != OK: return f"{name}: {item}が{p[item]}"
        return f"{name}: {p[a + '_dist_pips']}pips(ATRの{p[a + '_dist_atr']}本)={'そば' if p['ax_' + a] == OK else '遠い'}"
    judge = f"K30 {p.K30_axes}: そばの根拠 {p.axis_n}個(2個以上で○)。" + " / ".join(part(*q) for q in (("fib", "K31", "戻りの帯"), ("pat", "K33", "型の首"), ("flip", "K36", "役割の線")))
    far = [name for a, item, name in (("fib", "K31", "戻りの帯"), ("pat", "K33", "型の首"), ("flip", "K36", "役割の線")) if p[item] == OK and p["ax_" + a] == NG]
    sub = f"そば=入る値段から1時間足ATR {atr}pips 以内。" + (f"項目は○だが遠いので数えない: {'・'.join(far)}。" if far else "")
    save(fig, "K30", i, judge, sub, f"{side} {jst(T)} {gate.headline(sg, px, sl, tp)}")


def k33(X, i):
    d = X.d; T, sg, side, px, sl, tp = X.row(i); ans = X.I.at[i, "K33"]; pat = X.pattern(i, T, sg); why = X.why["K33"][i]
    tf = pat[0] if pat else "M15"
    fig = plt.figure(figsize=(16, 9))
    if pat:
        _tf, q, top = pat; n = d.n_at(tf, T); ia = int(np.searchsorted(d.end[tf], np.datetime64(q["a_t"], "ns")))
        ch = Chart(fig, [.05, .06, .93, .81], d, tf, T, max(60, n - ia + 25), "山(底)と首")
        got = X.neck_marks(ch, q, top, T); mine = top == (sg < 0)
        if ans == OK: judge = f"K33 ○: 入る向きの型「{q['name']}」がある。{got['text']}"
        elif not mine: judge = f"K33 ×: 見えるのは逆向きの型「{q['name']}」({'首は抜けた' if got['done'] else '首は未抜け'})。{side}の向きの首の型は無い"
        else: judge = f"K33 ×: 「{q['name']}」は候補。{got['text']}"
    else:
        ch = Chart(fig, [.05, .06, .93, .81], d, tf, T, 130, "首の型は引かれていない")
        judge = f"K33 ×: 二つの山(底)・三尊(逆三尊)が無い({side}の向き)"
    trade_lines(ch, px, sl, tp); ch.close()
    save(fig, "K33", i, judge, "表の理由の文: " + why.split(" / ")[0][:110], f"{side} {jst(T)} {gate.headline(sg, px, sl, tp)}")


def k34(X, i):
    d = X.d; T, sg, side, px, sl, tp = X.row(i); ans = X.I.at[i, "K34"]
    want = dict(re.findall(r"'(k34_\w+)': '([^']*)'", X.why["K34"][i])); found = None
    for tf in ("M5", "M15", "H1"):
        y = dict(time_utc=str(T), side=side, tf=tf)
        try: w = X.H.measure(d, y)
        except (AssertionError, KeyError): continue
        if f"{w['wick']:.2f}" == want.get("k34_wick_atr") and (want.get("k34_mid_body_atr") in ("", None) or f"{w['val']:.2f}" == want["k34_mid_body_atr"]):
            found = tf, w; break
    assert found, (i, want)
    tf, w = found; q, top = w["neck"], w["top"]; atr = w["atr"]; ia, ib = w["ia"], w["ib"]; word = "山" if top else "底"
    fig = plt.figure(figsize=(16, 9)); n = d.n_at(tf, T)
    ch = Chart(fig, [.05, .06, .93, .81], d, tf, T, max(50, n - ia + 22), f"2つの{word}の高さと、間の逆の振れ")
    X.neck_marks(ch, q, top, T)
    for j, v, k in ((ia, q["a_px"], 1), (ib, q["b_px"], 2)):
        ch.level(v, f"{word}{k}の高さ {v:.3f}", "#455a64", ":", 1.0)
    ch.ax.hlines(w["near"], ia - ch.a, ib - ch.a, color="#6a1b9a", lw=1.6); ch.right.append((w["near"], f"実体の端 {w['near']:.3f}", "#6a1b9a")); ch.need(w["near"])
    if w["far"] is not None:
        ch.ax.hlines(w["far"], ia - ch.a, ib - ch.a, color="#e65100", lw=1.6); ch.right.append((w["far"], f"間の終値の端 {w['far']:.3f}", "#e65100")); ch.need(w["far"])
        m = (ia + ib) / 2 - ch.a
        ch.ax.annotate("", (m, w["far"]), (m, w["near"]), arrowprops=dict(arrowstyle="<->", lw=1.8, color="black"))
    trade_lines(ch, px, sl, tp); ch.close()
    diff = abs(q["a_px"] - q["b_px"]); val = w["val"]
    judge = (f"K34 {ans}: 2つの{word}の差 {100 * diff:.1f}pips = ATRの{diff / atr:.2f}本(0.5以内が目安)、間の逆の振れ(実体の端→終値) "
             f"{'無し' if val is None else f'ATRの{val:.2f}本'}(0.5以上が目安)")
    sub = f"{TFJ[tf]}のATR {100 * atr:.1f}pips。ひげの長さ ATRの{w['wick']:.2f}本(記録だけ)。振れの測り方と0.5は AI の仮。"
    save(fig, "K34", i, judge, sub, f"{side} {jst(T)} {gate.headline(sg, px, sl, tp)}")


if __name__ == "__main__":
    kind = sys.argv[1]; ids = plan(kind); nums = [int(a) for a in sys.argv[2:]] or list(range(1, len(ids) + 1))
    print(kind, list(enumerate(ids, 1)))
    X = Ctx(); P = rd("step_dp_axes.csv.gz").set_index("id")
    for k in nums:
        if kind == "K30": k30(X, ids[k - 1], P)
        else: dict(K33=k33, K34=k34)[kind](X, ids[k - 1])
