"""実験。観測専用 / 売買未使用。直し 3 の 32: 直した列(T9・L8・L9・L10・L13・M16・M17・M19)の絵。1 枚 4 場面、1 場面に 1 列。
その列の数字を出すのに使った足・山谷・線・平均線・値幅に印を描き、右に答えを書く。主の入る時までに閉じた足だけ。結果は描かない。
最後に見る 20 場面(FINAL20B.md)は使わない。前の絵は上書きしない。
python3 -B step_ix_fix3_pics.py   -> docs/research/v7_scenes/step_ix/IX_fix3_01〜04_v2.png と IX_M16_01_v3.png"""
import io
import sys
from pathlib import Path
sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent; ROOT = CODE.parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(CODE))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from picture_gate import headline, IF_WORDS, NOTICE      # noqa: E402
import step_ix_l as L                                     # noqa: E402
import step_ix_m2 as I                                    # noqa: E402
import step_ix_tf as S                                    # noqa: E402

plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False, "font.size": 9})
OUT = ROOT / "docs/research/v7_scenes/step_ix"; TAB = CODE.parent / "tables"
L.WORK = I.WORK                                           # 下書きは自分のフォルダ
UP, DN = "#118833", "#cc2222"; BLUE, ORG, PUR = "#0571b0", "#e08214", "#7b3294"
LAST20 = set(next(l for l in (CODE.parent / "FINAL20B.md").read_text(encoding="utf-8").splitlines() if l.startswith("- 20 場面:")).split(":", 1)[1].split())
rd = lambda f: pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False).set_index("id")
NS = lambda s: np.datetime64(str(s)[:16], "ns")


def jst(t, f="%m/%d %H:%M"):
    return (pd.Timestamp(t) + pd.Timedelta("9h")).strftime(f)


def candles(ax, o, h, l, c, end, ticks=5):
    x = np.arange(len(c)); col = np.where(c >= o, UP, DN)
    ax.vlines(x, l, h, colors=col, lw=.8)
    ax.bar(x, np.maximum(np.abs(c - o), .002), bottom=np.minimum(o, c), width=.7, color=col)
    t = [int(v) for v in np.linspace(0, len(c) - 1, ticks)]
    ax.set_xticks(t); ax.set_xticklabels([jst(end[i]) for i in t], fontsize=7)
    ax.set_xlim(-1, len(c) * 1.2); ax.tick_params(axis="y", labelsize=7.5); ax.grid(alpha=.2)


def hl(ax, n, y, text, col="black", ls="-", lw=1.0):
    ax.axhline(y, color=col, ls=ls, lw=lw)
    ax.text(n * 1.005, y, f"{text} {y:.3f}", color=col, fontsize=7.5, va="center")


def yfit(ax, lows, highs, pad=.08):
    lo, hi = min(lows), max(highs); p = (hi - lo) * pad; ax.set_ylim(lo - p, hi + p)


def mark(ax, x, y, text, col, up, gap=14, size=8.5):
    ax.annotate(text, (x, y), xytext=(0, gap if up else -gap), textcoords="offset points", ha="center", va="center", color=col, fontsize=size,
                fontweight="bold", arrowprops=dict(arrowstyle="->", color=col, lw=.9))


class C:
    """全部の材料。"""
    def __init__(self):
        M = rd("step_dw7_main.csv.gz"); self.M = M[M["組_合わせ"] == "主"]
        self.T = rd("step_ix_tf.csv.gz"); self.Lt = rd("step_ix_l.csv.gz"); self.m2 = rd("step_ix_m2.csv.gz"); self.k31 = rd("step_gb5_cols.csv.gz")
        _x, self.d = I.base(); self.B = L.build_bars(L.load_m1()); self.Q = {q["id"]: q for q in L.materials()}
        self.tb = S.Bars(S.load_bars()); self.m1 = I.read_m1().set_index("t")

    def scene(self, i):
        r = self.M.loc[i]; return NS(r["入る時刻_utc"]), 1 if r["向き"] == "買い" else -1, float(r["入る値段"]), float(r["損切り"]), float(r["利確"])

    def m15(self, T, days):
        x = self.m1[(self.m1.index >= pd.Timestamp(T) - pd.Timedelta(days=days)) & (self.m1.index < pd.Timestamp(T))]
        g = x.resample("15min").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
        return g[g.index + pd.Timedelta("15min") <= pd.Timestamp(T)]


def lbars(c, tf, T, a=None, num=60):
    b = c.B[tf]; n = L.nclosed(b, T); a = max(n - num, 0) if a is None else max(a, 0)
    return b, a, n, (b["o"][a:n], b["h"][a:n], b["l"][a:n], b["c"][a:n], b["end"][a:n])


def entry_lines(ax, n, E, SL=None, TP=None):
    hl(ax, n, E, IF_WORDS["入る"], "black", "-", .9)
    if SL is not None: hl(ax, n, SL, IF_WORDS["損切り"], "#a50f15", "--", .9)
    if TP is not None: hl(ax, n, TP, IF_WORDS["利確"], "#0b6e2d", "--", .9)


# ---------------- 列ごと ----------------
def t9(c, i, ax, ax2):
    T, sg, E, SL, TP = c.scene(i); o = c.T.loc[i]; day = S.today_label(pd.Timestamp(T))
    start = day - pd.Timedelta("2h") - (pd.Timedelta("2D") if day.dayofweek == 0 else pd.Timedelta(0))
    g = c.m15(T, 5); a = max(g.index.searchsorted(start) - 24, 0); g = g.iloc[a:]
    candles(ax, g.BidOpen.values, g.BidHigh.values, g.BidLow.values, g.BidClose.values, (g.index + pd.Timedelta("15min")).values, 4)
    n = len(g); s = g.index.searchsorted(start); hi, lo = float(o["T9_今日の高値"]), float(o["T9_今日の安値"])
    ax.axvline(s - .5, color="#555555", lw=1.2); ax.text(s, .02, "今日の始まり(朝7時)", transform=ax.get_xaxis_transform(), fontsize=7.5, rotation=90, va="bottom")
    for y, t_, va in ((hi, "今日の高値", "bottom"), (lo, "今日の安値", "top")):
        ax.axhline(y, color="#555555", ls=":", lw=1); ax.text(0, y, f"{t_} {y:.3f}", fontsize=7.5, color="#333333", va=va)
    entry_lines(ax, n, E, TP=TP)
    top, bot = max(hi, TP), min(lo, TP)
    ax.annotate("", (n * .985, top), (n * .985, bot), arrowprops=dict(arrowstyle="<->", color=BLUE, lw=2))
    ax.text(n * .975, (top + bot) / 2, f"利確に着いた時の\n今日の幅 {100 * (top - bot):.1f}p", color=BLUE, fontsize=8, ha="right", va="center", bbox=dict(fc="white", ec="none", alpha=.8))
    yfit(ax, [lo, TP, E, g.BidLow.min()], [hi, TP, E, g.BidHigh.max()]); ax.set_title("15分足(入る前だけ)。青い矢印 = 分子", fontsize=8.5)
    D = c.tb.day[c.tb.day.index < day]; atr = float(D.atr.iloc[-1]); k = D.iloc[-14:]
    x = np.arange(len(k)); pc = D.c.shift(1).iloc[-14:]
    tr = np.maximum(k.h, pc) - np.minimum(k.l, pc)
    ax2.bar(x, 100 * tr, color=["#bbbbbb" if j else "#fdae61" for j in range(len(k))])
    ax2.axhline(100 * atr, color=PUR, lw=1.5); ax2.text(len(k) - .5, 100 * atr, f"ATR14 {100 * atr:.1f}p", color=PUR, fontsize=8, ha="right", va="bottom")
    ax2.set_xticks(x[::2]); ax2.set_xticklabels([f"{d:%m/%d}" for d in k.index[::2]], fontsize=7, rotation=45); ax2.tick_params(axis="y", labelsize=7.5)
    first = k.index[0]
    ax2.set_title(f"前の14日の日足の値幅(pips)。橙 = 窓の始まり {first:%m/%d}\nデータの穴 06/30〜07/09(UTC)", fontsize=8)
    return [f"答え T9 = {o['T9']}(小さいほど良いはず)", f"今日の高値 {hi:.3f} 安値 {lo:.3f}", f"利確 {TP:.3f}", f"幅 {100 * (top - bot):.1f}p ÷ ATR14 {100 * atr:.1f}p",
            f"= {(top - bot) / atr:.3f}", f"直し3の前: {o['T9_前3'] or '(空 = 穴で分からない)'}"]


def l8(c, i, ax, ax2):
    T, sg, E, SL, TP = c.scene(i); o = c.Lt.loc[i]; q = c.Q[i]; m5 = c.B["M5"]; e5 = m5["end"]
    at_k, at_j, ia, sl = L.line_fns(c.B, q); n5 = L.nclosed(m5, T)
    brk = int(np.searchsorted(e5, NS(q["brk"]), "left")); tch = int(np.searchsorted(e5, NS(q["ret"]), "left"))
    p = int(np.searchsorted(e5, NS(o["L7_進んだ時刻"]), "left")); a = max(brk - 10, 0)
    candles(ax, m5["o"][a:n5], m5["h"][a:n5], m5["l"][a:n5], m5["c"][a:n5], e5[a:n5], 6); n = n5 - a
    ax.plot(np.arange(n), [at_j(k) for k in range(a, n5)], color=BLUE, lw=1.2); ax.text(0, at_j(a), "線", color=BLUE, fontsize=8, va="bottom")
    ext = float(o["L7_進んだ値段"]); mark(ax, p - a, ext, "一番進んだ所", "black", sg > 0, 30); mark(ax, tch - a, float(m5["l" if sg > 0 else "h"][tch]), "線に触れた", "black", sg < 0, 30)
    ax.axvspan(p - a, tch - a, color="#fff2b3", alpha=.5, zorder=0)
    first_w, second_w = ("谷", "山") if sg > 0 else ("山", "谷")
    names = []
    for num, pair in enumerate(o["L8_点"].split(), 1):
        pts = []
        for hm, w, col, key in zip(pair.split("/"), (first_w, second_w), (ORG, PUR), (("l", "h") if sg > 0 else ("h", "l"))):
            j = next(k for k in range(p + 1, tch) if str(e5[k])[11:16] == hm); y = float(m5[key][j]); pts.append((j - a, y))
            mark(ax, j - a, y, f"{w}{num}", col, key == "h")
        ax.plot([pts[0][0], pts[1][0]], [pts[0][1], pts[1][1]], color=PUR, lw=1, ls=":")
        names.append(f"{num}段目: {first_w} {jst(e5[a + pts[0][0]], '%H:%M')} {pts[0][1]:.3f} → {second_w} {jst(e5[a + pts[1][0]], '%H:%M')} {pts[1][1]:.3f}")
    entry_lines(ax, n, E)
    yfit(ax, [m5["l"][a:n5].min(), E], [m5["h"][a:n5].max(), E], .2); ax.set_title("5分足。黄 = 数える区間(一番進んだ所〜線に触れる足)", fontsize=8.5)
    return [f"答え L8 = {o['L8']} 段(多いほど良いはず)", f"{first_w}→{second_w}の組を数える(左右2本で確定)"] + names + [f"直し2の前: {o.get('L8_前2', o.get('L8_前', ''))}  直し1の前: {o.get('L8_前', '')}"]


def _days(c, T, E, ax, days):
    q = c.B["H1"]; n = L.nclosed(q, T); dk = L.keys(T, 入る時=True)[2]
    a = int(np.searchsorted(q["end"], np.datetime64(dk - pd.Timedelta(days=days), "ns"), "left"))
    candles(ax, q["o"][a:n], q["h"][a:n], q["l"][a:n], q["c"][a:n], q["end"][a:n], 5)
    return q, a, n, dk


def _span(ax, q, a, n, start, z, col, text):
    i = int(np.searchsorted(q["start"][a:n], np.datetime64(start, "ns"), "left")); j = int(np.searchsorted(q["start"][a:n], np.datetime64(z, "ns"), "left"))
    if j > i:
        ax.axvspan(i - .5, j - .5, color=col, alpha=.4, zorder=0); ax.text((i + j) / 2, .98, text, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8)


def prevday(dk):
    p = dk - pd.Timedelta(days=3 if dk.dayofweek == 0 else 1)
    return p - pd.Timedelta(hours=48 if p.dayofweek == 0 else 2), p + pd.Timedelta("22h")


def l9(c, i, ax, ax2):
    T, sg, E, SL, TP = c.scene(i); o = c.Lt.loc[i]
    q, a, n, dk = _days(c, T, E, ax, 4); m = n - a
    h, l = float(o["L9_前日高"]), float(o["L9_前日安"]); half = (h + l) / 2
    _span(ax, q, a, n, *prevday(dk), "#d6e6ff", "前の日")
    hl(ax, m, h, "前日高", PUR, "-", 1.3); hl(ax, m, l, "前日安", PUR, "-", 1.3); hl(ax, m, half, "前日の半分", PUR, ":")
    entry_lines(ax, m, E); ax.plot(m - .5, E, "<", color="black", ms=8)
    yfit(ax, [q["l"][a:n].min(), l, E], [q["h"][a:n].max(), h, E]); ax.set_title("1時間足。青 = 前の日(朝7時区切り)。紫 = 使う高値・安値", fontsize=8.5)
    lead = h if sg > 0 else l
    why = (f"入る値段が前の日の{'高値を上' if sg > 0 else '安値を下'}に越えた外 = 2" if sg * (E - lead) > 1e-9 else
           "中で、入る向きの半分 = 1" if o["L9"] == "1" else "そのほか = 0")
    return [f"答え L9 = {o['L9']}(大きいほど良いはず)", f"向き {'買い' if sg > 0 else '売り'}  入る値段 {E:.3f}", f"前日高 {h:.3f}  前日安 {l:.3f}", f"前日の半分 {half:.3f}", why,
            f"直し1の前: {o['L9_前'] or '(空)'}  直し2の前: {o.get('L9_前2', '') or '(空)'}"]


def l10(c, i, ax, ax2):
    T, sg, E, SL, TP = c.scene(i); o = c.Lt.loc[i]; dk = L.keys(T, 入る時=True)[2]; wk = dk - pd.Timedelta(days=dk.dayofweek)
    q, a, n, dk = _days(c, T, E, ax, dk.dayofweek + 7); m = n - a
    pdv = L.prev_of(c.B, "D", L.keys(T, 入る時=True)[0]); pw = L.prev_of(c.B, "W", L.keys(T, 入る時=True)[1])
    pws = wk - pd.Timedelta("7D")
    _span(ax, q, a, n, pws - pd.Timedelta("2D"), pws + pd.Timedelta("4D22h"), "#eeeeee", "前の週")
    _span(ax, q, a, n, *prevday(dk), "#d6e6ff", "前の日")
    ax.axhspan(min(E, TP), max(E, TP), color="#c7e9c0", alpha=.35, zorder=0)
    names = ("前日高", "前週高") if sg > 0 else ("前日安", "前週安")
    lv = dict(前日高=pdv[0], 前日安=pdv[1], 前週高=pw[0], 前週安=pw[1])
    for k, v in lv.items(): hl(ax, m, v, k, PUR if k in names else "#999999", "-" if k in names else ":", 1.3 if k in names else .9)
    entry_lines(ax, m, E, TP=TP)
    yfit(ax, [q["l"][a:n].min(), E, TP, *lv.values()], [q["h"][a:n].max(), E, TP, *lv.values()])
    ax.set_title("1時間足。緑の帯 = 入る値段と利確の間。紫 = 見る線(買いは高値、売りは安値)", fontsize=8.5)
    return [f"答え L10 = {o['L10']}(無しが良いはず)", f"向き {'買い' if sg > 0 else '売り'}", f"入る {E:.3f} → 利確 {TP:.3f}",
            f"見る線: {names[0]} {lv[names[0]]:.3f}", f"        {names[1]} {lv[names[1]]:.3f}", f"帯の中にある線: {o['L10_間の線'] or 'なし'}",
            f"直し1の前: {o['L10_前']}  直し2の前: {o.get('L10_前2', '')}"]


def l13(c, i, ax, ax2):
    T, sg, E, SL, TP = c.scene(i); o = c.Lt.loc[i]; dk = L.keys(T, 入る時=True)[2]; wk = dk - pd.Timedelta(days=dk.dayofweek)
    q, a, n, dk = _days(c, T, E, ax, dk.dayofweek + 4); m = n - a
    do, wo = float(o["L13_日の始値"]), float(o["L13_週の始値"])
    wstart = wk - pd.Timedelta("2D"); dstart = wstart if dk.dayofweek == 0 else dk - pd.Timedelta("2h")
    for t, text, col, y, gap in ((wstart, "週の始まり", ORG, wo, 46), (dstart, "今日の始まり", PUR, do, 26)):
        j = int(np.searchsorted(q["start"][a:n], np.datetime64(t, "ns"), "left")); ax.axvline(j - .5, color=col, lw=1, ls=":")
        mark(ax, j, y, f"{text} {jst(t, '%m/%d %H:%M')}の後の最初の足" if text == "週の始まり" else text, col, col == ORG, gap, 7.5)
    hl(ax, m, wo, "週の始値", ORG, "-", 1.3); hl(ax, m, do, "日の始値", PUR, "-", 1.3); entry_lines(ax, m, E); ax.plot(m - .5, E, "<", color="black", ms=8)
    yfit(ax, [q["l"][a:n].min(), E, do, wo], [q["h"][a:n].max(), E, do, wo]); ax.set_title("1時間足。橙 = 今週の始値、紫 = 今日の始値", fontsize=8.5)
    yn = lambda v: "入る向きの側(+1)" if sg * (E - v) > 1e-9 else "逆の側か同じ(0)"
    return [f"答え L13 = {o['L13']}(大きいほど良いはず)", f"向き {'買い' if sg > 0 else '売り'}  入る値段 {E:.3f}", f"日の始値 {do:.3f}: {yn(do)}", f"週の始値 {wo:.3f}: {yn(wo)}",
            f"直し1の前: {o['L13_前']}  直し2の前: {o.get('L13_前2', '')}"]


def m16(c, i, ax, ax2):
    T, sg, E, SL, TP = c.scene(i); o = c.m2.loc[i]; d = c.d; n = d.n_at("M5", T); end = d.end["M5"]
    idx = lambda t: int(np.searchsorted(end, NS(t), "left"))
    i1, i2 = idx(o["M16_前の時刻"]), idx(o["M16_後の時刻"]); a = max(min(i1 - 12, n - 50), 0)
    candles(ax, *(v[a:n] for v in d.arr["M5"]), end[a:n], 6); m = n - a
    key = 2 if sg > 0 else 1; v = d.arr["M5"][key]; w = "谷" if sg > 0 else "山"
    allp = np.array(sorted(I.read.pivots(d, "M5")[1 if sg > 0 else 0])); allp = allp[(allp >= a) & (allp + I.read.WING["M5"] <= n - 1)]
    ax.plot(allp - a, v[allp], "o", mfc="none", mec="#555555", ms=7)
    for q, name, y in ((i1, "前", float(o["M16_前の値段"])), (i2, "後", float(o["M16_後の値段"]))):
        mark(ax, q - a, y, f"{w}{name} {y:.3f}", BLUE, sg < 0, 24)
    ax.plot([i1 - a, i2 - a], [float(o["M16_前の値段"]), float(o["M16_後の値段"])], color=BLUE, lw=1.4)
    yfit(ax, [d.arr["M5"][2][a:n].min() - (.03 if sg > 0 else 0), E], [d.arr["M5"][1][a:n].max() + (.03 if sg < 0 else 0), E]); entry_lines(ax, m, E)
    ax.set_title(f"5分足。○ = 確定した{w}(左右2本)。青 = 比べる直近の2つ", fontsize=8.5)
    word = "切り上がり" if sg > 0 else "切り下がり"
    b, z = float(o["M16_前の値段"]), float(o["M16_後の値段"])
    return [f"答え M16 = {o['M16']}(○が良いはず)", f"向き {'買い' if sg > 0 else '売り'}(見るのは{w})", f"前の{w} {jst(o['M16_前の時刻'], '%H:%M')} {b:.3f}", f"後の{w} {jst(o['M16_後の時刻'], '%H:%M')} {z:.3f}",
            f"{word}{'している' if sg * (z - b) > 1e-9 else 'していない'}", "同じ値で間に反対側の点が無い物は", "1つにまとめる(古い方を残す)",
            f"直し1の前: {o['M16_前']}  直し2の前: {o.get('M16_前2', '')}"]


def m17(c, i, ax, ax2):
    T, sg, E, SL, TP = c.scene(i); o = c.m2.loc[i]; d = c.d; n = d.n_at("H1", T); a = n - 70
    candles(ax, *(v[a:n] for v in d.arr["H1"]), d.end["H1"][a:n], 5); m = n - a
    lp, atr = float(o["M17_線の値段"]), float(o["M17_ATR_pips"]) / 100
    ax.axhspan(lp - .25 * atr, lp + .25 * atr, color=BLUE, alpha=.18); ax.axhline(lp, color=BLUE, lw=1); ax.text(0, lp - .25 * atr, f"線(入る時) {lp:.3f}", color=BLUE, fontsize=7.5, va="top")
    s = pd.Series(d.arr["H1"][3][:n])
    for p, col in ((20, ORG), (75, PUR)): ax.plot(np.arange(m), s.rolling(p).mean().values[a:n], color=col, lw=1, label=f"1時間{p}本平均")
    vals = []
    for key, name, col, marker in (("H1_20", "1時間20", ORG, "o"), ("H1_75", "1時間75", PUR, "o"), ("H4_20", "4時間20", "#b35806", "D"), ("H4_75", "4時間75", "#2d004b", "D")):
        v = float(o[f"M17_{key}"]); hit = abs(v - lp) <= .25 * atr + 1e-9; vals.append((name, v, hit))
        ax.plot(m + (1 if key.startswith("H1") else 4), v, marker, color=col, ms=7)
    ax.legend(fontsize=7, loc="upper left")
    ys = [v for _n, v, _h in vals]
    yfit(ax, [d.arr["H1"][2][a:n].min(), lp, *ys], [d.arr["H1"][1][a:n].max(), lp, *ys])
    ax.set_title("1時間足。青い帯 = 線±0.25×1時間ATR。右の点 = 入る時の平均(丸1時間・ひし形4時間)", fontsize=8.5)
    return [f"答え M17 = {o['M17']} 本(多いほど良いはず)", f"線 {lp:.3f}  帯 ±{25 * atr:.1f}p", f"帯 {lp - .25 * atr:.3f}〜{lp + .25 * atr:.3f}"] + \
           [f"{n_} {v:.3f}  {'帯の中' if h else '外 ' + format(100 * abs(v - lp), '.1f') + 'p'}" for n_, v, h in vals] + [f"直し1の前: {o['M17_前']}  直し2の前: {o.get('M17_前2', '')}"]


def m19(c, i, ax, ax2):
    T, sg, E, SL, TP = c.scene(i); o = c.m2.loc[i]; d = c.d; n = d.n_at("H4", T); end = d.end["H4"]
    idx = lambda t: int(np.searchsorted(end, NS(t), "left"))
    s, z, j = idx(o["M19_波の始まりの時刻"]), min(idx(o["M19_波の終わりの時刻"]), n - 1), idx(o["M19_前の山谷の時刻"])
    k31p = float(c.k31.at[i, "K31_波の始まりの値段"]); k31t = c.k31.at[i, "K31_波の始まりの時刻"]; s2 = idx(k31t)
    a = max(min(j, s2 if s2 > n - 250 else j) - 8, 0)
    candles(ax, *(v[a:n] for v in d.arr["H4"]), end[a:n], 5); m = n - a
    v = float(o["M19_前の山谷の値段"]); w = "山" if sg > 0 else "谷"
    ax.plot([j - a, m], [v, v], color=BLUE, lw=1.4); ax.text(m * 1.005, v, f"前の{w} {v:.3f}", color=BLUE, fontsize=7.5, va="center")
    mark(ax, j - a, v, f"前の{w}(左右5本)", BLUE, sg > 0, 20)
    ax.axvspan(s - a - .5, z - a + .5, color="#fff2b3", alpha=.5, zorder=0)
    p1 = float(o["M19_波の始まりの値段"])
    mark(ax, s - a, p1, f"波の始まり {p1:.3f}", "black", sg < 0, 26)
    seg = sg * d.arr["H4"][3][s:z + 1]; f = s + int(seg.argmax()); far = float(d.arr["H4"][3][f])
    mark(ax, f - a, far, f"波の中で一番先の終値 {far:.3f}", PUR, sg > 0, 34, 8)
    ys = [d.arr["H4"][2][a:n].min(), v, p1]; yt = [d.arr["H4"][1][a:n].max(), v, p1]
    if abs(k31p - p1) > 5e-4:
        hl(ax, m, k31p, "45項目の始まり", ORG, "--"); hl(ax, m, p1, "今回の始まり", "black", ":")
        ys.append(k31p); yt.append(k31p)
    pad = (max(yt) - min(ys)) * .19; ax.set_ylim(min(ys) - pad, max(yt) + pad); entry_lines(ax, m, E)
    ax.set_title(f"4時間足。黄 = 波(始まりの足〜終わりの足)。青 = 前の{w}", fontsize=8.5)
    same = abs(k31p - p1) <= 5e-4
    lines = [f"答え M19 = {o['M19']}(○が良いはず)", f"向き {'買い' if sg > 0 else '売り'}", f"始まり 今回 {p1:.3f}({jst(o['M19_波の始まりの時刻'])})",
             f"    45項目 {k31p:.3f}({jst(k31t)})", "値段が同じ → 同じ波" if same else "値段が違う → 分からない",
             f"前の{w} {v:.3f}", f"一番先の終値 {far:.3f}"]
    if same: lines.append(f"終値が前の{w}を{'越えた' if sg * (far - v) > 1e-9 else '越えていない'}")
    return lines + [f"直し3の前: {o['M19_前3'] or '(空)'}" if "M19_前3" in o else ""]


FN = dict(T9=t9, L8=l8, L9=l9, L10=l10, L13=l13, M16=m16, M17=m17, M19=m19)


def choose(c):
    rs = np.random.RandomState(20270102); used = set()

    def pick(ids, sg=None):
        pool = [i for i in ids if i not in LAST20 and i not in used and i in c.M.index and (sg is None or c.M.at[i, "向き"] == sg)]
        if not pool: return None
        i = str(pool[rs.randint(len(pool))]); used.add(i); return i

    def changed(t, k, value_ok):
        x = t[value_ok(t)]
        for s in ("_前3", "_前2", "_前"):
            if k + s in x.columns:
                old = x[k + s].replace({"○": "有", "×": "無"}) if k == "L10" else x[k + s]
                y = x.index[old != x[k]]
                for sg in ("買い", "売り"): yield sg, list(y)
        for sg in ("買い", "売り"): yield sg, list(x.index)

    def two(t, k, value_ok):
        got = {}
        for sg, ids in changed(t, k, value_ok):
            if sg not in got:
                i = pick(ids, sg)
                if i: got[sg] = i
        return [(k, got["買い"]), (k, got["売り"])]
    num = lambda k: (lambda t: ~t[k].isin(["", "分からない", "対象外"]))
    pages = [two(c.T, "T9", num("T9")) + two(c.Lt[c.Lt.L8_点.str.len().between(11, 40)], "L8", num("L8")),
             two(c.Lt, "L9", num("L9")) + two(c.Lt, "L10", num("L10")),
             two(c.Lt, "L13", num("L13")) + two(c.m2, "M17", lambda t: pd.to_numeric(t.M17, errors="coerce") >= 1)]
    m = c.m2; back = m.index[(m.M19 == "○") & (m.M19_前3 == "分からない")]
    pages.append([("M19", pick(back, "買い")), ("M19", pick(back, "売り")), ("M19", pick(m.index[m.M19_理由.str.startswith("波の始まり")])), ("M19", pick(m.index[m.M19 == "×"]))])
    ch = m.index[(m.M16 != m.M16_前) & m.M16.isin(["○", "×"])]
    pages.append([("M16", pick(ch, sg)) for sg in ("買い", "売り", "買い", "売り")])
    return pages


def main():
    c = C(); pages = choose(c)
    names = [f"IX_fix3_{k:02d}_v2.png" for k in range(1, 5)] + ["IX_M16_01_v3.png"]
    assert not any((OUT / f).exists() for f in names), "絵は上書きしない"
    for f, page in zip(names, pages):
        fig = plt.figure(figsize=(19, 12)); grid = fig.add_gridspec(2, 2, wspace=.08, hspace=.24, left=.03, right=.995, top=.895, bottom=.045)
        for cell, (col, i) in zip(grid, page):
            assert i not in LAST20
            parts = 3 if col == "T9" else 2
            g = cell.subgridspec(1, parts, width_ratios=[1.7, .9, 1.05] if parts == 3 else [2.6, 1.05], wspace=.28)
            ax = fig.add_subplot(g[0]); ax2 = fig.add_subplot(g[1]) if parts == 3 else None; tx = fig.add_subplot(g[parts - 1]); tx.axis("off")
            lines = FN[col](c, i, ax, ax2)
            T, sg, E, SL, TP = c.scene(i)
            ax.text(0, 1.075, f"{col}  {i}  {'買い' if sg > 0 else '売り'}  入る {jst(T, '%Y-%m-%d %H:%M')}(日本時間) {E:.3f}   {headline(sg, E, SL, TP)}",
                    transform=ax.transAxes, fontsize=10, fontweight="bold")
            tx.text(0, 1, "\n".join(x for x in lines if x), va="top", fontsize=9.3, linespacing=1.6, transform=tx.transAxes)
        fig.suptitle(f"実験・観測専用。直し3の列の絵 {f[:-4]}。{NOTICE}。入る時までに閉じた足だけ。緑=上げ・赤=下げ。足の終わりの時刻(日本時間)", fontsize=11)
        b = io.BytesIO(); fig.savefig(b, format="png", dpi=80); plt.close(fig); b.seek(0)
        Image.open(b).convert("RGB").quantize(48).save(OUT / f, optimize=True); print(f, (OUT / f).stat().st_size // 1000, "KB", page)


if __name__ == "__main__":
    main()
