"""v5 の絵。すべて判断の足まで(後の足は描かない)。実験。
python -B draw.py samples A B        tables/entries.csv (入り) と near.csv (惜しい見送り) の A..B-1 行目
python -B draw.py gates A B CHUNKS   変えた関門の「通った/止めた」
python -B draw.py contact"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))
import v5                                                  # noqa: E402
from v5 import np, pd, JST, Z, items, upper, DTF, TRIG, KTF, SEED  # noqa: E402
import matplotlib; matplotlib.use("Agg")                   # noqa: E402,E702
import matplotlib.pyplot as plt                            # noqa: E402
from matplotlib import font_manager as fm                  # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/v5"
BLUE, RED, GOLD, PUR, GRN, GRAY, ORG = "#0044dd", "#c00000", "#8a6d00", "#7a00cc", "#007a00", "#666666", "#b86000"
TFJ = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足", D="日足", W="週足")
FOOT = "【実験・見本】実験。観測専用 / READY通知不可 / 売買未使用 ・ 絵は判断の足で終わり(後の値動きは描いていません)"
ARROW = {1: "上", -1: "下", 0: "決めない"}


class P:
    def __init__(self, ax, c, tf, T, n=150, pad=4, title=None):
        self.ax, self.c, self.tf = ax, c, tf
        src = c.wbars[tf] if tf in ("D", "W") else c.X[tf]
        end = (c.wend if tf in ("D", "W") else c.ends)[tf]
        z = int(np.searchsorted(end, T, "right"))
        self.a = max(0, z - n); self.x = src.iloc[self.a:z].reset_index(drop=True); self.n = len(self.x)
        self.end = end[self.a:z]; self.full = src
        for k, (o, h, l, cl) in enumerate(zip(self.x.o, self.x.h, self.x.l, self.x.c)):
            col = "#1a9b8a" if cl >= o else "#e04848"
            ax.vlines(k, l, h, color=col, lw=1.2)
            ax.add_patch(plt.Rectangle((k - .35, min(o, cl)), .7, max(abs(cl - o), .002), color=col))
        self.right = self.n + pad
        ax.set_xlim(-1.5, self.right)
        self.ys = [float(self.x.l.min()), float(self.x.h.max())]
        step = max(1, self.n // 5)
        ticks = list(range(0, self.n - step // 3, step))
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{self.x.t.iat[i].month}/{self.x.t.iat[i].day}\n{self.x.t.iat[i].hour:02d}:{self.x.t.iat[i].minute:02d}" for i in ticks], fontsize=14)
        ax.tick_params(axis="y", labelsize=14); ax.grid(alpha=.25)
        ax.set_title(title or TFJ[tf] + "(日本時間)", fontsize=17, loc="left")
        self.labels = []

    def pos(self, i):
        """x of full-series bar index i."""
        return i - self.a

    def pos_time(self, jst):
        return int(self.full.t.searchsorted(pd.Timestamp(jst), "right")) - 1 - self.a

    def y(self, *v):
        self.ys += [float(q) for q in v]

    def hline(self, v, col, text="", ls="-", lw=2.0, x0=-1.5, see=True):
        self.ax.hlines(v, x0, self.right, color=col, lw=lw, ls=ls)
        if see: self.y(v)
        if text: self.labels.append((v, text, col))

    def done(self, ylim=None):
        lo, hi = ylim or (min(self.ys), max(self.ys)); s = max(hi - lo, .02)
        self.ax.set_ylim(lo - .08 * s, hi + .10 * s)
        lo, hi = self.ax.get_ylim()
        lab = sorted([q for q in self.labels if lo <= q[0] <= hi], key=lambda q: q[0])
        if not lab: return
        gap = .058 * (hi - lo)
        ys = [min(max(q[0], lo + gap / 2), hi - gap / 2) for q in lab]
        for _ in range(300):
            for i in range(1, len(ys)):
                d = gap - (ys[i] - ys[i - 1])
                if d > 0: ys[i - 1] -= d / 2; ys[i] += d / 2
            ys = [min(max(v, lo + gap / 2), hi - gap / 2) for v in ys]
        for (v, t, col), yy in zip(lab, ys):
            self.ax.annotate(t, xy=(1.0, v), xycoords=("axes fraction", "data"), xytext=(1.012, yy), textcoords=("axes fraction", "data"),
                             fontsize=14.5, color=col, va="center", annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=.8))


class Mom:
    def __init__(self, c, q):
        self.c, self.q = c, q
        self.r, _, self.f, self.v = v5.redo(c, q)
        self.size, self.sg, self.k = q["size"], int(q["sg"]), int(q["k"])
        self.T = c.d.end["M5"][self.k]; self.line = float(q["line"]); self.buy = self.sg > 0
        assert abs(self.v["entry"] - float(q["entry"])) < 1e-6

    def head(self):
        return (f"{'大きい波' if self.size == 'BIG' else '小さい波'}・{'買い' if self.buy else '売り'}・{'戻り' if self.v['strategy'] == 'retest' else 'ブレイク'}  "
                f"{self.q['time_jst']}(日本時間)")


def touch_marks(p, m):
    """K23 が数えた「止まった」所。線の足の足番号 -> このパネルの位置。"""
    c, r = m.c, m.r; tf = v5.ttf_of(r); tc = v5.touches5(c, r)
    ends = c.ends[tf]; n = 0
    hi, lo = c.arr[tf][1], c.arr[tf][2]
    for j in tc["all"]:
        t0 = c.X[tf].t.iat[j]
        t1 = t0 + pd.Timedelta(dict(M15="15min", H1="1h")[tf])
        i0 = int(p.full.t.searchsorted(t0, "left")); i1 = int(p.full.t.searchsorted(t1, "left"))
        if p.tf == "H1" and tf == "M15": i0 = int(p.full.t.searchsorted(t0, "right")) - 1; i1 = i0 + 1
        x = (i0 + max(i0 + 1, i1) - 1) / 2 - p.a
        if 0 <= x < p.n:
            # 下から触れた(前の終値が下)なら高値側、上からなら安値側に丸
            below = c.arr[tf][3][j - 1] < m.line
            p.ax.plot(x, m.line, "o", ms=15, mfc="none", mec="black", mew=2.2, zorder=7)
            p.ax.annotate("▲" if below else "▼", (x, m.line), xytext=(0, -20 if below else 12), textcoords="offset points", ha="center", fontsize=12)
            n += 1
    return n, len(tc["all"])


def m5_panel(ax, m, before=96, levels=True, entry=True, title=None, marks=True):
    c, v, r = m.c, m.v, m.r
    p = P(ax, c, "M5", m.T, n=before, pad=7, title=title or "5分足(約8時間。右端が判断の足)")
    ax.axhspan(m.line - Z, m.line + Z, color=BLUE, alpha=.14)
    p.hline(m.line, BLUE, f"線 {m.line:.3f}")
    bx = p.pos(r["brk"])
    if 0 <= bx < p.n:
        ax.axvspan(bx - .5, bx + .5, color=PUR, alpha=.25)
        ax.annotate("抜けた足", (bx, .02), xycoords=("data", "axes fraction"), fontsize=14, color=PUR, ha="center", va="bottom")
    if v.get("iL") is not None:
        x = p.pos(v["iL"])
        if 0 <= x < p.n:
            y = c.d.l[v["iL"]] if m.buy else c.d.h[v["iL"]]
            ax.plot(x, y, "^" if m.buy else "v", ms=15, color="black", zorder=8)
            ax.annotate("戻りの先", (x, y), xytext=(-12, -4 if m.buy else 2), textcoords="offset points", ha="right", fontsize=14,
                        bbox=dict(fc="white", ec="none", alpha=.8, pad=1), zorder=8)
    ax.axvspan(p.n - 1.5, p.n - .5, color="#ffb000", alpha=.35)
    ax.annotate("合図の足" if v["strategy"] == "retest" else "抜けの次の足", (p.n - 1, .975), xycoords=("data", "axes fraction"), ha="right", va="top",
                fontsize=14, bbox=dict(fc="white", ec="none", alpha=.85, pad=1))
    if entry:
        ax.plot(p.n + 1, v["entry"], "*", ms=24, color="black", zorder=9); p.y(v["entry"])
        p.labels.append((v["entry"], f"★入る {v['entry']:.3f}", "black"))
    if levels:
        p.hline(v["stop"], RED, f"損切り {v['stop']:.3f}\n({v['stop_pips']}pips)", ls="--", lw=2.4, x0=p.n - 30)
        p.hline(v["target"], GOLD, f"利確 {v['target']:.3f}\n({v['t_pips']}pips)", ls="-.", lw=2.4, x0=p.n - 30)
    if v["k30"]["band"]:
        lo_, hi_ = v["k30"]["band"]
        y0, y1 = min(p.ys), max(p.ys)
        if hi_ >= y0 and lo_ <= y1:
            ax.axhspan(lo_, hi_, color=GRN, alpha=.10)
            p.labels.append(((max(lo_, y0) + min(hi_, y1)) / 2, "緑=フィボ50〜61.8%", GRN))
    if r["type"] == "pattern":
        for nm, b, val in r["pts"]:
            x = p.pos(b)
            if 0 <= x < p.n:
                ax.plot(x, val, "s", ms=12, mfc="none", mec=BLUE, mew=2)
                ax.annotate(dict(L1="1", L2="2", L3="3", neck="首", N1="首", N2="首", LS="左肩", head="頭", RS="右肩")[nm], (x, val), xytext=(9, -5),
                            textcoords="offset points", fontsize=15, color=BLUE)
    if marks: p.marks = touch_marks(p, m)
    return p


def leg_on(p, m, tf):
    c = m.c
    n = int(np.searchsorted(c.tfend[tf], m.T, "right"))
    g = c.legof(tf, n)
    src = c.bars[tf]
    xs = p.pos_time(src.t.iat[g["s"]]); xe = p.pos_time(src.t.iat[g["e"]])
    S, E = g["S"], g["E"]
    if xs < 0:
        if xe <= 0: return g, f"{TFJ[tf]}の波 {S:.2f}→{E:.2f} は窓より前"
        y0 = S + (E - S) * (0 - xs) / max(1, xe - xs)
        p.ax.plot([0, xe], [y0, E], color="black", lw=2.6, alpha=.6)
        note = f"黒線={TFJ[tf]}の波(始まり {S:.2f} は左の外)"
    else:
        p.ax.plot([xs, xe], [S, E], color="black", lw=2.6, alpha=.6)
        p.ax.plot(xs, S, "o", ms=11, color="black"); p.ax.annotate("波の始まり", (xs, S), xytext=(6, -4), textcoords="offset points", fontsize=14)
        note = f"黒線={TFJ[tf]}の波 {S:.2f}→{E:.2f}"
    p.ax.plot(xe, E, "o", ms=11, color="black"); p.ax.annotate("波の端", (xe, E), xytext=(6, 2), textcoords="offset points", fontsize=14)
    p.y(E)
    return g, note


def swings_on(p, m, tf):
    st = m.c.struct(tf, m.T); prev = {}
    for kind, t, v in st["swings"]:
        x = p.pos_time(t); tag = "山" if kind > 0 else "谷"
        if kind in prev: tag += "↑" if v > prev[kind] else "↓"
        prev[kind] = v
        if 0 <= x < p.n:
            p.ax.annotate(tag, (x, v), xytext=(0, 7 if kind > 0 else -7), textcoords="offset points", ha="center", va="bottom" if kind > 0 else "top", fontsize=15)
    return st


def state_word(m, tf):
    w = m.v["dirs"][tf]["st"]
    return "レンジ" if w.startswith("レンジ") else {"上": "上昇", "下": "下降"}.get(w, w)


def h1_panel(ax, m, n=120):
    dtf = DTF[m.size]
    p = P(ax, m.c, "H1", m.T, n=n, pad=4, title=f"1時間足(約5日)  形: 1時間足={state_word(m, 'H1')} / 4時間足={state_word(m, 'H4')}")
    g, note = leg_on(p, m, dtf)
    swings_on(p, m, "H1")
    ax.axhspan(m.line - Z, m.line + Z, color=BLUE, alpha=.3)
    p.hline(m.line, BLUE, f"線 {m.line:.3f}", lw=1.6)
    p.hline(m.v["entry"], "black", "★入る値段", ls=":", lw=1.4)
    seen, total = touch_marks(p, m)
    p.done()
    ax.annotate(f"{note}   ○=線で止まった所 {total}回(この窓に{seen}回)", (0, -.115), xycoords="axes fraction", fontsize=14.5)


def funda_lines(k):
    lab = dict(hold="据え置き", hike="利上げ", cut="利下げ", no_change="変更なし", easing_kept="緩和を維持", tightening_step="引き締め方向")
    a = "ファンダ: " + " / ".join(f"{dict(boj='日銀', fed='FRB')[b]} {lab.get(x[1], x[1])}({x[0][5:]})" for b, x in sorted(k["stance"].items())) if k["stance"] else "ファンダ: 中銀の決定なし"
    b = f"  金利差{k['gap']}(20日 {k['ch']}) 株20日 {k['spx']}%"
    if k["strength"]: b = f"  通貨の強さ({k['strength'][0][5:]}) ドル{k['strength'][1]} 円{k['strength'][2]}" + b
    return [a, b]


def lines_of(m):
    v, f, q = m.v, m.f, m.q
    k30, k23 = v["k30"], v["k23"]
    mk = lambda b: "○" if b else "×"
    six = v["k50"]
    failed = [g for g in v5.FLAGS if not f[g]]
    status = "入る" if not failed else "見送り"
    pq = v.get("pq")
    out = [(f"【{status}】{'大きい波' if m.size == 'BIG' else '小さい波'}  {'買い' if m.buy else '売り'}  入り方: {'戻り' if v['strategy'] == 'retest' else 'ブレイク'}", GRN if not failed else RED),
           (f"3つの根拠 {k30['n']}つ: Aフィボ{mk(k30['A'])}  B型{mk(k30['B'])}  Cレジサポ転換{mk(k30['C'])}", "black"),
           (f"5軸の数 {v['k49']['n']}/5    線の点数 {k23['grade']}/4(止まった{k23['touches']}回・抜け{k23['breaks']}回)", "black"),
           (f"損切り {v['stop_pips']}pips    利確 {v['t_pips']}pips = {v['rr']}倍", "black"),
           (f"線から入る値段まで {v['dist']}pips    24時間の行き来 {v['cross']}回", "black"),
           (f"6問: ①ダウ{six['q1']} ②支える線{six['q2']} ③上下一致{six['q3']}", "black"),
           (f"      ④平均線{six['q4']}(記録) ⑤値動き{six['q5']} ⑥損切り点{six['q6']}", "black"),
           (f"向きの逆サイン {v['k48']['against']}個: " + (" ".join(k for k, x in v['k48']['signs'].items() if x == '×') or "なし"), "black")]
    if pq:
        out.append((f"型: 高さ{pq['height']}pips(1時間足ATR {pq['atr_h1']}) 首またぎ{pq['crosses']}回 前の動き{pq['prior']}pips", "black"))
    for t_ in funda_lines(v["k01"]): out.append((t_, "black"))
    if failed:
        names = [f"{v5.NAME[g]}" for g in failed]
        out.append((f"止めた項目 {len(failed)}個:", RED))
        for i in range(0, min(len(names), 8), 2):
            out.append(("  " + " / ".join(names[i:i + 2]), RED))
        if len(names) > 8: out.append((f"  ほか {len(names) - 8}個", RED))
    return out


def sample(c, q):
    m = Mom(c, q)
    fig = plt.figure(figsize=(30, 18))
    fig.text(.008, .966, f"{q['name']}  {m.head()}", fontsize=30, fontweight="bold")
    p = m5_panel(fig.add_axes([.035, .075, .45, .84]), m); p.done()
    h1_panel(fig.add_axes([.605, .50, .31, .415]), m)
    y = .415
    for text, col in lines_of(m):
        fig.text(.575, y, text, fontsize=21, color=col); y -= .0285
    fig.text(.008, .012, FOOT, fontsize=17)
    fig.savefig(OUT / f"{q['name']}.png", dpi=60); plt.close(fig)


# ---------------- 関門の絵 ----------------
def signs_panels(fig, m, x0):
    """K45 / K48 / K49: 4時間足・1時間足の形、指標の足(平均線・ボリンジャー)、MACD・RSI。"""
    c, T = m.c, m.T
    for tf, box in (("H4", [x0, .60, .17, .25]), ("H1", [x0 + .235, .60, .17, .25])):
        p = P(fig.add_axes(box), c, tf, T, n=60 if tf == "H4" else 70, title=f"{TFJ[tf]} 形={state_word(m, tf)}")
        swings_on(p, m, tf); p.done()
    trig = TRIG[m.size]
    ax = fig.add_axes([x0, .365, .40, .18])
    p = P(ax, c, trig, T, n=90, title=f"{TFJ[trig]} 平均線20本とボリンジャー 状態={m.v['k45']['state']}")
    n = c.n_at(trig, T); I = items.indicators(c.bars_(trig, n, 600))
    for key, col, ls in (("up", PUR, "-"), ("s20", GRAY, "--"), ("dn", PUR, "-")):
        ys = I[key].iloc[-p.n:].values; ax.plot(np.arange(p.n), ys, color=col, lw=1.8, ls=ls); p.y(np.nanmin(ys), np.nanmax(ys))
    p.done()
    ax2 = fig.add_axes([x0, .255, .19, .07]); ax2.bar(np.arange(60), I["his"].iloc[-60:], color=GRAY)
    ax2.plot(I["mac"].iloc[-60:].values, color=BLUE); ax2.plot(I["sig"].iloc[-60:].values, color=ORG); ax2.axhline(0, color="black", lw=.8)
    ax2.set_title("MACD(青)・シグナル(橙)", fontsize=14); ax2.set_xticks([])
    ax3 = fig.add_axes([x0 + .215, .255, .185, .07]); ax3.plot(I["rsi"].iloc[-60:].values, color=BLUE)
    for y_ in (30, 70): ax3.axhline(y_, color=RED, ls="--", lw=1)
    ax3.set_ylim(0, 100); ax3.set_title("RSI(14)", fontsize=14); ax3.set_xticks([])


def gate_panel(fig, m, gate, x0):
    c, v, sg, T = m.c, m.v, m.sg, m.T
    big = [x0, .27, .36, .57]
    if gate == "K10":
        tf = v["k10"]["tf"]
        p = P(fig.add_axes(big), c, "H1" if tf == "H1" else "M15", T, n=80)
        A, e = v["k10"]["atr"] / 100, v["entry"]
        p.ax.axhspan(min(e, e + sg * 3 * A), max(e, e + sg * 3 * A), color=ORG, alpha=.18); p.y(e + sg * 3 * A)
        p.labels.append((e + sg * 1.5 * A, f"橙=ATR×3\n({300 * A:.0f}pips)", ORG))
        rn = v["k10"]["round"]; p.hline(rn, GOLD, f"キリ番 {rn:.2f}", ls="--")
        if v["k10"]["level"]: p.hline(v["k10"]["level"][0], PUR, f"壁 {v['k10']['level'][0]:.2f}\n({v['k10']['level'][1]})", ls=":", see=abs(v["k10"]["level"][0] - e) < 6 * A)
        p.hline(e, "black", f"入る {e:.3f}", ls=":"); p.done()
        return [f"{TFJ[tf]}のATR {v['k10']['atr']}pips → ×3 = {3 * v['k10']['atr']:.0f}pips",
                f"キリ番まで {v['k10']['rn_pips']}pips / 壁まで {v['k10']['lvl_pips']}pips"]
    if gate == "RANGE":
        tf = DTF[m.size]
        p = P(fig.add_axes(big), c, tf, T, n=110, title=f"{TFJ[tf]} 形={state_word(m, tf)}")
        st = swings_on(p, m, tf); p.hline(v["entry"], "black", "入る値段", ls=":"); p.done()
        rng = state_word(m, tf) == "レンジ"
        return [f"{TFJ[tf]}の山と谷: {st['why']}", "山と谷の向きがそろわない = レンジ → 見送り" if rng else f"形={state_word(m, tf)}(レンジではない) → 通る"]
    if gate == "RLINE":
        p = P(fig.add_axes(big), c, "M5", T, n=290, title="5分足 直近24時間")
        p.ax.axhspan(m.line - Z, m.line + Z, color=BLUE, alpha=.15); p.hline(m.line, BLUE, f"線 {m.line:.3f}")
        cr = v5.crossings(c, m.line, m.k)
        for i in cr:
            p.ax.plot(p.pos(i), c.d.c[i], "x", ms=14, mew=3, color="black")
        p.done()
        return [f"×印 = 終値が線の反対側(±3pipsの外)へ移った所: {len(cr)}回", "3回以上 → 見送り"]
    if gate in ("K23", "K36"):
        tf = v5.ttf_of(m.r)
        p = P(fig.add_axes(big), c, tf, T, n=260 if tf == "H1" else 320)
        p.ax.axhspan(m.line - Z, m.line + Z, color=BLUE, alpha=.2); p.hline(m.line, BLUE, f"線 {m.line:.3f}")
        seen, total = touch_marks(p, m); tc = v5.touches5(c, m.r)
        for j in tc["passes"]:
            x = p.pos(j)
            if 0 <= x < p.n: p.ax.plot(x, m.line, "x", ms=13, mew=2.5, color=RED)
        x = p.pos_time(c.d.end["M5"][m.r["brk"]] + np.timedelta64(9, "h"))
        if 0 <= x < p.n: p.ax.axvline(x, color=PUR, ls="--")
        p.done()
        k = v["k23"]
        if gate == "K36":
            return [f"▲=下から来て止まった ▼=上から来て止まった。赤×=通り抜け", f"抜ける前の役割で止まった {k['role']}回(10日。2回以上)・実体ATR×1以上の抜け {'○' if v['k30']['strong'] else '×'}・戻り → 軸C {'○' if v['k30']['C'] else '×'}"]
        return [f"○=止まった {k['touches']}回(抜け前10日) 赤×=通り抜け {k['passes']}回(数えない) 抜け {k['breaks']}回",
                f"線の点数 {k['grade']}/4(上足{'○' if k['f1'] else '×'} 3回{'○' if k['f2'] else '×'} キリ番{'○' if k['f3'] else '×'} 抜け{'○' if k['f4'] else '×'}) 2回未満か抜け3回以上は捨てる"]
    if gate == "K27":
        p = m5_panel(fig.add_axes(big), m, before=50, levels=False, entry=False, title="5分足")
        b = p.pos(m.r["brk"]); w = p.x.iloc[max(0, b - 12):b]
        p.ax.add_patch(plt.Rectangle((b - 12.5, w.l.min()), 12, w.h.max() - w.l.min(), fill=False, ec=ORG, lw=3)); p.done()
        k = v["k27"]
        return [f"橙の枠=抜ける前の12本。①ためこみ {'○' if k['build'] else '×'}", f"②上の足が同じ向き {'○' if k['htf'] else '×'}  ③線の近くに山谷(先の損切りの推定) {'○' if k['stops'] else '×'}"]
    if gate == "K43":
        p = m5_panel(fig.add_axes(big), m, before=max(40, min(200, m.k - m.r["brk"] + 20)), levels=False, entry=False, title="5分足"); p.done()
        k = v["k43"]
        return ["線の帯まで戻り、そこから反発して合図の足 → 戻りの入り" , f"記録: 深さ ATR×{k['depth']} / 線を割り込んだ ATR×{k['below']} / 帯に戻った {k['returns']}回"]
    if gate in ("K45", "K48", "K49"):
        signs_panels(fig, m, x0)
        if gate == "K45":
            k = v["k45"]
            return [f"状態={k['state']}  RSI {k['rsi']}  MACD {k['macd']} / シグナル {k['sig']}", f"読み: 指標は{ {'yes': '味方', 'no': '逆', 'unknown': '読まない'}[k['value']] }。スクイーズは待つ"]
        if gate == "K48":
            s = v["k48"]["signs"]
            return ["  ".join(f"{a}{b}" for a, b in list(s.items())[:3]), "  ".join(f"{a}{b}" for a, b in list(s.items())[3:]),
                    f"{'買い' if m.buy else '売り'}に対して はっきり逆(×)が {v['k48']['against']}個(2個以上で見送り)"]
        a = v["k49"]
        return ["  ".join(f"{x}{y}" for x, y in list(a["axes"].items())[:3]), "  ".join(f"{x}{y}" for x, y in list(a["axes"].items())[3:]), f"○ {a['n']}/5(2以下は見送り)"]
    if gate == "K50":
        p = m5_panel(fig.add_axes(big), m, before=60, title="5分足"); p.done()
        six = v["k50"]
        return [f"②支える線 = この線の点数 {v['k23']['grade']}/4(2以上で○) → ②{six['q2']}",
                f"①{six['q1']} ③{six['q3']} ④{six['q4']}(記録) ⑤{six['q5']} ⑥{six['q6']}"]
    if gate in v5.PQ:
        pq, r = v["pq"], m.r
        span = m.k - pq["start"]
        n = min(600, max(70, span + 10))
        if gate in ("PQB", "PQC"): n = max(40, m.k - pq["first"] + 20)    # 型の中の形とまたぎを見るため型の所を大きく
        p = m5_panel(fig.add_axes(big), m, before=n, levels=False, entry=False, title="5分足(型の前の動きから)", marks=False)
        p.ax.axvline(p.pos(pq["first"]), color=GRAY, ls=":", lw=2); p.done()
        txt = dict(PQA=[f"型の高さ {pq['height']}pips / 1時間足ATR {pq['atr_h1']}pips", "高さがATRより小さい型は使わない"],
                   PQB=[(f"頭が両肩より高さの{pq['form']}倍先" if r['kind'] == 'hs' else f"2つの端の差は高さの{pq['form']}倍"),
                        "頭は両肩より0.25倍以上先 / 二つ底・天井の差は0.25倍以内"],
                   PQC=[f"型の中で終値が首の線をまたいだ回数 {pq['crosses']}回", "3回以上は使わない"],
                   PQD=[f"型の前の逆の動き {pq['prior']}pips / 型の高さ {pq['height']}pips", "2倍以上の動きの終わりに出た型だけ(灰色の点線=型の始まり)"])
        return txt[gate]
    if gate in ("K09", "K18"):
        tf = DTF[m.size]
        p = P(fig.add_axes(big), c, tf, T, n=215)
        txt = []
        for s_, col in ((sg, GRN), (-sg, PUR)):
            t = c.tlines(tf, T)[s_]["line"]
            if not t: continue
            for s0_, e_, sl_ in (t["others"] if gate == "K18" else []):
                base = float(c.arr[tf][2 if s_ > 0 else 1][s0_]); ox = np.array([max(s0_, p.a), e_])
                p.ax.plot(ox - p.a, base + sl_ * (ox - s0_), color=col, lw=1, alpha=.45)
            p0, sl, s0, e = t["p0"], t["slope"], t["s0"], t["e"]; n_at = c.n_at(tf, T)
            xs = np.array([max(s0, p.a), n_at]); p.ax.plot(xs - p.a, p0 + sl * (xs - s0), color=col, lw=2.4)
            for i in [s0, e] + t["touches"]:
                if i >= p.a: p.ax.plot(i - p.a, p0 + sl * (i - s0), "s" if i in (s0, e) else "o", ms=10, mfc="none", mec=col, mew=2)
            p.labels.append((t["now"], f"斜めの{'支え' if s_ > 0 else '抵抗'}線{'(両端の間を実体が割る)' if not t['clean'] else ''}\n□両端 ○タッチ{len(t['touches'])}回", col)); p.y(t["now"])
        for lo_, hi_, nm in v["k09"]["reached"][:3]:
            p.ax.axhspan(lo_ - .002, hi_ + .002, color=ORG, alpha=.25); p.labels.append(((lo_ + hi_) / 2, f"届いた: {nm}", ORG)); p.y(lo_, hi_)
        p.hline(v["pb"], RED, f"戻りの先 {v['pb']:.3f}", ls="--"); p.done()
        if gate == "K18":
            lines = [c.tlines(tf, T)[s_]["line"] for s_ in (1, -1)]
            return [f"太線=使う線(割れていない中で一番急)。薄い線=使わない候補 {sum(len(t['others']) for t in lines if t)}本", "□=両端 ○=タッチ"]
        return [f"戻りの先が上の足の帯・線に届いた {len(v['k09']['reached'])}本 → {'○' if v['k09']['reached'] else '×'}",
                f"持ち主の決まりの線 {v['k20']['owner']}本(うち両端の間を実体が割る物 {v['k20']['crossed']}本も消さない)。進路の邪魔な線: {v['opp_tl'][0] if v['opp_tl'] else 'なし'}"]
    if gate == "K03":
        p = m5_panel(fig.add_axes(big), m, before=60, levels=False, entry=False, title="5分足", marks=False)
        p.right = p.n + 18; p.ax.set_xlim(-1.5, p.right)
        Tt = pd.Timestamp(T)
        shown = [(t, n) for t, n in c.funda["events"] + [(t, k_) for t, k_ in zip(c.events[c.events.high].utc, c.events[c.events.high].type)]
                 if -pd.Timedelta("90min") <= t - Tt <= pd.Timedelta("90min")]
        for t, n in dict.fromkeys(shown):
            x = p.n - 1 + (t - Tt).total_seconds() / 300
            p.ax.axvspan(x - 12, min(x + 12, p.right), color=RED, alpha=.08); p.ax.axvline(x, color=RED, ls="--", lw=2)
            p.ax.annotate(f"{n} {str(t + JST)[11:16]}", (min(x, p.right - 1), .9), xycoords=("data", "axes fraction"), rotation=90, fontsize=15, color=RED, ha="right", va="top")
        p.done()
        return [f"前後60分の指標: {'/'.join(v['k03']['names']) if v['k03']['names'] else 'なし'}"] + funda_lines(v["k01"])
    if gate == "K40":
        p = m5_panel(fig.add_axes(big), m, before=max(40, m.k - (v['iL'] or m.k) + 30), levels=False, entry=False, title="5分足")
        hits = v["k40"]["hits"]
        if hits:
            tfn, nm, zn, j, lo, hi = hits[-1]
            p.ax.axhspan(lo - .002, hi + .002, color=GRN, alpha=.25); p.y(lo, hi); p.labels.append(((lo + hi) / 2, f"上の足の帯\n{lo:.2f}-{hi:.2f}", GRN))
            if j is not None:
                t = c.d.end["M5"][j] if tfn == "5分足" else c.ends["M15"][j]
                x = p.pos(int(np.searchsorted(c.d.end["M5"], t)))
                p.ax.axvspan(x - (.5 if tfn == "5分足" else 2.5), x + .5, color=GRN, alpha=.3)
        p.done()
        return [f"戻りの先の足〜合図の足の反転の足が、上の足の帯に重なる: {'○' if hits else '×'}",
                (f"{hits[-1][0]} {hits[-1][1]}({hits[-1][2]})" if hits else ("反転の足はあるが帯の外" if v["k40"]["any"] else "反転の足がない"))]
    raise KeyError(gate)


GATES = ["K10", "RANGE", "RLINE", "K23", "K27", "K43", "K48", "K50", "K36", "K40", "K45", "K49", "PQA", "PQB", "PQC", "PQD", "K03", "K09", "K18"]
HEAD = dict(K10="K10 壁・キリ番がATR×3以内なら見送り", RANGE="K14/K15 上の足がレンジなら見送り", RLINE="レンジの線(24時間で3回以上行き来)は使わない",
            K23="K23 横線: 止まった回数の数え直しと点数", K27="K27 抜けの3つの印(抜けの入りだけ)", K43="K43 線まで戻って反発(戻りの入りだけ)",
            K48="K48 向きのサインの逆が2つ以上なら見送り", K50="K50 6つの質問(②を直した)", K36="K36 レジサポ転換の線", K40="K40 上の足の帯の中の反転の足",
            K45="K45 指標は状態で読み分ける・スクイーズは待つ", K49="K49 5軸",
            PQA="型らしさ(a) 型の高さは1時間足ATR×1以上", PQB="型らしさ(b) 頭と肩 / 2つの端の形", PQC="型らしさ(c) 首の線を何度もまたいでいない",
            PQD="型らしさ(d) 高さ2倍以上の逆の動きの終わりに出た型", K03="K03 指標の前後60分は入らない(集めた日米欧英の発表)+ファンダの記録(K01)",
            K18="K18 一番急な線だけ残す", K09="K09 上の足の帯まで戻った / 斜め線(K17・K18・K20・K22: 持ち主の線を消さない)")


def pick(A, gate, want, new_times=None):
    B = A[(A.A_time == 1) & (A.A_geo == 1) & (A.A_far == 1)]
    if not (gate in v5.PQ and not want):       # 型らしさで落ちる小さい型は、戻りの合図の前に型が終わるので抜けの入りも見る
        B = B[B.strategy == ("breakout" if gate == "K27" else "retest")]
    if gate in v5.PQ:
        B = B[B.type == "pattern"]
        others = [g for g in v5.PQ if g != gate]
        if want: B = B[(B[list(v5.PQ)] == 1).all(axis=1) & (B.K28 == 1)]
        else:
            only_one = (B[gate] == 0) & (B[others] == 1).all(axis=1)
            B = B[only_one] if only_one.any() else B[B[gate] == 0]
    if gate == "K36": B = B[(B.type == "flip") & (B["ans_K36"] == ("○" if want else "×"))]
    elif gate == "K50":
        # ②を見せる: 通った=6問全部○ / 止めた=②だけが×
        B = B[B.K50 == 1] if want else B[(B.K50 == 0) & (B.K50_q2_line == 1)]
    else:
        B = B[B[gate] == int(want)]
    if not len(B): return None
    if gate == "K03" and not want and new_times is not None:       # 今回足した表(PCE・GDP・日本など)だけで止まった例を優先
        hit = B.time_utc.map(new_times)
        if hit.any(): B = B[hit]
    B = B.sort_values(["time_utc", "size", "cid", "k"])
    rng = np.random.default_rng([SEED, sum(map(ord, gate)), int(want)])
    return B.iloc[int(rng.integers(len(B)))]


def never_returned(c, L):
    """K43 の「止めた」例: 抜けた後、3営業日 線の帯まで一度も戻らなかった線。"""
    flips = {r["cid"]: r for r in v5.v4.flip_cands(c, "H1")}
    order = np.random.default_rng([SEED, 43]).permutation(len(L))
    for j in order:
        x = L.iloc[int(j)]
        if x.type != "flip" or x.cid not in flips: continue
        r = flips[x.cid]; sg = r["sg"]; i = r["brk"]
        if i + v5.WALK >= c.d.n or not r["k28"]: continue
        low = v5.mir(c.d, sg)[0][i + 1:i + 1 + v5.WALK]
        if (low > sg * r["line"] + Z).all() and low.max() - sg * r["line"] > .3: return r
    return None


def pick_several(c, A):
    B = A[(A.A_time == 1) & (A.strategy == "retest")].sort_values(["time_utc", "size", "cid", "k"])
    for j in np.random.default_rng([SEED, 18]).permutation(len(B))[:400]:
        q = B.iloc[int(j)]; T = c.d.end["M5"][int(q.k)]; t = c.tlines(DTF[q["size"]], T)
        if any(t[s_]["line"] and t[s_]["line"]["others"] for s_ in (1, -1)): return q


def gate_sheet(c, A, L, gate):
    fig = plt.figure(figsize=(30, 16))
    fig.text(.008, .955, HEAD[gate], fontsize=29, fontweight="bold")
    rec = []
    for side, want in enumerate((True, False)):
        x0 = .03 + .50 * side
        label = "通った例" if want else "止めた例"
        if gate == "K43" and not want:
            r = never_returned(c, L)
            if r is None:
                fig.text(x0, .88, "止めた例: なし", fontsize=23, color=RED); continue
            i = r["brk"]; n = 300
            T = c.d.end["M5"][i + n]
            ax = fig.add_axes([x0, .27, .36, .57]); p = P(ax, c, "M5", T, n=n + 30, title="5分足(抜けた後 約1日)")
            ax.axhspan(r["line"] - Z, r["line"] + Z, color=BLUE, alpha=.15); p.hline(r["line"], BLUE, f"線 {r['line']:.3f}")
            ax.axvline(p.pos(i), color=PUR, ls="--"); p.done()
            t = pd.Timestamp(c.d.end["M5"][i]) + JST
            fig.text(x0, .88, f"【止めた例】 抜け {str(t)[:16]}", fontsize=22, color=RED, fontweight="bold")
            fig.text(x0, .17, "抜けた後、線の帯まで一度も戻らない → 戻りの入りは出ない", fontsize=21)
            rec.append(dict(gate=gate, side=label, moment=r["cid"], picture=f"gate_{gate}.png")); continue
        def only_new(t):
            u = pd.Timestamp(t); near = lambda x: (abs(x - u) <= pd.Timedelta("55min")).any()
            old = c.events[c.events.high].utc
            return bool(near(pd.Series([e for e, _ in c.funda["events"]])) and not near(old))
        if gate == "K18":
            if not want: continue
            label = "複数ある例"; q = pick_several(c, A)
        else: q = pick(A, gate, want, only_new if gate == "K03" else None)
        if q is None:
            fig.text(x0, .88, f"{label}: 当てはまる場面がありません", fontsize=23, color=RED, fontweight="bold")
            rec.append(dict(gate=gate, side=label, moment="例なし", picture="")); continue
        m = Mom(c, q)
        fig.text(x0, .91, f"【{label}】 {m.head()}", fontsize=22, fontweight="bold", color=GRN if want else RED)
        for i, t in enumerate(gate_panel(fig, m, gate, x0)):
            fig.text(x0, .175 - .040 * i, t, fontsize=20)
        rec.append(dict(gate=gate, side=label, moment=f"{q['size']} {q['cid']} {q['time_jst']}", picture=f"gate_{gate}.png"))
    fig.text(.008, .012, FOOT, fontsize=17)
    fig.savefig(OUT / f"gate_{gate}.png", dpi=60); plt.close(fig)
    return rec


def contact(names):
    from PIL import Image
    for n in range(0, len(names), 6):
        page = Image.new("RGB", (2 * 900, 3 * 540), "white")
        for j, nm in enumerate(names[n:n + 6]):
            page.paste(Image.open(OUT / f"{nm}.png").convert("RGB").resize((900, 540), Image.LANCZOS), ((j % 2) * 900, (j // 2) * 540))
        page.save(OUT / f"contact_{n // 6 + 1:02d}.png")


def shown():
    """絵にする行: 入り(時刻順で最初の150件)+ 惜しい見送り(near.csv)。"""
    E = pd.read_csv(HERE / "tables/entries.csv", comment="#", dtype={"cid": str}).sort_values("time_utc").head(150)
    p = HERE / "tables/near.csv"
    if p.is_file():
        N = pd.read_csv(p, comment="#", dtype={"cid": str})
        E = pd.concat([E, N], ignore_index=True) if len(N) else E
    return E


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    if argv[0] == "contact":
        contact(list(shown().name)); return
    m1, c = v5.load_all()
    a, b = int(argv[1]), int(argv[2])
    if argv[0] == "samples":
        for _, q in shown().iloc[a:b].iterrows():
            sample(c, q); print(q["name"], flush=True)
    else:
        A = v5.read_moments(argv[3]); L = v5.read_lines(argv[3])
        rec = []
        for g in GATES[a:b]:
            rec += gate_sheet(c, A, L, g); print(g, flush=True)
        pd.DataFrame(rec).to_csv(HERE / f"tables/pictures_gates_{a:02d}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1:])
