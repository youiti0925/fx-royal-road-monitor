"""python -B draw.py gates A B | samples A B : pictures, seed-picked. Every chart ends at the decision bar; nothing after the entry is read. 実験."""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import v4                                                  # noqa: E402
from v4 import np, pd, JST, SEED, Z, upper, items, NAME, FLAGS, DTF, TRIG, KTF   # noqa: E402
import matplotlib; matplotlib.use("Agg")                   # noqa: E402,E702
import matplotlib.pyplot as plt                            # noqa: E402
from matplotlib import font_manager as fm                  # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/v4"
BLUE, RED, GOLD, PUR, GRN, GRAY, ORG = "#0044dd", "#c00000", "#8a6d00", "#7a00cc", "#007a00", "#666666", "#b86000"
TFJ = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足", D="日足", W="週足")
MARK = {True: "○", False: "×", None: "？"}
FOOT = "【実験・見本】結果は描いていません 観測専用 / READY通知不可 / 売買未使用"


# ---------------- chart helpers ----------------
class P:
    """one candle panel; x = bar index, bars closed at or before the decision time."""
    def __init__(self, ax, c, tf, T, n=150, pad=6, src=None):
        self.ax, self.c, self.tf = ax, c, tf
        if src is None: src = c.wbars[tf] if tf in ("D", "W") else c.X[tf]
        end = src.end.values.astype("datetime64[ns]")
        z = int(np.searchsorted(end, T, "right"))
        self.a = max(0, z - n); self.x = src.iloc[self.a:z].reset_index(drop=True); self.n = len(self.x)
        self.end = end[self.a:z]; self.full = src; self.z = z
        for k, (o, h, l, cl) in enumerate(zip(self.x.o, self.x.h, self.x.l, self.x.c)):
            col = "#1a9b8a" if cl >= o else "#e04848"
            ax.vlines(k, l, h, color=col, lw=1.1)
            ax.add_patch(plt.Rectangle((k - .35, min(o, cl)), .7, max(abs(cl - o), .002), color=col))
        self.right = self.n + pad
        ax.set_xlim(-1.5, self.right)
        self.ys = [float(self.x.l.min()), float(self.x.h.max())]
        step = max(1, self.n // 5)
        ax.set_xticks(range(0, self.n - step // 3, step))
        ax.set_xticklabels([f"{t.month}/{t.day}\n{t.hour:02d}:{t.minute:02d}" for t in self.x.t.iloc[:self.n - step // 3:step]], fontsize=13)
        ax.tick_params(axis="y", labelsize=13); ax.grid(alpha=.25)
        ax.set_title(TFJ[tf] + "(判断の時刻まで。日本時間)", fontsize=14, loc="left")
        self.labels = []

    def at(self, utc):
        return int(np.searchsorted(self.end, np.datetime64(utc, "ns"), "left"))

    def pos_jst(self, t):
        """x of the bar that starts at JST time t (negative = left of the window)."""
        k = int(self.full.t.searchsorted(pd.Timestamp(t), "right")) - 1
        return k - self.a

    def y(self, *v):
        self.ys += [float(q) for q in v]

    def hline(self, v, col, text="", ls="-", lw=2.0, x0=-1.5, see=True):
        self.ax.hlines(v, x0, self.right, color=col, lw=lw, ls=ls)
        if see: self.y(v)
        if text: self.labels.append((v, text, col))

    def band(self, lo, hi, col, text="", alpha=.13, see=True):
        self.ax.axhspan(lo, hi, color=col, alpha=alpha)
        if see: self.y(lo, hi)
        if text: self.labels.append(((lo + hi) / 2, text, col))

    def mark(self, k, col="#ffb000", text="", top=True):
        self.ax.axvspan(k - .5, k + .5, color=col, alpha=.3)
        if text:
            self.ax.annotate(text, (k, .985 if top else .015), xycoords=("data", "axes fraction"), ha="right" if k > self.n * .4 else "left",
                             va="top" if top else "bottom", fontsize=14, color="#333333", bbox=dict(fc="white", ec="none", alpha=.85, pad=1))

    def done(self, ylim=None):
        lo, hi = ylim or (min(self.ys), max(self.ys)); s = hi - lo
        self.ax.set_ylim(lo - .09 * s, hi + .12 * s)
        lo, hi = self.ax.get_ylim()
        lab = [q for q in self.labels if lo <= q[0] <= hi]                  # nothing off the chart is labelled
        if not lab: return
        gap = .062 * (hi - lo)
        lab.sort(key=lambda q: q[0])
        ys = [min(max(q[0], lo + gap / 2), hi - gap / 2) for q in lab]
        for _ in range(200):
            for i in range(1, len(ys)):
                d = gap - (ys[i] - ys[i - 1])
                if d > 0: ys[i - 1] -= d / 2; ys[i] += d / 2
            ys = [min(max(v, lo + gap / 2), hi - gap / 2) for v in ys]
        for (v, t, col), yy in zip(lab, ys):
            self.ax.annotate(t, xy=(1.0, min(max(v, lo), hi)), xycoords=("axes fraction", "data"), xytext=(1.015, yy), textcoords=("axes fraction", "data"),
                             fontsize=13.5, color=col, va="center", annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=.8))


class Mom:
    """one stored moment with its candidate and information."""
    def __init__(self, c, q, finder):
        self.c, self.q = c, q
        self.v = json.loads(q["info"]); self.r = finder(q)
        self.size, self.sg, self.k = q["size"], int(q["sg"]), int(q["k"])
        self.T = c.d.end["M5"][self.k]; self.line = float(q["line"]); self.buy = self.sg > 0

    def title(self):
        kinds = dict(flip="レジサポ転換", double="二つ底" if self.buy else "二つ天井", triple="三つ底" if self.buy else "三つ天井", hs="逆三尊" if self.buy else "三尊")
        return (f"{'大' if self.size == 'BIG' else '小'}・{'買い' if self.buy else '売り'}・{kinds[self.q['kind']]}  {self.q['time_jst']}(日本時間)  "
                f"入る値段 {self.v['entry']:.3f}")


def base_m5(p, m, zone=True, entry=True, levels=False):
    d, r, v = m.c.d, m.r, m.v
    if zone:
        p.ax.axhspan(m.line - Z, m.line + Z, color=BLUE, alpha=.12)
        p.hline(m.line, BLUE, f"線 {m.line:.3f}(帯±3pips)")
    bx = r["brk"] - p.a
    if 0 <= bx < p.n: p.mark(bx, PUR, "線を抜けた足", top=False)
    if entry:
        p.ax.plot(p.n, v["entry"], "*", ms=20, color="black", zorder=6); p.y(v["entry"])
    if levels:
        p.hline(v["stop"], RED, f"損切り {v['stop']:.3f}({v['stop_pips']}pips)", ls="--", x0=p.n - 25)
        p.hline(v["target"], GOLD, f"利確 {v['target']:.3f}({v['t_pips']}pips)", ls="-.", x0=p.n - 25)
    if r["type"] == "pattern":
        for nm, b, val in r["pts"]:
            x = b - p.a
            if 0 <= x < p.n:
                p.ax.plot(x, val, "o", ms=13, mfc="none", mec=BLUE, mew=2)
                up = (nm in ("neck", "N1", "N2")) == m.buy
                p.ax.annotate(dict(L1="1", L2="2", L3="3", neck="首", N1="首", N2="首", LS="左肩", head="頭", RS="右肩")[nm], (x, val), xytext=(0, 9 if up else -9),
                              textcoords="offset points", ha="center", va="bottom" if up else "top", fontsize=14, color=BLUE)


def m5_panel(ax, m, before=30, **kw):
    start = m.r["q"] if m.r["type"] == "pattern" else m.r["brk"]
    n = min(150, max(60, m.k - start + before))
    p = P(ax, m.c, "M5", m.T, n=n, pad=4)
    base_m5(p, m, **kw)
    return p


def draw_tline(p, m, tf, sg, col, label=True):
    t = m.c.tlines(tf, m.T)[sg]["line"]
    if not t: return None
    n_at = m.c.n_at(tf, m.T)
    p0, sl, s0, e = t["p0"], t["slope"], t["s0"], t["e"]
    for s0_, e_, sl_ in t["others"]:
        base = float(m.c.arr[tf][2 if sg > 0 else 1][s0_])
        xs = np.array([s0_, e_]); p.ax.plot(xs - p.a, base + sl_ * (xs - s0_), color=col, lw=.8, alpha=.3)
    xs = np.array([max(s0, p.a), n_at])
    p.ax.plot(xs - p.a, p0 + sl * (xs - s0), color=col, lw=2.2)
    for i in [s0, e] + t["touches"]:
        if i >= p.a:
            p.ax.plot(i - p.a, p0 + sl * (i - s0), "o" if i not in (s0, e) else "s", ms=9, mfc="none", mec=col, mew=1.8)
    p.y(t["now"])
    if label: p.labels.append((t["now"], f"斜めの{'支え' if sg > 0 else '抵抗'}線 {t['now']:.2f}\n(□両端 ○タッチ{len(t['touches'])}回)", col))
    return t


def swings_on(p, m, tf):
    st = m.c.struct(tf, m.T); prev = {}; done = []
    for kind, t, v in st["swings"]:
        x = p.pos_jst(t)
        tag = ("山" if kind > 0 else "谷")
        if kind in prev: tag += "↑" if v > prev[kind] else "↓"
        prev[kind] = v
        if 0 <= x < p.n:
            up = 8 if kind > 0 else -8
            near = sum(k_ == kind and abs(x - x_) < p.n * .09 for x_, k_ in done)          # second label close by goes further out
            done.append((x, kind))
            p.ax.annotate(tag, (x, v), xytext=(0, up + near * (18 if kind > 0 else -18)), textcoords="offset points", ha="center", va="bottom" if kind > 0 else "top", fontsize=15, color="black")
    return st


def leg_bars(m, tf, base):
    """bars needed so that the start of the wave is inside the chart (tf in D/H4/H1)."""
    n = int(np.searchsorted(m.c.tfend[tf], m.T, "right"))
    g = m.c.legof(tf, n)
    return min(900, max(base, n - g["s"] + 5))


def two(ax, m, tf):
    """top: the whole big wave (black line). bottom: the last 130 bars with the swing labels."""
    x0, y0, w, h = ax.get_position().bounds; ax.set_position([x0, y0 + .57 * h, w, .40 * h])
    low = ax.figure.add_axes([x0, y0, w, .47 * h])
    p = P(ax, m.c, tf, m.T, n=leg_bars(m, tf, 130)); leg_on(p, m, tf); p.hline(m.v["entry"], "black", "入る値段", ls=":"); p.done()
    q = P(low, m.c, tf, m.T, n=130); leg_on(q, m, tf); swings_on(q, m, tf); q.hline(m.v["entry"], "black", "入る値段", ls=":")
    q.done((float(q.x.l.min()), float(q.x.h.max())))
    ax.set_title(TFJ[tf] + ": 大きい波の全体(黒線)", fontsize=14, loc="left"); low.set_title(TFJ[tf] + ": 直近130本の山と谷", fontsize=14, loc="left")


def leg_on(p, m, tf):
    src = m.c.bars[tf] if tf in m.c.bars else None
    n = int(np.searchsorted(m.c.tfend[tf], m.T, "right"))
    g = m.c.legof(tf, n)
    xs, xe = g["s"] - p.a, g["e"] - p.a
    p.ax.plot([xs, xe], [g["S"], g["E"]], color="black", lw=2, alpha=.65)
    p.y(g["E"])
    return g


# ---------------- one panel per gate ----------------
def panel(ax, m, gate):
    """draws the thing the gate looks at; returns the text lines with the program's values."""
    c, v, r, q, sg, T = m.c, m.v, m.r, m.q, m.sg, m.T
    dtf = DTF[m.size]; ok = bool(q[gate]) if gate in q else None
    out = []
    if gate == "K03":
        p = m5_panel(ax, m, zone=True)
        p.right = p.n + 16; ax.set_xlim(-1.5, p.right)
        now = pd.Timestamp(T)
        ev = c.events[c.events.high & (c.events.utc >= now - pd.Timedelta("150min")) & (c.events.utc <= now + pd.Timedelta("75min"))]
        for t, typ in zip(ev.utc, ev.type):
            x = p.n - 1 + (t - now).total_seconds() / 300
            p.ax.axvspan(x - 12, min(x + 12, p.right), color=RED, alpha=.08); p.ax.axvline(x, color=RED, lw=2, ls="--")
            p.ax.annotate(f"{typ} {str(t + JST)[11:16]}", (min(max(x, 0), p.right - 1), .97), xycoords=("data", "axes fraction"), rotation=90, va="top", ha="right", fontsize=14, color=RED)
        p.done()
        k = v["k03"]
        out = [f"前後60分の高インパクト指標: {'/'.join(k['names']) if k['names'] else 'なし'}",
               ("直前の発表: " + (f"{k['before']}分前" if k['before'] is not None else "24時間内になし")) + " / 次の発表: " + (f"{k['after']}分後" if k['after'] is not None else "24時間内になし"),
               "表にあるのは FOMC・日銀・ECB・英中銀・米CPI・雇用統計・ISM だけ"]
    elif gate == "K05":
        p = P(ax, c, "D", T, n=200, src=c.X["D"])
        p.band(158, 162, RED, "介入警戒帯 158〜162円", .2)
        p.hline(v["entry"], "black", f"入る値段 {v['entry']:.2f}", ls=":")
        p.done()
        out = [f"買いで158円以上なら見送り。今は {v['entry']:.2f}({'買い' if sg > 0 else '売り'})",
               "開発期間の2年に158円以上の足は無い → 止めた例は無い", "要人発言のデータは無い(円の組は要注意の印)"]
    elif gate == "K06":
        p = P(ax, c, "H1", T, n=72)
        w0 = int((p.end <= T - np.timedelta64(24, "h")).sum())
        p.ax.axvspan(w0 - .5, p.n - .5, color=ORG, alpha=.1)
        W = p.x.iloc[w0:].reset_index(drop=True)
        best = (0., 0, 0)
        for j in range(len(W)):
            i = int(np.argmax(W.h.values[:j + 1])); f = W.h.iat[i] - W.l.iat[j]
            if f > best[0]: best = (f, i, j)
        f, i, j = best
        p.ax.annotate("", xy=(w0 + j, W.l.iat[j]), xytext=(w0 + i, W.h.iat[i]), arrowprops=dict(arrowstyle="->", color=RED, lw=3))
        p.hline(v["entry"], "black", "入る値段", ls=":")
        p.done()
        k = v["k06"]
        out = [f"24時間(橙)の一番大きい下げ {100 * f:.0f}pips = 4時間足ATR×{k['fall']}(ATR {k['atr']}pips)",
               f"ATR×3以上の急落なら入らない → 判定: {k['state']}", f"上げは ATR×{k['rise']}(急騰後の決まりは資料に無い。記録だけ)"]
    elif gate == "K08":
        d = v["dirs"]
        tf = "D"
        if not ok:
            tf = "D" if (d["D"]["leg"] == -sg or d["D"]["st"] == ("下" if sg > 0 else "上")) else "H4"
        two(ax, m, tf)
        arrow = {1: "上", -1: "下", 0: "決めない"}
        out = [f"日足: 波の向き={arrow[d['D']['leg']]} 形={d['D']['st']} / 4時間足: 波={arrow[d['H4']['leg']]} 形={d['H4']['st']}",
               f"{'買い' if sg > 0 else '売り'}。どちらかが逆なら見送り(黒線=波)"]
    elif gate in ("K14", "K15"):
        p = P(ax, c, dtf, T, n=120)
        leg_on(p, m, dtf); st = swings_on(p, m, dtf)
        lows = [s for s in st["swings"] if s[0] == -sg]
        if lows: p.hline(lows[-1][2], RED if gate == "K14" else GRAY, f"最後の{'押し安値' if sg > 0 else '戻り高値'} {lows[-1][2]:.2f}", ls="--")
        p.hline(v["entry"], "black", "入る値段", ls=":")
        p.done()
        d = v["dirs"][dtf]; arrow = {1: "上", -1: "下", 0: "決めない"}
        if gate == "K14":
            out = [f"{TFJ[dtf]}の形: {st['word']}({st['why']})", f"直近の終値 {p.x.c.iloc[-1]:.3f}。実体(終値)で割れて崩れた側と同じ向きなら見送り"]
        else:
            out = [f"{TFJ[dtf]}: 波の向き={arrow[d['leg']]} 形={d['st']} / 入る向き={'買い' if sg > 0 else '売り'}",
                   "波の向きが同じで、ダウの形が逆でなければ通す(M447/M450)"]
    elif gate == "K09":
        p = P(ax, c, "H4", T, n=110)
        for lo, hi, nm in dict.fromkeys(map(tuple, v["k09"]["reached"])):
            p.band(lo - .002, hi + .002, GRN, f"届いた: {nm} {lo:.2f}", .3)
        if not v["k09"]["reached"]:
            allz = []
            for tf in ("H4", "D"):
                allz += [(z["lo"], z["hi"]) for z in c.levels(tf, T)]
            near = sorted(dict.fromkeys((round(a, 2), round(b, 2)) for a, b in allz), key=lambda z: abs((z[0] + z[1]) / 2 - v["pb"]))[:3]
            for lo, hi in near: p.band(lo, hi, GRAY, f"帯 {lo:.2f}-{hi:.2f}", .25)
        p.hline(v["pb"], RED, f"戻りの先 {v['pb']:.3f}", ls="--")
        p.done()
        out = [f"戻りの先が上の足の帯/支え/フィボ帯(余白=4時間足ATR×0.25)に{'届いた' if ok else '届いていない'}",
               f"見た帯・線 {v['k09']['n']}本。届いた物: {len(v['k09']['reached'])}本"]
    elif gate == "K10":
        p = P(ax, c, "H4", T, n=90)
        k = v["k10"]; e = v["entry"]; A = k["atr_h1"] / 100
        p.band(min(e, e + sg * 3 * A), max(e, e + sg * 3 * A), ORG, f"この中に壁があれば見送り\n(1時間足ATR×3={300 * A:.0f}pips)", .2)
        if k["level"] and abs(k["level"][0] - e) < 2.0: p.hline(k["level"][0], PUR, f"{k['level'][1]} {k['level'][0]:.2f}", ls=(0, (2, 2)))
        p.hline(k["round"], GOLD, f"キリ番 {k['round']:.0f}", ls=(0, (6, 2)))
        p.hline(e, "black", f"入る値段 {e:.2f}", ls=":")
        p.done()
        out = [f"山谷の壁まで ATR×{k['lvl_atr'] if k['lvl_atr'] is not None else 'なし'} / キリ番まで ATR×{k['rn_atr']}", "どちらかが3以内なら見送り(どの足のATRかはAIの仮定)"]
    elif gate == "K23":
        tf = r["line_tf"] if r["line_tf"] != "M5" else "M15"
        p = P(ax, c, tf, T, n=230 if tf == "H1" else 300)
        p.band(m.line - Z, m.line + Z, BLUE, f"線 {m.line:.3f}", .25)
        k = v["k23"]
        for t in k["times"]:
            x = p.pos_jst(t)
            if 0 <= x < p.n: p.ax.plot(x, m.line, "o", ms=13, mfc="none", mec="black", mew=2)
        rn = round(m.line); p.hline(rn, GOLD, f"キリ番 {rn}", ls="--", see=abs(rn - m.line) < .8)
        p.done()
        x0, y0, w, h = ax.get_position().bounds; ax.set_position([x0, y0, w, .47 * h])
        top = ax.figure.add_axes([x0, y0 + .57 * h, w, .40 * h])
        t4 = P(top, c, "H4", T, n=200)
        t4.band(m.line - .25 * float(c.X["atr"]["H4"][c.n_at("H4", T) - 1]), m.line + .25 * float(c.X["atr"]["H4"][c.n_at("H4", T) - 1]), BLUE, "線±4時間足ATR×0.25", .2)
        piv = [(j, pr) for pr, j in upper.pivots_k(c.bars_("H4", c.n_at("H4", T), 600), 2)] if False else []
        src = c.bars_("H4", c.n_at("H4", T), 600)
        for pr, _ in upper.pivots_k(src, 2):
            if abs(pr - m.line) <= .25 * float(c.X["atr"]["H4"][c.n_at("H4", T) - 1]):
                for t_, hi_, lo_ in zip(src.t, src.h, src.l):
                    if abs(hi_ - pr) < 1e-9 or abs(lo_ - pr) < 1e-9:
                        x = t4.pos_jst(t_)
                        if 0 <= x < t4.n: t4.ax.plot(x, pr, "o", ms=12, mfc="none", mec=RED, mew=2)
        t4.done()
        top.set_title("4時間足: ①の確認(赤丸=線と重なる山谷)", fontsize=14, loc="left")
        out = [f"①4時間足の山谷と重なる {MARK[k['f1']]}  ②3回以上止まった {MARK[k['f2']]}({k['touches']}回。丸は直近6回まで)",
               f"③キリ番から20pips以内 {MARK[k['f3']]}  ④抜けた回数3回未満 {MARK[k['f4']]}({k['breaks']}回/10日)", "4つ全部○で線を使う"]
    elif gate == "K24":
        p = m5_panel(ax, m)
        p.mark(p.n - 1, "#ffb000", "反転の足" if q["retest"] else "抜けの次の足", top=True)
        p.done()
        out = ["線まで戻って、反転の足(向きの色で、帯に触れて線の向こう側で閉じる)が出た" if q["retest"] else "線に戻らず、抜けた直後に入る形(帯も反転の足も待っていない)",
               f"入る値段は線から {v['dist']}pips"]
    elif gate == "K25":
        p = P(ax, c, dtf, T, n=100)
        pts = v["k25"]["pts"]
        if pts:
            for key, col in (("upper", PUR), ("lower", GRN)):
                t1, p1, t2, p2 = pts[key]
                x1, x2 = p.pos_jst(t1), p.pos_jst(t2)
                sl = (p2 - p1) / max(1, x2 - x1)
                xs = np.array([max(0, x1), p.n])
                p.ax.plot(xs, p1 + sl * (xs - x1), color=col, lw=2.4)
                p.labels.append((p1 + sl * (p.n - x1), "上の線" if key == "upper" else "下の線", col))
        p.hline(v["entry"], "black", "入る値段", ls=":")
        p.done((float(p.x.l.min()), float(p.x.h.max())))
        out = [f"直近2つの山を結ぶ線と、2つの谷を結ぶ線。狭まる形の中にいる: {'はい → 見送り' if not ok else 'いいえ'}"]
    elif gate == "K27":
        p = P(ax, c, "M5", c.d.end["M5"][r["brk"] + 1], n=60, pad=4)
        base_m5(p, m, entry=False)
        b = r["brk"] - p.a
        w = p.x.iloc[max(0, b - 12):b]
        p.ax.add_patch(plt.Rectangle((b - 12.5, w.l.min()), 12, w.h.max() - w.l.min(), fill=False, ec=ORG, lw=2.5))
        p.ax.annotate("橙の枠=抜ける前の12本", (.02, .965), xycoords="axes fraction", ha="left", va="top", fontsize=14, color=ORG, bbox=dict(fc="white", ec="none", alpha=.85, pad=1))
        p.done()
        k = v["k27"]
        out = [f"①ためこみ({'安値切り上げ' if m.buy else '高値切り下げ'}・値幅が広がらない・線の近く) {MARK[k['build']]}",
               f"②上の足({TFJ[KTF[m.size]]})が同じ向き {MARK[k['htf']]}  ③線の先に損切り {MARK[k['stops']]}(線が山谷なので常に○)"]
    elif gate == "K28":
        p = P(ax, c, "M5", c.d.end["M5"][r["brk"] + 1], n=50, pad=4)
        base_m5(p, m, entry=False)
        lv = m.line + sg * .3 * float(c.d.a[r["brk"]])
        p.hline(lv, RED, f"線の先0.3ATR {lv:.3f}", ls="--", x0=r["brk"] - p.a - 8)
        p.done()
        k = v["k28"]
        out = [f"抜けた足の終値は線の先 ATR×{k['atr']}(0.3以上が必要) / 次の足も先へ {MARK[k['next']]}"]
    elif gate in ("K30", "K31", "K36"):
        k = v["k30"]
        tf = "H1" if gate == "K36" else "M5"
        if gate == "K36":
            t36 = r["line_tf"] if r["line_tf"] != "M5" else "M15"
            p = P(ax, c, t36, T, n=200)
            p.band(m.line - Z, m.line + Z, BLUE, f"線 {m.line:.3f}", .25)
            for t in v["k23"]["times"]:
                x = p.pos_jst(t)
                if 0 <= x < p.n: p.ax.plot(x, m.line, "o", ms=13, mfc="none", mec="black", mew=2)
            bx = int((p.end <= c.d.end["M5"][r["brk"]]).sum())
            p.mark(min(bx, p.n - 1), PUR, "抜けた所", top=False)
            p.done()
            out = [f"前に止まった {v['k23']['touches']}回(2回以上が必要。丸は直近6回まで) / 強く抜けた(実体ATR×1以上) {MARK[k['strong']]}",
                   f"戻ってきて役割が入れ替わった {MARK[bool(q['retest'])]} → 軸C {MARK[k['C']]}"]
        else:
            if v["F"] is not None:
                p = P(ax, c, dtf, T, n=leg_bars(m, dtf, 110))
                leg_on(p, m, dtf)
                lo_, hi_ = k["band"]
                p.band(lo_, hi_, GRN, f"フィボ50〜61.8%\n{lo_:.2f}〜{hi_:.2f}", .25)
                p.hline(v["S"], GRAY, f"波の始まり {v['S']:.2f}(100%)", ls=":")
                p.hline(v["F"], GRAY, f"波の端 {v['F']:.2f}(0%)", ls=":")
            else:
                p = P(ax, c, "H1", T, n=110)
            p.band(m.line - Z, m.line + Z, BLUE, f"線 {m.line:.3f}", .35)
            p.hline(v["pb"], RED, f"戻りの先 {v['pb']:.3f}", ls="--")
            p.done()
            if gate == "K30" and r["type"] == "pattern" and k["B"]:
                x0, y0, w, h = ax.get_position().bounds; ax.set_position([x0, y0 + .57 * h, w, .40 * h])
                low = ax.figure.add_axes([x0, y0, w, .47 * h])
                q_ = m5_panel(low, m, before=20); q_.done(); low.set_title("5分足: Bの型と首の抜け", fontsize=14, loc="left")
            pat = k["pat"]
            names = dict(double="二つ底" if m.buy else "二つ天井", triple="三つ底" if m.buy else "三つ天井", hs="逆三尊" if m.buy else "三尊", flip="レジサポ転換")
            dep = f"戻り {v['depth']}%" if v["depth"] is not None else "波の向きが入る向きと合わず、フィボは引けない"
            out = [f"A フィボ帯まで戻り線も近い {MARK[k['A']]}({dep})",
                   f"B 首を抜けた反転の型 {MARK[k['B']]}" + (f"({names[pat['kind']]} 首 {pat['line']:.2f} {pat['brk'][5:]})" if pat else ""),
                   f"C レジサポ転換 {MARK[k['C']]}  → {k['n']}つ(2つ以上で通す)"]
    elif gate in ("K33", "K34"):
        p = m5_panel(ax, m, before=25, zone=True, entry=gate != "K33" or ok)
        p.done()
        if gate == "K33":
            out = [f"首の線を実体で抜けた(0.3ATR+次の足) {MARK[ok]}  抜け幅 ATR×{v['k28']['atr']}", "抜けていない型は、型として数えない"]
        else:
            out = [f"2つの{'底' if m.buy else '天井'}の差 = ATR×{r['diff']:.2f}(0.5以内が必要)"]
    elif gate == "K40":
        p = m5_panel(ax, m, before=20)
        zones, _ = v4.zones_at(c, T, m.k, sg, dtf)
        tol = .25 * float(c.X["atr"]["H4"][c.n_at("H4", T) - 1])
        k = v["k40"]
        if k["hits"]:
            tfn, _, znm = k["hits"][0]
            bar = c.cand("M5" if tfn == "5分足" else "M15", T)
            lo, hi, _ = next(z for z in zones if z[2] == znm and bar["l"] <= z[1] + tol and bar["h"] >= z[0] - tol)
            p.band(lo - tol, hi + tol, GRN, f"{znm} {lo:.2f}〜{hi:.2f}\n(緑は余白込みの幅)", .2, see=hi - lo < .6)
        p.mark(p.n - 1, "#ffb000", "判断の足", top=True)
        p.done()
        k = v["k40"]
        out = [f"5分足の型: {'・'.join(k['c5']) or '名前なし'} / 15分足: {'・'.join(k['c15']) or '名前なし'}",
               f"上の足の帯の中の反転の足: " + (f"{k['hits'][0][0]} {k['hits'][0][1]}({k['hits'][0][2]})" if k["hits"] else "なし")]
    elif gate == "K42":
        p = m5_panel(ax, m, before=15)
        if v["k42"]["bar"]:
            x = p.pos_jst(v["k42"]["bar"]) - 1
            p.mark(x, GRN, "確認足", top=True)
        p.done()
        out = [f"抜けてから判断までの間の、向きの足の実体の最大 = ATR×{v['k42']['best']}(1.0以上が必要、逆の長いヒゲは不可)",
               f"確認足: {v['k42']['bar'] or 'なし'}"]
    elif gate == "K43":
        p = m5_panel(ax, m, before=12)
        i, k_ = r["brk"], m.k
        ext = c.d.h if m.buy else c.d.l; back = c.d.l if m.buy else c.d.h
        peak = i + int(np.argmax(sg * ext[i:k_]))
        low = float((back[peak + 1:k_ + 1].min() if m.buy else back[peak + 1:k_ + 1].max())) if peak < k_ else float(back[k_])
        p.ax.annotate("", xy=(peak - p.a, low), xytext=(peak - p.a, ext[peak]), arrowprops=dict(arrowstyle="<->", color=RED, lw=2.5))
        p.done()
        k = v["k43"]
        out = [f"入り方: {'戻り(retest)' if k['strategy'] == 'retest' else '抜け(breakout)'}",
               f"戻りの深さ(赤い矢印) = 5分足ATR×{k['depth']}(0.3〜1.0が必要) / 戻り{k['returns']}回(1〜2回)",
               f"別の読み方(線をどれだけ割り込んだか) ATR×{k['below']}"]
    elif gate == "K45":
        tf = TRIG[m.size]
        p = P(ax, c, tf, T, n=90)
        n = c.n_at(tf, T); x = c.bars_(tf, n, 600); I = items.indicators(x)
        for key, col, ls in (("up", PUR, "-"), ("s20", GRAY, "--"), ("dn", PUR, "-")):
            ys = I[key].iloc[-p.n:].values
            p.ax.plot(np.arange(p.n), ys, color=col, lw=1.6, ls=ls); p.y(np.nanmin(ys), np.nanmax(ys))
        p.done()
        k = v["k45"]
        w = I["width"].iloc[-120:]
        out = [f"ボリンジャー(20本2σ)の幅は直近120本の下から{100 * float((w < w.iat[-1]).mean()):.0f}%  状態={k['state']}",
               f"20%以下=スクイーズ → 待つ / RSI {k['rsi']} MACD {k['macd']}"]
    elif gate in ("K48", "K49", "K50"):
        p = m5_panel(ax, m, before=25, levels=False)
        p.done()
        if gate == "K48":
            e = v["k47"]; a = list(e.items())
            out = ["8項目: " + "  ".join(f"{k}{x}" for k, x in a[:4]), "       " + "  ".join(f"{k}{x}" for k, x in a[4:]),
                   f"×が {sum(x == '×' for x in e.values())}個(1個でもあれば見送り)"]
        elif gate == "K49":
            a = v["k49"]
            out = ["5軸: " + "  ".join(f"{k}{x}" for k, x in a["axes"].items()), f"○は {a['n']}/5(2以下は見送り)"]
        else:
            a = v["k50"]
            nm = dict(q1="①ダウ明確", q2="②支える線", q3="③上下一致", q4="④平均線(記録)", q5="⑤値動き", q6="⑥損切り点")
            out = ["  ".join(f"{nm[k]}{a[k]}" for k in ("q1", "q2", "q3")), "  ".join(f"{nm[k]}{a[k]}" for k in ("q4", "q5", "q6")), "④以外が全部○でなければ待つ"]
    elif gate == "K56":
        p = m5_panel(ax, m, before=30, levels=True)
        p.done()
        out = [f"損切り {v['stop_pips']}pips / 利確 {v['t_pips']}pips({v['tname']}) → RR {v['rr']}(2.0以上が必要)"]
    elif gate in ("K17", "K20"):
        tf = dtf
        p = P(ax, c, tf, T, n=215)
        a = draw_tline(p, m, tf, sg, GRN); b = draw_tline(p, m, tf, -sg, PUR)
        p.hline(v["entry"], "black", "入る値段", ls=":")
        p.done()
        k = v["k20"][tf]
        out = [f"持ち主の決まり(期間の最安値/最高値から・両端20本以上・両端除き2回タッチ): {k['owner']}本",
               f"両端の間を実体が割らない物(AIの追加条件): {k['kept']}本 → この条件で消えた {k['owner'] - k['kept']}本",
               f"描くのは右の端の後も割れていない線だけ(太線=一番急)。進む先の斜め線: {'なし' if not v['opp_tl'] else format(v['opp_tl'][0], '.3f')}"]
    elif gate == "K22":
        tf = v["opp_tl"][1] if v["opp_tl"] else dtf
        p = P(ax, c, tf, T, n=215)
        draw_tline(p, m, tf, sg, GRN); draw_tline(p, m, tf, -sg, PUR)
        p.hline(v["entry"], "black", "入る値段", ls=":")
        p.hline(v["target"], GOLD, f"利確 {v['target']:.2f}", ls="-.")
        p.done()
        out = [f"入る値段と利確の間に逆向きの斜め線がある: {'はい(' + format(v['opp_tl'][0], '.3f') + ') → 8項目の支え抵抗が×' if v['opp_tl'] else 'いいえ'}",
               "斜め線は、支え(K09の帯)・進路の邪魔(K48)・5軸のライン(K49)に使う"]
    elif gate == "K18":
        p = P(ax, c, dtf, T, n=215)
        t = draw_tline(p, m, dtf, sg, GRN) or {}
        u = draw_tline(p, m, dtf, -sg, PUR) or {}
        p.done()
        out = [f"割れていない線が複数ある時は一番急な線だけ使う(太線)。薄い線=使わない候補 {len(t.get('others', [])) + len(u.get('others', []))}本",
               "窓は長い順(210→120→60本)。最初に線がある窓を使う"]
    elif gate == "K07":
        fig = ax.figure; ax.remove()
        arrow = {1: "上", -1: "下", 0: "決めない", None: "-"}
        d = v["dirs"]
        for tf, box, n in (("W", [.035, .57, .40, .30], 110), ("D", [.53, .57, .40, .30], 130), ("H4", [.035, .185, .40, .30], 130), ("H1", [.53, .185, .40, .30], 130)):
            a_ = fig.add_axes(box)
            p = P(a_, c, tf, T, n=n)
            swings_on(p, m, tf); p.done()
            leg = d[tf]["leg"]
            a_.set_title(f"{TFJ[tf]}: 形={d[tf]['st']}" + (f" / 波={arrow[leg]}" if tf != "W" else ""), fontsize=16, loc="left")
        out = ["週足→日足→4時間足→1時間足の順に、全部の足の答えを残す(分からない時は「決めない」)"]
    elif gate == "K01":
        p = P(ax, c, "D", T, n=60, src=c.X["D"]); p.done()
        k = v["k01"]
        out = [f"米10年−日10年の金利差 {k['gap']} / 20日変化 {k['ch']} → {'味方 ○' if k['value'] == 'yes' else '逆 ×' if k['value'] == 'no' else '？'}",
               f"米中銀の直近: {k['fomc']} / S&P500 20日 {k['spx']}%", "日銀の姿勢・要人発言・通貨の強さ: 集めていない"]
    return out


GATE_PICS = ["K18", "K22", "K41", "K03", "K05", "K06", "K08", "K09", "K10", "K14", "K15", "K23", "K24", "K25", "K27", "K28", "K30", "K33", "K34", "K40", "K42", "K43",
             "K45", "K48", "K49", "K50", "K56", "K17", "K20", "K31", "K36", "K07", "K01"]
DEF_TEXT = dict(K17="斜め線の決まり(K17/K18/K22)", K20="持ち主の線を消していないか(K20)", K31="フィボの引き方(K31)", K36="レジサポ転換の線(K36)",
                K07="上の足から順に向きを記録(K07)", K18="一番急な線だけ残す(K18)", K22="斜め線を引いて使う(K22)", K01="ファンダの大きな向き(K01/K02)")


def pick(A, gate, want):
    """seed-picked moment for 通った(True) / 止めた(False). -> row or None"""
    B = A[A.A_time.astype(bool) & A.A_geo.astype(bool)]
    if gate == "K22":
        B = B[(B.retest == 1) & (B.has_opp != want)]
        B = B.sort_values(["time_utc", "size", "cid", "k"])
        return B.iloc[int(np.random.default_rng([SEED, 22, int(want)]).integers(len(B)))] if len(B) else None
    flag = dict(K17=None, K20=None, K31="ax_A", K36="ax_C", K07=None, K01=None).get(gate, gate)
    if gate != "K24": B = B[B.retest == 1]
    if gate == "K05": B = B[B.time_utc >= "2022-09"]
    if gate == "K33": B = A[(A.type == "pattern") & (A.retest == 1)]
    if gate == "K34": B = B[(B.type == "pattern") & (B.kind == "double")]
    if gate in ("K23", "K36"): B = B[B.type == "flip"]
    if gate in ("K17", "K20"):
        tl = B.has_tl
        B = B[tl] if want else B[~tl]
    elif gate in ("K07", "K01"):
        if not want: return None
    else:
        B = B[B[flag].astype(bool) == want]
    if not len(B): return None
    B = B.sort_values(["time_utc", "size", "cid", "k"])
    rng = np.random.default_rng([SEED, int(gate[1:]), int(want)])
    return B.iloc[int(rng.integers(len(B)))]


class Finder:
    def __init__(self, c):
        self.c = c; self.flips = None; self.pats = {}

    def __call__(self, q):
        if q["type"] == "flip":
            if self.flips is None:
                self.flips = {r["cid"]: r for r in v4.flip_cands(self.c, "H1") + v4.flip_cands(self.c, "M15")}
            return self.flips[q["cid"]]
        b = int(q["brk"])
        for r in v4.pattern_cands(self.c, max(0, b - 400), min(b + v4.LIFE, self.c.d.n)):
            if r["cid"] == q["cid"] and r["brk"] == b: return r
        raise KeyError(q["cid"])


def load_moments():
    A = v4.read_moments()
    I = [json.loads(x) for x in A["info"]]
    A["ax_A"] = [x["k30"]["A"] for x in I]; A["ax_C"] = [x["k30"]["C"] for x in I]
    A["has_opp"] = [bool(x["opp_tl"]) for x in I]
    A["has_tl"] = [bool(x["tl"][DTF[s]]["1"] or x["tl"][DTF[s]]["-1"]) for x, s in zip(I, A["size"])]
    return A


def several_lines(c, A, finder):
    """K18: seed-ordered retest moments, the first where an unused unbroken line exists beside the used one."""
    B = A[(A.retest == 1) & A.A_time.astype(bool) & A.has_tl].sort_values(["time_utc", "size", "cid", "k"])
    for j in np.random.default_rng([SEED, 18]).permutation(len(B))[:400]:
        q = B.iloc[int(j)]; T = c.d.end["M5"][int(q.k)]; t = c.tlines(DTF[q["size"]], T)
        if any(t[s]["line"] and t[s]["line"]["others"] for s in (1, -1)): return q


def candle_sheet(c):
    """K41: one seed-picked real 5-minute bar for each recognised candle type, with the definition."""
    x = c.X["M5"]; a = items.atr(x)
    kinds = [("ピンバー", "ヒゲがATR×0.5以上で実体の2倍以上・反対のヒゲの2倍以上", ("下ヒゲピンバー", "上ヒゲピンバー")),
             ("包み足", "前の足と逆の色で実体が前の実体を全部包み、ATR×0.5以上", ("陽の包み足", "陰の包み足")),
             ("はらみ足", "高値・安値が前の足の実体の中", ("はらみ足",)),
             ("大陽線/大陰線", "実体がATR×2以上", ("大陽線", "大陰線")),
             ("確認サイズ", "実体がATR×1以上2未満", ("陽の確認サイズ", "陰の確認サイズ")),
             ("長いヒゲ", "片側のヒゲが実体より長くATR×0.5以上(ピンバー以外)", ("長い上ヒゲ", "長い下ヒゲ"))]
    fig = plt.figure(figsize=(26, 15))
    fig.text(.008, .965, "K41 認識するローソク足と定義", fontsize=26, fontweight="bold")
    order = np.random.default_rng([SEED, 41]).permutation(np.arange(300, len(x)))
    record = []
    for n, (name, text, keys) in enumerate(kinds):
        i = next(int(j) for j in order if set(items.candle(x, int(j), a)["names"]) & set(keys))
        k = items.candle(x, i, a)
        col, row = n % 3, n // 3
        ax = fig.add_axes([.035 + .325 * col, .57 - .45 * row, .29, .31])
        p = P(ax, c, "M5", x.end.values.astype("datetime64[ns]")[i], n=14, pad=1)
        p.mark(p.n - 1, "#ffb000"); p.done()
        ax.set_title(f"{name}  {str(x.t.iat[i])[:16]}(日本時間)", fontsize=17, loc="left")
        value = f"この足: {'・'.join(k['names'])} 実体ATR×{k['body']:.2f} 上ヒゲ{k['uw']:.2f} 下ヒゲ{k['lw']:.2f}"
        fig.text(.012 + .325 * col, .515 - .45 * row, text, fontsize=16)
        fig.text(.012 + .325 * col, .485 - .45 * row, value, fontsize=15)
        record.append(dict(item="K41", side=name, value=value, picture="gate_K41.png"))
    fig.text(.008, .012, FOOT, fontsize=15)
    fig.savefig(OUT / "gate_K41.png", dpi=65); plt.close(fig)
    return record


def gate_sheet(c, A, finder, gate):
    if gate == "K41": return candle_sheet(c)
    fig = plt.figure(figsize=(26, 13.5))
    head = DEF_TEXT.get(gate, f"{gate} {NAME.get(gate, '')}")
    fig.text(.008, .965, head, fontsize=26, fontweight="bold")
    labels = dict(K17=("線が引けた", "引ける線が無い"), K20=("線がある場面", "線が無い場面"), K07=("記録の例", ""), K01=("記録の例", ""), K18=("複数ある例", ""), K22=("邪魔な斜め線が無い", "邪魔な斜め線がある"),
                  K31=("軸Aが○", "軸Aが×"), K36=("軸Cが○", "軸Cが×")).get(gate, ("通った例", "止めた例"))
    record = []
    for side, want in enumerate((True, False)):
        x0 = .035 + .5 * side
        q = (several_lines(c, A, finder) if want else None) if gate == "K18" else pick(A, gate, want)
        if q is None:
            if labels[side]:
                why = {"K05": "開発の2年(2022-02〜2024-01)は158円に届かないので、止めた例がありません。"}.get(gate, "この条件に当てはまる場面がありません。")
                fig.text(x0, .86, f"{labels[side]}: なし", fontsize=22, color=RED, fontweight="bold"); fig.text(x0, .81, why, fontsize=19)
                record.append(dict(item=gate, side=labels[side], value="例なし", picture=""))
            continue
        m = Mom(c, q, finder)
        fig.text(x0 - .025, .915, f"【{labels[side]}】 {m.title()}", fontsize=19, fontweight="bold", color=GRN if want else RED)
        ax = fig.add_axes([x0, .285, .345, .59])
        lines = panel(ax, m, gate)
        for i, t in enumerate(lines):
            fig.text(x0 - .025, (.11 if gate == "K07" else .205) - .042 * i, t, fontsize=18)
        record.append(dict(item=gate, side=labels[side], value=" / ".join(lines), moment=f"{q['size']} {q['cid']} {q['time_jst']}", picture=f"gate_{gate}.png"))
    fig.text(.008, .012, FOOT, fontsize=15)
    fig.savefig(OUT / f"gate_{gate}.png", dpi=65); plt.close(fig)
    return record


# ---------------- full sample sheets ----------------
def all45(c, m):
    """-> [(id, mark, short text)] in CORE order."""
    q, v, r = m.q, m.v, m.r
    g = lambda k: MARK[bool(q[k])]
    d = v["dirs"]; a = {1: "上", -1: "下", 0: "決めない"}; dtf = DTF[m.size]
    k30, k23, k43 = v["k30"], v["k23"], v["k43"]
    x6 = [v["k50"][k] for k in ("q1", "q2", "q3", "q5", "q6")]
    tl = v["tl"][dtf]; k20 = v["k20"][dtf]
    has = [s for s in ("1", "-1") if tl[s]]
    fund = {"yes": "○", "no": "×", "unknown": "？"}[v["k01"]["value"]]
    w = lambda s: "レンジ" if s.startswith("レンジ") else s
    out = [
        ("K01", fund, f"金利差20日変化 {v['k01']['ch']}(中銀姿勢・通貨の強さは無し)"),
        ("K02", "？", "予定表に PCE・GDP・要人発言・日本の指標が無い"),
        ("K03", g("K03"), "指標 前後60分: " + ("/".join(v["k03"]["names"]) or "表の中には無し")),
        ("K05", g("K05"), f"158円帯 {'の中' if not q['K05'] else 'の外'}(要人発言のデータ無し)"),
        ("K06", g("K06"), f"24時間の下げ 4HのATR×{v['k06']['fall']}"),
        ("K07", "○", f"週={w(d['W']['st'])} 日={w(d['D']['st'])} 4H={w(d['H4']['st'])} 1H={w(d['H1']['st'])}"),
        ("K08", g("K08"), f"日足の波{a[d['D']['leg']]}・4Hの波{a[d['H4']['leg']]}が逆でないか"),
        ("K09", g("K09"), "上の足の帯まで戻った: " + (v["k09"]["reached"][0][2] if v["k09"]["reached"] else "届いていない")),
        ("K10", g("K10"), f"壁 ATR×{v['k10']['lvl_atr']}・キリ番 ×{v['k10']['rn_atr']}(3超が必要)"),
        ("K13", "○", f"山谷で分類: {TFJ[dtf]}は「{w(d[dtf]['st'])}」"),
        ("K14", g("K14"), f"入る側の{'押し安値' if m.buy else '戻り高値'}を実体で{'割っていない' if q['K14'] else '割った'}"),
        ("K15", g("K15"), f"{TFJ[dtf]}の波={a[d[dtf]['leg']]}・形={w(d[dtf]['st'])} と {'買い' if m.buy else '売り'}"),
        ("K17", "○" if has else "×", "斜め線(持ち主の決まり) " + (f"{len(has)}本" if has else "引ける線無し")),
        ("K18", "○" if has else "？", "一番急な割れていない線だけ残す"),
        ("K20", "×" if k20["owner"] > k20["kept"] else "○", f"持ち主の線 {k20['owner']}本→追加条件後 {k20['kept']}本"),
        ("K22", "×" if v["opp_tl"] else "○", "進む先の斜め線 " + (f"あり {v['opp_tl'][0]}" if v["opp_tl"] else "無し")),
        ("K23", g("K23"), f"横線4条件 {MARK[k23['f1']]}{MARK[k23['f2']]}{MARK[k23['f3']]}{MARK[k23['f4']]}(上足/3回/キリ番/抜け)"),
        ("K24", g("K24"), "帯まで戻って反転の足" if q["retest"] else "戻りを待たない抜けの入り"),
        ("K25", g("K25"), "収束の形の中にいない" if q["K25"] else "狭まる形(収束)の中にいる"),
        ("K27", g("K27"), f"抜けの3印 {MARK[v['k27']['build']]}{MARK[v['k27']['htf']]}{MARK[v['k27']['stops']]}(ため/上足/損切り)"),
        ("K28", g("K28"), f"実体で抜け ATR×{v['k28']['atr']}・次の足 {MARK[v['k28']['next']]}"),
        ("K29", "○" if k30["n"] == 3 else "×", f"3軸 A{MARK[k30['A']]} B{MARK[k30['B']]} C{MARK[k30['C']]}"),
        ("K30", g("K30"), f"軸は{k30['n']}つ(2つ以上で通す)"),
        ("K31", MARK[k30["A"]], f"フィボ50〜61.8%: 戻り {v['depth'] if v['depth'] is not None else '-'}%"),
        ("K33", g("K33"), "型は首の実体抜けで成立" if r["type"] == "pattern" else "型の入りではない(対象外)"),
        ("K34", g("K34"), f"二つの差 ATR×{r['diff']:.2f}(0.5以内)" if r.get("kind") == "double" else "二つ底/天井ではない(対象外)"),
        ("K36", MARK[k30["C"]], f"前に{k23['touches']}回止まる・強抜け{MARK[k30['strong']]}・戻り{MARK[bool(q['retest'])]}"),
        ("K38", "？", "旗・三角・ウェッジは認識できない"),
        ("K39", "？", "形は絵に点で表示。所有者の確認は未"),
        ("K40", g("K40"), "帯の中の反転の足: " + (v["k40"]["hits"][0][1] if v["k40"]["hits"] else "無し")),
        ("K41", "○" if v["k40"]["c5"] else "×", "5分足の型: " + ("・".join(v["k40"]["c5"]) or "名前無し")),
        ("K42", g("K42"), f"確認足 実体の最大 ATR×{v['k42']['best']}(1以上)"),
        ("K43", g("K43"), f"戻り 深さATR×{k43['depth']}・{k43['returns']}回" if q["retest"] else "抜けの入り(breakout)"),
        ("K44", "○", "指標は見送りにだけ使う。向きは決めない"),
        ("K45", g("K45"), f"{TFJ[v['k45']['tf']]} 状態={v['k45']['state']}(スクイーズは待つ)"),
        ("K47", "○", "8項目 " + "".join(v["k47"].values()) + "(順: 上/ダウ/支/型/足/指/金/壁)"),
        ("K48", g("K48"), f"8項目の×が{sum(x == '×' for x in v['k47'].values())}個(0が必要)"),
        ("K49", g("K49"), f"5軸の○ {v['k49']['n']}/5(3以上)"),
        ("K50", g("K50"), f"6問(④を除く) {''.join(x6)}"),
        ("K52", "○", "損切り・利確は入る前に決めて表に保存"),
        ("K53", "○", "損切りは抜けた後の戻りの先・帯の端" + ("・型の端" if r["type"] == "pattern" else "") + "の外"),
        ("K54", "○", "値段の形が基準(固定幅・ATRだけではない)"),
        ("K56", g("K56"), f"RR {v['rr']}(2以上)"),
        ("K57", "○", f"利確は {v['tname']}"),
        ("K59", "？", "振り返り表は用紙だけ(結果の後に書く)"),
    ]
    assert len(out) == 45
    return out


def sample(c, m, n, failed):
    v, sg = m.v, m.sg; dtf = DTF[m.size]
    fig = plt.figure(figsize=(33, 20))
    status = "入る" if not failed else "見送り"
    fig.text(.008, .972, f"見本{n}【{status}】 {m.title()}", fontsize=27, fontweight="bold", color=GRN if not failed else RED)
    fig.text(.008, .945, (f"止めた項目({len(failed)}個): " + "  ".join(f"{k} {NAME[k]}" for k in failed)) if failed else "全部の門を通った", fontsize=18, color=RED)
    ax = fig.add_axes([.028, .50, .50, .41])
    p = m5_panel(ax, m, before=40, levels=True); p.mark(p.n - 1, "#ffb000", "判断の足", top=True); p.done()
    ax2 = fig.add_axes([.028, .055, .235, .37])
    q2 = P(ax2, c, dtf, m.T, n=140)
    leg_on(q2, m, dtf); swings_on(q2, m, dtf)
    draw_tline(q2, m, dtf, sg, GRN, False); draw_tline(q2, m, dtf, -sg, PUR, False)
    q2.band(m.line - Z, m.line + Z, BLUE, "入る線", .4)
    if v["k30"]["band"]: q2.band(*v["k30"]["band"], GRN, "フィボ帯", .15, see=False)
    q2.hline(v["pb"], RED, "波の戻りの先", ls="--", lw=1.4)
    q2.done()
    ax3 = fig.add_axes([.335, .055, .20, .37])
    q3 = P(ax3, c, "D", m.T, n=100)
    leg_on(q3, m, "D"); swings_on(q3, m, "D")
    q3.hline(v["entry"], "black", "入る値段", ls=":")
    k = v["k10"]
    q3.hline(k["round"], GOLD, "キリ番", ls="--", lw=1.4, see=False)
    if k["level"]: q3.hline(k["level"][0], PUR, "壁", ls=(0, (2, 2)), lw=1.6, see=False)
    q3.done()
    fig.text(.605, .925, "45項目(○=通る ×=通らない ？=分からない/データ無し)", fontsize=19, fontweight="bold")
    rows = all45(c, m)
    for i, (k_, mark, text) in enumerate(rows):
        y = .903 - i * .0192
        col = RED if mark == "×" else GRAY if mark == "？" else "black"
        gate = k_ in failed
        if gate: fig.add_artist(plt.Rectangle((.603, y - .0045), .392, .0185, color="#ffd9d9", transform=fig.transFigure, zorder=0))
        fig.text(.606, y, k_, fontsize=17, color=col, fontweight="bold" if gate else "normal")
        fig.text(.632, y, mark, fontsize=18, color=col, fontweight="bold")
        fig.text(.650, y, text, fontsize=17, color=col)
    fig.text(.605, .903 - 45 * .0192 - .002, "赤い帯 = この入りを止めた項目", fontsize=15, color=RED)
    fig.text(.008, .012, FOOT, fontsize=16)
    fig.savefig(OUT / f"sample_{n:02d}.png", dpi=60); plt.close(fig)


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    A = load_moments()
    m1, c = v4.load_all()
    finder = Finder(c)
    a, b = int(argv[1]), int(argv[2])
    if argv[0] == "gates":
        rec = []
        for gate in GATE_PICS[a:b]:
            rec += gate_sheet(c, A, finder, gate); print(gate, flush=True)
        pd.DataFrame(rec).to_csv(HERE / f"tables/pictures_gates_{a:02d}.csv", index=False)
    else:
        E = v4.entries_of(A); E = E.iloc[:12] if len(E) <= 12 else E.sample(12, random_state=SEED)
        if len(E) < 12:
            E = pd.concat([E, v4.nearest(A, 12 - len(E))])
        rec = []
        for n, (_, q) in enumerate(list(E.iterrows())[a:b], a + 1):
            failed = [k for k in FLAGS if not q[k]]
            m = Mom(c, q, finder)
            sample(c, m, n, failed)
            rec.append(dict(file=f"sample_{n:02d}.png", size=q["size"], cid=q.cid, time_jst=q.time_jst, side=m.sg, failed=";".join(failed),
                            entry=m.v["entry"], stop=m.v["stop"], target=m.v["target"], rr=m.v["rr"], dist_line_pips=m.v["dist"], stop_pips=m.v["stop_pips"]))
            print(n, q.cid, failed, flush=True)
        pd.DataFrame(rec).to_csv(HERE / f"tables/pictures_samples_{a:02d}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1:])
