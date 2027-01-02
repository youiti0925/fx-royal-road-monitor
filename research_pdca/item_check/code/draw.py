"""python -B draw.py : 実験・点検用。broad.py の計算を、そのまま絵にする(3+3場面)。結果は数えない。判断時刻より後は描かない。"""
import sys, textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/broad_scenes/code"))
import broad                                              # noqa: E402 (read only)
from broad import np, pd, JST, gen, dow, find, H          # noqa: E402
import matplotlib.pyplot as plt                           # noqa: E402
from matplotlib.patches import Rectangle                  # noqa: E402

OUT = ROOT / "docs/research/item_check"
SEED = 20261229
FOOT = "【実験・点検用】結果は描いていません / 判断の時刻より後は描いていません　観測専用 / READY通知不可 / 売買未使用"
NAME = dict(W="週足", D="日足", H4="4時間足", H1="1時間足", M15="15分足", M5="5分足")
SIDE = {"buy": "買い", "sell": "売り"}
REL = {"same": "同じ向き", "opposite": "逆向き", "unknown": "不明", "with": "味方", "against": "逆", "flat": "横", "yes": "はい", "no": "いいえ", "": "空欄", "no line": "線なし", "no shape": "形なし", "not broken": "抜けていない"}
plt.rcParams.update({"font.size": 17})


def j(v):
    return REL.get(str(v), str(v))


def candles(ax, x, a, b):
    """bars a..b-1 of x, plotted at their own index."""
    s = x.iloc[a:b]; k = np.arange(a, a + len(s)); o, h, l, c = (s[q].values for q in "ohlc"); up = c >= o
    ax.vlines(k, l, h, color="#666", lw=1, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .004)[up], .7, o[up], color="white", edgecolor="#333", lw=.8, zorder=3)
    ax.bar(k[~up], np.maximum(o - c, .004)[~up], .7, c[~up], color="#555", edgecolor="#333", lw=.8, zorder=3)
    ax.set_xlim(a - 1, b + max(3, (b - a) * .02))
    step = max(1, (b - a) // 8); t = x.t
    ticks = list(range(a, b, step))
    fmt = (lambda v: f"{v.year % 100}/{v.month}/{v.day}") if (t.iloc[b-1] - t.iloc[a]).days > 60 or t.diff().median() >= pd.Timedelta("20h") else (lambda v: f"{v.month}/{v.day} {v.hour}時")
    ax.set_xticks(ticks, [fmt(t.iloc[i]) for i in ticks], fontsize=14)
    ax.grid(axis="y", alpha=.25); ax.yaxis.tick_left()


def rlabels(ax, items, x_text=1.01):
    """labels in the right margin, spread so they never overlap. items = [(y, text, color)]"""
    if not items: return
    lo, hi = ax.get_ylim(); fig = ax.figure
    hpx = ax.get_position().height * fig.get_figheight() * 72
    items = sorted(items, key=lambda q: q[0]); gap = [(q[1].count("\n") + 1) * 19 / hpx * (hi - lo) for q in items]
    pos = [q[0] for q in items]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i-1] + (gap[i] + gap[i-1]) / 2)
    over = pos[-1] + gap[-1] / 2 - hi
    if over > 0:
        pos[-1] -= over
        for i in range(len(pos) - 2, -1, -1):
            pos[i] = min(pos[i], pos[i+1] - (gap[i] + gap[i+1]) / 2)
    tr = ax.get_yaxis_transform()
    for (y, s, col), p in zip(items, pos):
        ax.annotate(s, xy=(1.0, min(max(y, lo), hi)), xycoords=tr, xytext=(x_text, p), textcoords=tr, va="center", ha="left",
                    fontsize=15, color=col, arrowprops=dict(arrowstyle="-", color=col, lw=.8, relpos=(0, .5), shrinkA=0, shrinkB=0), annotation_clip=False)


def hline(ax, y, col, ls="-", lw=1.8, x0=None):
    a, b = ax.get_xlim()
    ax.hlines(y, a if x0 is None else x0, b, color=col, ls=ls, lw=lw, zorder=4)


def ylim(ax, x, a, b, extra=()):
    lo, hi = x.l.iloc[a:b].min(), x.h.iloc[a:b].max()
    for v in extra:
        lo, hi = min(lo, v), max(hi, v)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)


def figure(tag, sc, group, height, title):
    fig = plt.figure(figsize=(20, height), dpi=80)
    fig.text(.5, 1 - .25 / height, f"{tag}  {SIDE[sc['r']['side']]}の場面  判断 {sc['NOW']:%Y-%m-%d %H:%M}（日本時間）  値段 {sc['r']['price']}", ha="center", va="top", fontsize=26, weight="bold")
    fig.text(.5, 1 - .75 / height, title, ha="center", va="top", fontsize=21)
    fig.text(.5, .12 / height, FOOT, ha="center", va="bottom", fontsize=17, color="#a00000")
    return fig


def axes(fig, top_in, h_in, left=.06, width=.73):
    H_ = fig.get_figheight()
    return fig.add_axes([left, 1 - (top_in + h_in) / H_, width, h_in / H_])


def save(fig, tag, group):
    fig.savefig(OUT / f"{tag}_{group}.png"); plt.close(fig)


# ---------------- 1. directions ----------------
def p_dir(tag, sc):
    r, X = sc["r"], sc["X"]
    fig = figure(tag, sc, "dir", 30, "向き（K07 K08 K13 K14 K15）  ▲▼=プログラムの山と谷（左右5本）　青線=実体で割れたら向きが変わる値段　紫の縦線=最後に向きが変わった足")
    for p, (tf, col, nbar) in enumerate((("W", "K07_weekly_dir", 110), ("D", "K07_daily_dir", 130), ("H4", "K07_h4_dir", 150), ("H1", "K07_h1_dir", 160))):
        x = X[tf]; n = len(x); d = dow.direction(x); T, L = dow.pivots(x)
        st, org, base, flip = (int(d[k][-1]) for k in ("state", "origin", "base", "flip"))
        a = max(0, n - nbar)
        if st: a = max(0, min(a, flip - 15, base - 15 if base >= 0 else a))
        ax = axes(fig, 1.9 + p * 6.9, 5.6)
        candles(ax, x, a, n); ylim(ax, x, a, n)
        rg = ax.get_ylim()[1] - ax.get_ylim()[0]
        for js, arr, m, col_, off in ((T, x.h, "v", "#c00000", 1), (L, x.l, "^", "#007a00", -1)):
            q = [i for i in js if i >= a]
            ax.plot(q, arr.iloc[q] + off * rg * .035, m, color=col_, ms=11, zorder=6)
        lab = []
        word = {1: "上（買いの向き）", -1: "下（売りの向き）", 0: "まだ決まらない"}[st]
        if st:
            ax.axvline(flip, color="#7a00cc", lw=2, ls="--")
            if base >= 0:
                v = float((x.l if st > 0 else x.h).iloc[base]); hline(ax, v, "#0044dd", x0=base)
                lab.append((v, f"{'押し安値' if st > 0 else '戻り高値'} {v:.3f}", "#0044dd"))
        lab.append((float(x.c.iloc[-1]), f"最後の終値 {x.c.iloc[-1]:.3f}", "black"))
        rlabels(ax, lab)
        ax.set_title(f"K07 {NAME[tf]}の向き：プログラム＝{word}（{SIDE[r['side']]}に対して {j(r[col])}）", fontsize=20, loc="left")
    save(fig, tag, "dir")


# ---------------- 2. wave / levels / trendline ----------------
def line_candidates(wl, sg, A, body_rule=True):
    low = (wl.l if sg > 0 else -wl.h).values; body = (np.minimum(wl.o, wl.c) if sg > 0 else -np.maximum(wl.o, wl.c)).values
    n = len(wl); s0 = int(np.argmin(low)); out = []
    for e in range(s0 + 20, n):
        sl = (low[e] - low[s0]) / (e - s0); ln = low[s0] + sl * (np.arange(n) - s0)
        if sl <= 0 or (body_rule and (body[s0:e+1] < ln[s0:e+1] - .02).any()): continue
        tc = []
        for i in range(s0 + 3, e - 2):
            if abs(low[i] - ln[i]) <= .25 * A and (not tc or i - tc[-1] >= 4): tc.append(i)
        if len(tc) >= 2: out.append((sl, e, tc))
    return s0, low, out


def p_wave(tag, sc):
    r, X, C, s = sc["r"], sc["X"], sc["C"], sc["s"]; sg, A, nd, pb, pbi, Ei = (s[k] for k in ("sg", "A", "nd", "pb", "pbi", "Ei"))
    dtf, ttf = C.c["dtf"], C.c["ttf"]; d, x = X[dtf], X[ttf]
    fig = figure(tag, sc, "wave", 27, f"波の戻り（K31）・斜め線（K17 K18 K20 K22）・横の帯（K23 K36）　土台は{NAME[dtf]}")
    ib = lambda i: int(np.searchsorted(d.end.values, x.end.values[i], "left"))   # trigger bar -> direction bar
    ip = min(ib(pbi), len(d) - 1)
    # A: legs
    ax = axes(fig, 2.0, 7.2)
    s0 = None
    if r.get("whole_leg_start") != "":
        S, F = float(r["whole_leg_start"]), float(r["whole_leg_end"])
        col = d.l if sg > 0 else d.h; cand = np.flatnonzero(np.abs(col.values - S) < .0006)
        s0 = int(cand[-1]) if len(cand) else int(X["dir"][dtf]["origin"][nd-1])
        col2 = d.h if sg > 0 else d.l; cand = np.flatnonzero(np.abs(col2.values - F) < .0006); iF = int(cand[cand >= s0][-1]) if (cand >= s0).any() else ip
    a = max(0, min(nd - 110, (s0 - 25) if s0 is not None else nd - 110))
    candles(ax, d, a, nd); extra = [pb]
    lab = [(pb, f"戻りの先 {pb:.3f}", "#c00000")]
    if s0 is not None: extra += [S, F]
    ylim(ax, d, a, nd, extra)
    ax.plot(ip, pb, "o", ms=14, color="#c00000", zorder=8)
    if s0 is not None:
        ax.annotate("", (iF, F), (s0, S), arrowprops=dict(arrowstyle="-|>", color="#0044dd", lw=3), zorder=7)
        for f, c_ in ((.5, "#e08000"), (.618, "#e08000"), (.786, "#7a00cc")):
            v = F - f * (F - S); hline(ax, v, c_, "--", x0=s0); lab.append((v, f"{f*100:g}% {v:.3f}", c_))
        lab += [(S, f"全体の波の始点 {S:.3f}", "#0044dd"), (F, f"全体の波の終点 {F:.3f}", "#0044dd")]
    last_txt = "直近の波の戻り：なし"
    for b in C.piv[sg][nd - 1]:
        start = d.t.iat[b] - JST
        a0 = int(np.searchsorted(x.end.values, np.datetime64(start), "right")); z = int(np.searchsorted(x.end.values, np.datetime64(d.end.iat[b]), "right"))
        eb = a0 + int(np.argmin(sg * (x.l if sg > 0 else x.h).values[a0:max(z, a0 + 1)]))
        if eb < Ei:
            if r.get("depth_last_pct") != "":
                S2 = float((x.l if sg > 0 else x.h).iat[eb]); seg = (x.h if sg > 0 else x.l).values[eb:pbi+1]; k2 = eb + int(np.argmax(sg * seg)); F2 = float(x[("h" if sg > 0 else "l")].iat[k2])
                ax.annotate("", (min(ib(k2), nd-1), F2), (b, S2), arrowprops=dict(arrowstyle="-|>", color="#007a00", lw=2.5, ls="--"), zorder=7)
                lab.append((S2, f"直近の波の始点 {S2:.3f}", "#007a00"))
                last_txt = f"直近の波（緑の点線）の戻り {r['depth_last_pct']}%（50〜61.8に入る={j(r['last_in_50_618'])}）"
            break
    rlabels(ax, lab)
    ax.set_title(f"K31 全体の波（青矢印）の戻り {r.get('K31_depth_whole_pct') or '空欄'}%　50%到達={j(r.get('K31_reached_50',''))}　50〜61.8の中={j(r.get('K31_in_50_618',''))}　78.6超え={j(r.get('K53_beyond_786',''))}\n{last_txt}", fontsize=19, loc="left")
    # B: trendline
    NOW = sc["NOW"]
    if dtf == "H4":
        off = int(np.searchsorted(d.t.values[:nd], np.datetime64((NOW - H("35D")).normalize()), "left")); wlab = "直近35日"
    else:
        off = max(0, nd - 150); wlab = "直近150本"
    wl = d.iloc[off:nd].reset_index(drop=True)
    ax = axes(fig, 10.9, 7.2); candles(ax, d, off, nd); ylim(ax, d, off, nd)
    yl = ax.get_ylim(); lab = []
    L = gen.trendline(wl, sg, A) if len(wl) > 25 else None
    s0l, low, cand = line_candidates(wl, sg, A); _, _, cand2 = line_candidates(wl, sg, A, False)
    k = np.arange(s0l, len(wl))
    def draw(sl, col, ls, lw):
        ax.plot(off + k, sg * (low[s0l] + sl * (k - s0l)), color=col, ls=ls, lw=lw, zorder=5)
    have = {e for _, e, _ in cand}
    only = [c for c in cand2 if c[1] not in have]
    for c in sorted(cand, reverse=True)[1:6]: draw(c[0], "#999", "-", 1)
    if only:
        sl, e, tc = max(only); draw(sl, "#b86000", "--", 2.2)
        ax.plot([off + i for i in [s0l, e]], [sg * low[s0l], sg * low[e]], "D", ms=9, color="#b86000", zorder=7)
    if L:
        draw(sg * L["sl"], "#0044dd", "-", 3)
        ax.plot([off + L["s0"], off + L["e"]], [sg * low[L["s0"]], sg * low[L["e"]]], "s", ms=13, color="#0044dd", zorder=8)
        ax.plot([off + i for i in L["touches"]], [sg * low[i] for i in L["touches"]], "o", ms=17, mfc="none", mec="#0044dd", mew=3, zorder=8)
        if L["broke"] is not None: ax.axvline(off + L["broke"], color="#c00000", ls=":", lw=2.5)
    else:
        ax.plot(off + s0l, sg * low[s0l], "s", ms=13, color="#0044dd")
    ax.plot(ip, pb, "o", ms=14, color="#c00000", zorder=8); ax.set_ylim(yl)
    ax.set_title(f"K17 斜め線（{wlab}）：線がある={j(r['K17_line_exists'])}　戻りの先が線に触れた={j(r.get('K17_line_touched','空欄'))}　割れた={j(r['K17_line_broken'])}\n"
                 f"青=採用した線（■端 ○触れた所 赤点線=割れた足）　灰=他の候補{len(cand)}本の一部(K18)　茶点線=「実体がはみ出さない」条件だけで落ちた線の中の一番急な線（{len(only)}本）(K20)", fontsize=17, loc="left")
    # C: bands
    w, wa_ = C.window(dtf, nd, C.c["far"]); cl = w.c.values; width = .25 * A; lo, hi = pb - .5 * A, pb + .5 * A
    hit = lambda q: q["hi"] >= lo - 1e-9 and q["lo"] <= hi + 1e-9
    touch = [q for q in find.bands(w, width, "HL", lo=lo - width, hi=hi + width) if hit(q)]
    tb = max(touch, key=lambda q: q["n"], default=None)
    a2 = max(wa_, nd - 420)
    if tb: a2 = max(0, min(a2, wa_ + min(tb["bars"]) - 10))     # every counted touch must be on the picture
    ax = axes(fig, 19.2, 6.4); candles(ax, d, a2, nd); ylim(ax, d, a2, nd, [pb]); lab = [(pb, f"戻りの先 {pb:.3f}", "#c00000")]
    a_, b_ = ax.get_xlim()
    ax.add_patch(Rectangle((a_, lo), b_ - a_, hi - lo, color="#c00000", alpha=.07, zorder=1))
    if tb:
        ax.add_patch(Rectangle((a_, tb["lo"]), b_ - a_, max(tb["hi"] - tb["lo"], .01), color="#0044dd", alpha=.22, zorder=1))
        q = [(wa_ + i, k_) for i, k_ in zip(tb["bars"], tb["kinds"]) if wa_ + i >= a2]
        ax.plot([i for i, _ in q], [d.h.iat[i] if k_ == "H" else d.l.iat[i] for i, k_ in q], "o", ms=15, mfc="none", mec="#0044dd", mew=2.5, zorder=8)
        lab.append(((tb["lo"] + tb["hi"]) / 2, f"帯 {tb['lo']:.3f}〜{tb['hi']:.3f}\n当たり{tb['n']}回(青丸)", "#0044dd"))
    if r["K36_flip_at_pullback"] == "yes":
        fl, fh = float(r["flip_lo"]), float(r["flip_hi"])
        ax.add_patch(Rectangle((a_, fl), b_ - a_, max(fh - fl, .012), color="#e08000", alpha=.45, zorder=1))
        lab.append(((fl + fh) / 2, f"入れ替わりの帯\n{fl:.3f}〜{fh:.3f}", "#b86000"))
    v = round(pb * 2) / 2; hline(ax, v, "#888", ":"); lab.append((v, f"きりのいい値段 {v:.2f}", "#666"))
    ax.plot(ip, pb, "o", ms=14, color="#c00000", zorder=8)
    rlabels(ax, lab)
    ax.set_title(f"K23 戻りの先の帯の当たり {r['K23_band_touches']}回（3回以上={j(r['K23_band_3plus'])}）・きりのいい値段まで {r['pullback_to_round_or_half_pips']}pips\n"
                 f"K36 レジサポ入れ替わりの帯（橙）={j(r['K36_flip_at_pullback'])}　薄赤=プログラムが探した幅（戻りの先±0.5ATR）", fontsize=19, loc="left")
    save(fig, tag, "wave")


# ---------------- 3. walls / stop / target ----------------
def p_walls(tag, sc):
    r, X, C, s = sc["r"], sc["X"], sc["C"], sc["s"]; sg, nd, pb, pbi, i = (s[k] for k in ("sg", "nd", "pb", "pbi", "i"))
    dtf, ttf = C.c["dtf"], C.c["ttf"]; x = X[ttf]; price = float(r["price"])
    fig = figure(tag, sc, "walls", 27, "前の壁（K10）・損切り（K52 K53 K54）・利確（K57）・もうけ÷損（K56）・158-162（K05）")
    stop = float(r["stop"]); t1 = r.get("target1", ""); t2 = r.get("target2", "")
    levels = [(price, f"今の値段 {price:.3f}", "black"), (stop, f"損切り {stop:.3f}\n({r['risk_pips']}pips)", "#c00000")]
    if t1 != "": levels.append((float(t1), f"利確1 {float(t1):.3f}\nもうけ÷損 {r.get('rr1') or '—'}", "#007a00"))
    if t2 != "": levels.append((float(t2), f"利確2 {float(t2):.3f}\nもうけ÷損 {r.get('rr2') or '—'}", "#009a80"))
    ax = axes(fig, 2.0, 7.0)
    a = max(0, min(i - 150, pbi - 30)); candles(ax, x, a, i + 1); ylim(ax, x, a, i + 1, [v for v, _, _ in levels])
    for v, _, c_ in levels: hline(ax, v, c_)
    ax.plot(pbi, pb, "o", ms=14, color="#c00000"); rlabels(ax, levels)
    ax.set_title(f"K52 K53 K56 K57　{NAME[ttf]}：損切り=戻りの先(赤丸){pb:.3f} の外 0.1×{NAME[dtf]}ATR　／　利確1の元: {kind(r['target1_from']) or 'なし'}　利確2=全体の波の終点", fontsize=18, loc="left")
    walls = []
    if r.get("K10_wall_level_pips", "") != "":
        walls.append((price + sg * float(r["K10_wall_level_pips"]) / 100, f"壁(線) {r['K10_wall_level_pips']}pips\n{kind(r['K10_wall_level_kind'])}", "#7a00cc"))
    rn = price + sg * float(r["round_ahead_pips"]) / 100
    walls.append((rn, f"次の丸い円 {rn:.0f}\n{r['round_ahead_pips']}pips", "#888"))
    for p, (tf, nbar, title) in enumerate((("D", 180, "日足"), ("W", 110, "週足"))):
        y = X[tf]; n = len(y); a = max(0, n - nbar)
        ax = axes(fig, 10.8 + p * 7.8, 6.6); candles(ax, y, a, n)
        items = [(price, f"今の値段 {price:.3f}", "black")] + walls
        ylim(ax, y, a, n, [v for v, _, _ in items])
        for v, _, c_ in items: hline(ax, v, c_)
        if ax.get_ylim()[1] > 158 and ax.get_ylim()[0] < 162:
            lo_, hi_ = ax.get_ylim(); ax.axhspan(158, 162, color="#ff0000", alpha=.08); ax.set_ylim(lo_, hi_)
        k = 3 if tf == "D" else 2; v = (y.h if sg > 0 else y.l).values
        sw = [q for q in range(k, n - k) if sg * v[q] >= (sg * v[q-k:q+k+1]).max()]
        ax.plot([q for q in sw if q >= a], [v[q] for q in sw if q >= a], "v" if sg > 0 else "^", ms=10, color="#7a00cc", zorder=7)
        rlabels(ax, items)
        atr_ = r.get("K10_wall_level_atr_d", ""); w3 = r.get("K10_wall_level_within3_d", "")
        ax.set_title(f"K10 {title}：紫の印=プログラムが壁の候補にした{'高値' if sg > 0 else '安値'}　"
                     + (f"壁は日足ATRの{atr_}倍（3倍以内={j(w3)}）" if atr_ != "" else "壁まで（日足ATR）: 空欄") + f"　K05 158-162の中={j(r['K05_in_158_162'])}", fontsize=18, loc="left")
    save(fig, tag, "walls")


def kind(s):
    for a, b in (("H4 near band + D swing", "4時間足の近い帯(日足の山谷あり)"), ("H4 far band + D swing", "4時間足の遠い帯(日足の山谷あり)"),
                 ("H1 near band + H4 swing", "1時間足の近い帯(4時間の山谷あり)"), ("H1 far band + H4 swing", "1時間足の遠い帯(4時間の山谷あり)"),
                 ("daily swing", "日足の山谷"), ("weekly swing", "週足の山谷"), ("D swing", "日足の山谷"), ("H4 swing", "4時間足の山谷"), ("round yen", "丸い円")):
        s = s.replace(a, b)
    return s


# ---------------- 4. entry: trigger timeframe and M5 ----------------
def p_entry(tag, sc):
    r, X, C, s = sc["r"], sc["X"], sc["C"], sc["s"]; sg, nd, A, pb, pbi, i, E, Ei = (s[k] for k in ("sg", "nd", "A", "pb", "pbi", "i", "E", "Ei"))
    dtf, ttf = C.c["dtf"], C.c["ttf"]; x = X[ttf]; M = X["M5"]; am = X["atr"]["M5"]
    fig = figure(tag, sc, "entry", 19, "戻りと合図の足（K24 K40 K42）・5分足の形（K09 K28 K33 K34 K38 K43）・3つの根拠（K29 K30）")
    ax = axes(fig, 2.2, 6.0)
    a = max(0, min(Ei - 20, i - 60)); candles(ax, x, a, i + 1); ylim(ax, x, a, i + 1)
    ax.plot(Ei, E, "D", ms=13, color="#0044dd", zorder=7); ax.plot(pbi, pb, "o", ms=14, color="#c00000", zorder=7)
    prev = float((x.h if sg > 0 else x.l).iat[i-1]); ax.hlines(prev, i - 4, i + 1, color="#e08000", lw=2.5, zorder=6)
    ax.axvspan(i - .5, i + .5, color="#ffcc00", alpha=.35, zorder=1)
    rlabels(ax, [(E, f"戻りの起点E(青◇) {E:.3f}", "#0044dd"), (pb, f"戻りの先(赤丸) {pb:.3f}", "#c00000"), (prev, f"1本前の{'高値' if sg > 0 else '安値'} {prev:.3f}", "#b86000")])
    body = r["trigger_body_atr"]
    ax.set_title(f"K24 {NAME[ttf]}：戻り幅 {r['counter_move_atr']}×{NAME[dtf]}ATR（ATR={r['atr_dir_pips']}pips）　合図の足(黄)の実体 {body}×{NAME[ttf]}ATR　K42 実体1ATR以上={j(r['K42_trigger_body_ge_1atr'])}", fontsize=18, loc="left")
    T = x.end.iat[i]; nm = len(M)
    w0 = int(np.searchsorted(M.end.values, np.datetime64(x.end.iat[Ei] - (H("1h") if ttf == "H1" else H("15min"))), "right"))
    found = None
    knowns = [q["known"] for q in C.dbl[sg]]
    from bisect import bisect_left
    for q in reversed(C.dbl[sg][:bisect_left(knowns, nm)]):
        if q["i2"] < w0: break
        ext = min(q["p1"], q["p2"]) if sg > 0 else max(q["p1"], q["p2"])
        if q["i1"] >= w0 and abs(ext - pb) <= .5 * am[q["i2"]] + 1e-9: found = q; break
    assert ("yes" if found else "no") == r["K34_double_at_pullback"]
    ax = axes(fig, 9.9, 7.6)
    a = max(0, min(w0 - 20, nm - 150))
    if nm - a > 420: a = max(0, min(nm - 420, (found["i1"] - 30) if found else nm - 420))
    candles(ax, M, a, nm); ylim(ax, M, a, nm, [pb])
    ax.axvline(max(w0, a), color="#888", ls="--", lw=2)
    lab = [(pb, f"戻りの先 {pb:.3f}", "#c00000")]; hline(ax, pb, "#c00000", ":")
    word = "二つ底" if sg > 0 else "二つ天井"
    if found:
        ax.plot([found["i1"], found["i2"]], [found["p1"], found["p2"]], "o", ms=18, mfc="none", mec="#0044dd", mew=3.5, zorder=8)
        ax.plot([found["iN"]], [found["neck"]], "s", ms=12, color="#e08000", zorder=8)
        ax.hlines(found["neck"], max(found["i1"], a), nm, color="#e08000", lw=2.5, zorder=5)
        lab.append((found["neck"], f"ネックライン {found['neck']:.3f}", "#b86000"))
        u = np.flatnonzero(sg * (M.c.values[found["i2"]+1:nm] - found["neck"]) > .3 * am[found["i2"]+1:nm])
        if len(u):
            b = found["i2"] + 1 + int(u[0]); ax.axvspan(b - .5, b + .5, color="#00aa00", alpha=.3)
            if b + 1 < nm:
                seg = (M.l if sg > 0 else M.h).values[b+1:nm]; k = b + 1 + int(np.argmin(sg * seg)); ax.plot(k, seg[k-b-1], "X", ms=16, color="#7a00cc", zorder=9)
    rlabels(ax, lab)
    txt = (f"K34 {word}(青丸)={j(r['K34_double_at_pullback'])}　K28 ネックを実体で0.3ATR抜けた(緑の帯)={j(r['K28_neck_broken_03atr'])}・次の足も同じ向き={j(r.get('K28_next_bar_continued',''))}\n"
           f"K43 抜けた後の戻り(紫X) ネックとの差 {r.get('K43_retest_gap_atr','')}ATR・ネックまで戻った={j(r.get('K43_returned_to_neck',''))}　　灰の縦線より右だけ形を探す\n"
           f"K29 A(50〜61.8)={j(r['K29_axis_A_zone'])}　B(形)={j(r['K29_axis_B_shape'])}　C(入れ替わり)={j(r['K29_axis_C_flip'])}　K30 数={r.get('K30_axis_count','')}")
    txt = txt.replace("no shape", "形なし").replace("not broken", "抜けていない")
    ax.set_title(txt, fontsize=18, loc="left")
    save(fig, tag, "entry")


# ---------------- 5. indicators ----------------
def p_ind(tag, sc):
    r, X = sc["r"], sc["X"]
    fig = figure(tag, sc, "ind", 24, "指標（K44 K45）　青=平均20本　橙=平均75本　（「味方/逆」は場面の売買の向きに対して）")
    for p, (tf, q) in enumerate((("H4", "h4"), ("H1", "h1"))):
        x = X[tf]; n = len(x); a = max(0, n - 160); (mac, sig, his, rsi), s20, s75 = sc["C"].ind[tf]; k = np.arange(a, n); top = 1.9 + p * 10.8
        ax = axes(fig, top, 5.0); candles(ax, x, a, n); ylim(ax, x, a, n)
        ax.plot(k, s20[a:n], color="#0044dd", lw=2.5); ax.plot(k, s75[a:n], color="#e08000", lw=2.5)
        g = lambda c_: j(r.get(f"{q}_{c_}", ""))
        ax.set_title(f"{NAME[tf]}：終値と平均20本={g('sma20')}　平均75本={g('sma75')}", fontsize=19, loc="left")
        ax = axes(fig, top + 5.6, 2.2); ax.bar(k, his.values[a:n], color="#aaa"); ax.plot(k, mac.values[a:n], color="#0044dd"); ax.plot(k, sig.values[a:n], color="#c00000")
        ax.axhline(0, color="black", lw=1); ax.set_xlim(a - 1, n + 3); ax.set_xticks([])
        ax.set_title(f"MACD（青）：0より上下={g('macd_sign')}　傾き={g('macd_slope')}　棒の傾き={g('macd_hist_slope')}", fontsize=18, loc="left")
        ax = axes(fig, top + 8.4, 1.8); ax.plot(k, rsi.values[a:n], color="#7a00cc"); ax.set_ylim(0, 100); ax.set_xlim(a - 1, n + 3); ax.set_xticks([]); ax.set_yticks([30, 50, 70]); ax.grid(axis="y")
        z = dict(over70="70より上", under30="30より下", middle="30〜70").get(r.get(f"{q}_rsi_zone", ""), "空欄")
        ax.set_title(f"RSI={r.get(f'{q}_rsi', '') or '空欄'}（{z}）", fontsize=18, loc="left")
    save(fig, tag, "ind")


# ---------------- 6. environment ----------------
def p_env(tag, sc):
    r, X, C = sc["r"], sc["X"], sc["C"]; T = sc["T"]; sg = sc["s"]["sg"]; M = X["M5"]; nm = len(M)
    fig = figure(tag, sc, "env", 22, "直近24時間（K06）・発表予定（K02 K03）・米日の金利差（K01）")
    atrd = float(X["atr"]["D"][-1]) if len(X["D"]) >= 15 else None
    a = max(0, nm - 288 * 5); m0 = int(np.searchsorted(M.end.values, np.datetime64(T - H("24h")), "right"))
    ax = axes(fig, 2.3, 5.0); candles(ax, M, a, nm); ylim(ax, M, a, nm); ax.axvspan(m0, nm, color="#ffcc00", alpha=.18)
    hi_, lo_ = M.h.values[m0:nm].max(), M.l.values[m0:nm].min(); hline(ax, hi_, "#c00000", "--", x0=m0); hline(ax, lo_, "#c00000", "--", x0=m0)
    rlabels(ax, [(hi_, f"24時間の高値 {hi_:.3f}", "#c00000"), (lo_, f"24時間の安値 {lo_:.3f}\n幅 {100*(hi_-lo_):.0f}pips", "#c00000")])
    ax.set_title(f"K06 5分足5日分。黄=直近24時間。値幅は日足ATR({'—' if atrd is None else f'{100*atrd:.0f}pips'})の {r.get('K06_range24h_over_daily_atr') or '空欄'}倍　2倍以上={j(r.get('range24h_ge_2_daily_atr',''))}　24時間の向き={j(r.get('move24h_vs_side',''))}", fontsize=18, loc="left")
    cal = C.cal; near = cal[(cal.utc >= T - H("4D")) & (cal.utc <= T)]
    lines = [f"{(u + JST):%m/%d %H:%M}  {'・'.join(sorted(set(g.Event)))}" for u, g in near.groupby("utc")]
    after = cal[(cal.utc > T) & (cal.utc <= T + H("60min"))]
    body = "\n".join(lines) if lines else "（この表には、直前4日に発表なし）"
    body += f"\n\n判断の後60分以内の予定（時刻表は前から分かる）: {', '.join(sorted(set(after.Event))) if len(after) else 'なし'}"
    body += f"\nプログラム: 米の発表が前後60分にある={j(r.get('K03_us_event_60min',''))}（{r.get('us_events','')}）　日本の発表・日銀=空欄（集めていない）"
    n_by = cal[(cal.utc >= T - H("31D")) & (cal.utc <= T)].Event.value_counts()
    body += "\nこの表にある種類（直前31日の行数）: " + textwrap.fill(", ".join(f"{k}={v}" for k, v in n_by.items()), 100)
    fig.text(.06, 1 - 8.3 / 22, "K02 K03 発表表（米の11系列だけ。直前4日、日本時間）\n\n" + body, va="top", fontsize=17, linespacing=1.6)
    us, jp = C.yl
    nyd = (T.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + H("7h")).normalize()
    u = us[us.index < nyd]; j_ = jp[jp.index <= (nyd.to_period("M") - 1).to_timestamp()]
    ax = axes(fig, 15.0, 5.6)
    if len(u) > 21 and len(j_):
        uu = u.iloc[-150:]
        jv = np.array([jp[jp.index <= (t.to_period("M") - 1).to_timestamp()].iloc[-1] for t in uu.index]); gap = uu.values - jv; k = np.arange(len(uu))
        ax.plot(k, gap, color="#0044dd", lw=2.5); ax.plot([len(k)-21, len(k)-1], [gap[-21], gap[-1]], "o", ms=13, color="#c00000")
        ax.set_xticks(k[::20], [f"{t:%y/%m/%d}" for t in uu.index[::20]], fontsize=14); ax.grid(alpha=.3); ax.set_xlim(-2, len(k) + 3)
        rlabels(ax, [(gap[-21], f"20営業日前 {gap[-21]:.2f}", "#c00000"), (gap[-1], f"直近 {gap[-1]:.2f}", "#c00000")])
        ax.set_title(f"K01 米10年−日本10年(月次・前月分) の差。20営業日の変化 {r.get('yield_gap_change20')} → {SIDE[r['side']]}に対して {j(r.get('K01_yield_gap_dir',''))}（入っているのはこの数字だけ）", fontsize=18, loc="left")
    else:
        ax.set_title("K01 金利差: 空欄", fontsize=18, loc="left")
    save(fig, tag, "env")


def scenes():
    m1 = gen.load_m1()
    broad.CAL = gen.calendar()[["utc", "Event"]]; broad.YL = gen.yields(); broad.CAL_END = broad.CAL.utc.max()
    out = []
    for size in ("BIG", "SMALL"):
        X, fun, sc = broad.build(m1, m1.t.iloc[-1] + H("1min"), size)
        C = broad.Ctx(X, size)
        saved = pd.read_csv(ROOT / f"research_pdca/broad_scenes/tables/scenes_{size}.csv", dtype=str, keep_default_na=False)
        assert len(saved) == len(sc)
        rng = np.random.default_rng(SEED); tries = 0
        while True:
            pick = np.sort(rng.choice(len(sc), 3, replace=False)); tries += 1
            if saved.side.iloc[pick].nunique() == 2: break
        for n, k in enumerate(pick, 1):
            s = sc[k]; r = broad.facts(C, s); row = saved.iloc[k]
            diff = [q for q in r if str(r[q]) != row[q]]
            assert not diff, diff
            T = pd.Timestamp(X[C.c["ttf"]].end.iloc[s["i"]])
            cutX = {q: X[q][X[q].end <= T].reset_index(drop=True) for q in ("W", "D", "H4", "H1", "M15", "M5")}
            cutX["atr"] = {q: X["atr"][q][:len(cutX[q])] for q in X["atr"]}
            cutX["dir"] = {q: {a: v[:len(cutX[q])] for a, v in X["dir"][q].items()} for q in X["dir"]}
            out.append(dict(tag=f"{size}{n}", size=size, k=int(k), draws=tries, s=s, r=r, C=C, X=cutX, T=T, NOW=T + JST))
    return out


if __name__ == "__main__":
    S = scenes()
    want = sys.argv[1:]
    for sc in S:
        print(sc["tag"], "row", sc["k"], "draw", sc["draws"], sc["NOW"], sc["r"]["side"])
        if want and sc["tag"] not in want: continue
        for f in (p_dir, p_wave, p_walls, p_entry, p_ind, p_env): f(sc["tag"], sc)
    pd.DataFrame([dict(scene=q["tag"], row_index=q["k"], **q["r"]) for q in S]).to_csv(HERE / "tables/scenes_checked.csv", index=False)
