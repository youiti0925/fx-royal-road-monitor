"""所有者への質問の絵と docs/research/big_wave/questions.html を作る。成績は計算しない。
どの絵も決めた時刻(切る時刻)より前に確定した足だけ。後の版の入り値は描かない。
使い方: python research_pdca/triple2_draft/big_wave_papers/question_pictures.py
"""
import base64
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

import sensitivity as S

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False

REPO = HERE.parents[2]
OUT = REPO / "docs/research/big_wave"
PNG = OUT / "pictures"
BLUE, RED, GREEN, BLACK, BAND, ORANGE = "#1457c8", "#d40000", "#0a8a2a", "#111111", "#ffcc33", "#e07000"

# 切る時刻(UTC)。どの版の判断よりも早い時刻にそろえる。
CUT_A = pd.Timestamp("2022-02-03 04:15")   # 場面 1
CUT_B = pd.Timestamp("2023-02-15 00:30")   # 場面 3(一番早い版の時刻)
CUT_C = pd.Timestamp("2024-05-03 07:00")   # 場面 7(12 本の版の時刻)

# ---------------------------------------------------------------- 数
base = S.run()
BARS = S.BARS["base"]
F = S.module()
F.SW.update(S.BASE_SW)
P = F.params()
CTX = F.context(P, BARS, "L0")
H4STATE = CTX[1]


def n_scenes(d):
    return len(set(zip(d.side, d.wave_end)))


def m5_run(w1):
    G = S.module()
    G.SW.update(S.BASE_SW)
    G.SW["W1"] = w1
    G.LADDERS["X"] = ("H4", "M5", "D", "H1")
    G.LADDERS_BY_WAVE_ENTRY["M5"] = "H1"
    Q = G.params()
    ev = G.run(Q, G.context(Q, BARS, "X"), "M5", 5)[0]
    ev = ev[~(ev.same_bar | (ev.one_bar > 0.5))].copy()
    ev["stop"] = ev.stop3
    ev["rr1"] = ((ev.g1 - ev.entry) / (ev.entry - ev.stop)).round(3)
    f = G.pick(ev, "Z3")
    return f[f.rr1 >= 2]


def near_target():
    G = S.module()
    G.SW.update(S.BASE_SW)
    Q = G.params()
    ev = G.run(Q, G.context(Q, BARS, "L0"), "M15", 5)[0]
    ev = ev[~(ev.same_bar | (ev.one_bar > 0.5))].copy()
    ev["stop"] = ev.stop3
    ev["rr1"] = ((ev.g2 - ev.entry) / (ev.entry - ev.stop)).round(3)
    f = G.pick(ev, "Z3")
    return f[f.rr1 >= 2]


N = dict(
    base=n_scenes(base), m5_27=n_scenes(m5_run(27)), m5_81=n_scenes(m5_run(81)),
    band=n_scenes(S.run(zone="Z1")),
    daily=n_scenes(S.run(subs=[('daily_bad = dstate[jd] == "down"', 'daily_bad = dstate[jd] != "up"')])),
    chase=n_scenes(S.run(sw={"R2": False, "W2": False})),
    wait12=n_scenes(S.run(sw={"W1": 12})), left=n_scenes(S.run(sw={"H2B": False})),
    mirror=n_scenes(base[~((base.side == "short") & base.h4_j.map(lambda j: H4STATE[j] == "up"))]),
    start500=n_scenes(S.run(p={"lookback": 500})), target=n_scenes(near_target()))
pd.DataFrame([N]).T.rename(columns={0: "scenes"}).to_csv(HERE / "question_counts.csv", encoding="utf-8-sig")

r2off = S.run(sw={"R2": False})
w12 = S.run(sw={"W1": 12})


def event(d, t):
    r = d[d.time == str(t)]
    assert len(r) == 1, (t, len(r))
    return r.iloc[0]


A = event(r2off, CUT_A)
B = event(r2off, CUT_B)
C = event(w12, CUT_C)


# ---------------------------------------------------------------- 足と部品
def bars(tf, cut, n):
    """cut までに確定した足。上の足は、できかけの足を 15 分足(5 分足)で作る。"""
    d = BARS[tf]
    d = d[d.end <= cut][["t", "o", "h", "l", "c", "end"]]
    if tf in ("H4", "D"):
        m = BARS["M15"]
        part = m[(m.t >= d.end.iloc[-1]) & (m.end <= cut)]
        if len(part):
            d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(), l=part.l.min(),
                                                 c=part.c.iloc[-1], end=part.end.iloc[-1])])])
    d = d.iloc[-n:].reset_index(drop=True)
    assert d.end.max() <= cut
    return d


def candles(ax, d):
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.9)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values, width=0.72,
           color=np.where(up, "#ffffff", "#b4b4b4"), edgecolor="#999999", lw=0.5)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#cccccc")


def word(ax, x, y, text, color=BLACK, fs=24, ha="center", va="center"):
    ax.text(x, y, text, color=color, fontsize=fs, ha=ha, va=va, zorder=12,
            bbox=dict(fc="white", ec=color, lw=2, pad=3))


def line(ax, y, x0, x1, color, lw=4):
    ax.hlines(y, x0, x1, color=color, lw=lw, zorder=6)


def fig1():
    fig, ax = plt.subplots(figsize=(6, 6), dpi=100)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.02)
    return fig, ax


def limits(ax, d, extra=(), pad=0.12):
    lo, hi = min(d.l.min(), *extra) if extra else d.l.min(), max(d.h.max(), *extra) if extra else d.h.max()
    ax.set_ylim(lo - (hi - lo) * pad, hi + (hi - lo) * pad)
    return lo, hi


def save(fig, name):
    PNG.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    from PIL import Image
    Image.open(buf).convert("RGB").quantize(128, dither=Image.Dither.NONE).save(PNG / f"{name}.png", optimize=True)


def x_of(d, tf, i):
    """元の足の番号 i が、切った表の何本目か。"""
    t = BARS[tf].t.iloc[int(i)]
    k = np.nonzero(d.t.values == t.to_datetime64())[0]
    assert len(k) == 1
    return int(k[0])


def m15_window(r, cut, n=100):
    return bars("M15", cut, n)


# ---------------------------------------------------------------- 絵
def q1():
    fig, axes = plt.subplots(2, 1, figsize=(6, 7.2), dpi=100)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.02, hspace=0.06)
    for ax, tf, n, name in ((axes[0], "M15", 96, "ア 15分足"), (axes[1], "M5", 288, "イ 5分足")):
        d = bars(tf, CUT_B, n)
        candles(ax, d)
        limits(ax, d, (B.neck,))
        line(ax, B.neck, len(d) * 0.55, len(d) + n * 0.02, BLACK, 3.5)
        word(ax, len(d) * 0.02, ax.get_ylim()[1] - (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.1, name, ha="left")
    save(fig, "q01")


def lv(r, f):
    return r.wave_end - f * (r.wave_end - r.wave_start)


def q2():
    fig, ax = fig1()
    d = bars("H4", CUT_A, 120)
    candles(ax, d)
    limits(ax, d)
    n = len(d)
    ax.set_xlim(-2, n * 1.5)
    for a, b, x0, x1, col, name in ((.382, .786, n * 1.04, n * 1.22, BAND, "ア"), (.50, .618, n * 1.27, n * 1.45, ORANGE, "イ")):
        y0, y1 = sorted([lv(A, a), lv(A, b)])
        ax.fill_between([x0, x1], y0, y1, color=col, alpha=0.75)
        word(ax, (x0 + x1) / 2, y1 + 0.16, name)
    k = int(np.argmin(d.l.values[-40:])) + n - 40
    line(ax, A.low, k - 3, n * 1.47, BLUE, 3)
    word(ax, k - 6, A.low, "押しの底", BLUE, ha="right")
    save(fig, "q02")


def q3():
    fig, ax = fig1()
    d = bars("D", CUT_A, 40)
    candles(ax, d)
    limits(ax, d, pad=0.3)
    ax.set_xlim(-1, len(d) + 6)
    word(ax, len(d) * 0.35, ax.get_ylim()[1] - 0.25, "日足:向きはまだ不明")
    word(ax, len(d) - 3, ax.get_ylim()[0] + 0.3, "入る?")
    save(fig, "q03")


def q4():
    fig, ax = fig1()
    d = m15_window(A, CUT_A, 90)
    candles(ax, d)
    limits(ax, d, (A.neck,), 0.2)
    n = len(d)
    ax.set_xlim(-2, n * 1.2)
    line(ax, A.neck, x_of(d, "M15", A.neck_i), n + 4, BLACK)
    ax.annotate("大きい足", (n - 1, d.h.iloc[-1]), xytext=(-150, 30), textcoords="offset points", fontsize=24,
                bbox=dict(fc="white", ec=RED, lw=2), arrowprops=dict(arrowstyle="->", color=RED, lw=3))
    word(ax, n * 0.2, A.neck, "ネック")
    save(fig, "q04")


def q5():
    fig, ax = fig1()
    d = m15_window(C, CUT_C, 70)
    candles(ax, d)
    limits(ax, d, (C.neck,), 0.2)
    n = len(d)
    low = x_of(d, "M15", C.low_i)
    ax.set_xlim(-2, low + 36)
    line(ax, C.neck, x_of(d, "M15", C.neck_i), low + 34, BLACK, 3)
    y0, y1 = ax.get_ylim()
    for k, col, name, yy in ((12, ORANGE, "12本", 0.06), (27, BLUE, "27本", 0.93)):
        ax.axvline(low + k, color=col, lw=4)
        word(ax, low + k, y0 + (y1 - y0) * yy, name, col)
    word(ax, low, d.l.iloc[low] - (y1 - y0) * 0.07, "底")
    ax.plot([n - 1], [C.entry], "o", color=BLACK, ms=11)
    ax.annotate("今ここ", (n - 1, C.entry), xytext=(-110, 70), textcoords="offset points", fontsize=24, zorder=12,
                bbox=dict(fc="white", ec=BLACK, lw=2), arrowprops=dict(arrowstyle="->", color=BLACK, lw=2.5))
    save(fig, "q05")


def q6():
    fig, ax = fig1()
    d = m15_window(A, CUT_A, 100)
    candles(ax, d)
    limits(ax, d, (A.neck,), 0.2)
    n = len(d)
    mm_low = A.low
    # 押しの最後の下げの始まり(1時間足の高値。判断の時までに確定した物)
    h1 = BARS["H1"]
    h1 = h1[h1.end <= CUT_A]
    lo_t = BARS["M15"].t.iloc[int(A.low_i)]
    wave_t = BARS["H4"].t.iloc[int(A.wave_end_h4)]
    hi, _ = S.common.pivot_flags(h1.h.values, h1.l.values, F.MID_K)
    idx = [i for i in np.nonzero(hi)[0] if wave_t <= h1.t.iloc[i] < lo_t.floor("1h")]
    top = h1.h.iloc[idx[-1]] if idx else A.wave_end
    third = mm_low + (top - mm_low) / 3
    left = x_of(d, "M15", A.test1_i)
    assert d.l.iloc[left] <= third + 1e-9
    ax.fill_between([0, n], mm_low, third, color=BAND, alpha=0.5)
    line(ax, third, 0, n, ORANGE, 3)
    line(ax, A.neck, x_of(d, "M15", A.neck_i), n + 3, BLACK, 3)
    ax.plot([left], [d.l.iloc[left]], "o", ms=14, color=ORANGE, mec=BLACK, mew=2)
    word(ax, left, d.l.iloc[left] - (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.07, "左の谷")
    word(ax, n * 0.2, third, "下の3分の1", ORANGE)
    save(fig, "q06")


def q7():
    fig, ax = fig1()
    d = m15_window(A, CUT_A, 60)
    candles(ax, d)
    m5 = BARS["M5"]
    a5 = float(m5.atr[m5.end <= CUT_A].iloc[-1])
    a15 = float(BARS["M15"].atr.iloc[int(A.i)])
    s5 = A.stop + 0.5 * (a15 - a5)          # 場面 1 は買い
    limits(ax, d, (A.stop, s5), 0.2)
    n = len(d)
    ax.set_xlim(-2, n * 1.35)
    line(ax, A.stop, n * 0.5, n * 1.05, RED, 3.5)
    line(ax, s5, n * 0.5, n * 1.05, ORANGE, 3.5)
    y0, y1 = ax.get_ylim()
    word(ax, n * 1.2, min(A.stop, s5) - (y1 - y0) * 0.03, "ア" if A.stop < s5 else "イ", RED if A.stop < s5 else ORANGE)
    word(ax, n * 1.2, max(A.stop, s5) + (y1 - y0) * 0.03, "イ" if A.stop < s5 else "ア", ORANGE if A.stop < s5 else RED)
    word(ax, n * 0.25, A.stop, "損切り", RED)
    save(fig, "q07")
    return round(abs(A.stop - s5) * 100, 1)


def flip_level():
    """4時間足の向きが上に変わった時に、終値で超えた戻り高値(判断の時まで)。"""
    H4 = BARS["H4"]
    j = int(B.h4_j)
    st = H4STATE
    assert st[j] == "up"
    i = j
    while st[i - 1] == "up":
        i -= 1
    _, snaps = S.common.dow_states(H4, 5)
    highs = [p[1] for p in snaps[i] if p[0] == "H"]
    over = [p for p in highs if p < i and H4.c.iloc[i] > H4.h.iloc[p] and H4.c.iloc[i - 1] <= H4.h.iloc[p]]
    p = over[-1] if over else max((p for p in highs if p < i and H4.c.iloc[i] > H4.h.iloc[p]))
    return p, i, float(H4.h.iloc[p])


def h4_b():
    d = bars("H4", CUT_B, 560)
    return d


def q8():
    fig, ax = fig1()
    p, i, level = flip_level()
    d = bars("H4", CUT_B, int(B.h4_j) - int(B.wave_start_h4) + 20)
    candles(ax, d)
    limits(ax, d)
    n = len(d)
    ax.set_xlim(-2, n * 1.15)
    x0, x1 = x_of(d, "H4", B.wave_start_h4), x_of(d, "H4", B.wave_end_h4)
    ax.plot([x0, x1], [B.wave_start, B.wave_end], color=BLUE, lw=5)
    line(ax, level, x_of(d, "H4", p), n + 4, RED)
    word(ax, x_of(d, "H4", p), level + 0.9, "ここを超えた", RED)
    word(ax, n * 0.3, ax.get_ylim()[0] + 1.2, "大きい波は下げ", BLUE)
    word(ax, n * 0.92, ax.get_ylim()[1] - 1.0, "売る?")
    save(fig, "q08")


def q9():
    fig, ax = fig1()
    H4 = BARS["H4"]
    e4 = int(B.wave_end_h4)
    j500, _ = F.start_index(-H4.h.values, e4, 500, "near")
    far = float(H4.h.iloc[j500])
    d = bars("H4", CUT_B, int(B.h4_j) - j500 + 20)
    candles(ax, d)
    limits(ax, d)
    x1 = x_of(d, "H4", e4)
    x0, xf = x_of(d, "H4", B.wave_start_h4), x_of(d, "H4", j500)
    assert xf != x0
    ax.plot([x0, x1], [B.wave_start, B.wave_end], color=BLUE, lw=5)
    ax.plot([xf, x1], [far, B.wave_end], color=ORANGE, lw=5, ls="--")
    word(ax, x0, B.wave_start + 1.4, "ア ここから", BLUE)
    word(ax, max(xf, len(d) * 0.16), far + 1.0, "イ ここから", ORANGE)
    ax.set_ylim(ax.get_ylim()[0], ax.get_ylim()[1] + 1.5)
    save(fig, "q09")
    return str(H4.t.iloc[int(B.wave_start_h4)].date()), str(H4.t.iloc[j500].date()), float(B.wave_start), far


def q10():
    fig, ax = fig1()
    d = bars("H4", CUT_B, int(B.h4_j) - int(B.wave_start_h4) + 10)
    candles(ax, d)
    limits(ax, d, (B.g1, B.g2), 0.08)
    n = len(d)
    ax.set_xlim(-2, n * 1.35)
    for y, col, name in ((B.g1, GREEN, "ア 波の一番下"), (B.g2, ORANGE, "イ 手前の谷")):
        line(ax, y, n * 0.6, n * 1.33, col, 5)
        word(ax, n * 0.45, y, name, col)
    ax.plot([n - 1], [B.entry], "o", color=BLACK, ms=11)
    word(ax, n * 1.15, B.entry, "今ここ")
    save(fig, "q10")


def q11():
    fig, ax = fig1()
    d = m15_window(A, CUT_A, 90)
    candles(ax, d)
    limits(ax, d, (A.neck, A.stop), 0.2)
    n = len(d)
    ax.set_xlim(-2, n * 1.15)
    line(ax, A.neck, x_of(d, "M15", A.neck_i), n + 3, BLACK, 3)
    line(ax, A.stop, n * 0.6, n + 3, RED, 3)
    word(ax, n * 0.3, ax.get_ylim()[1] - 0.12, "細かい決め事")
    save(fig, "q11")


q1(); q2(); q4(); q5(); q6()     # 点検: q3(日足が不明)は問から外した
STOPDIFF = q7()
q8()
START = q9()
q10(); q11()

# ---------------------------------------------------------------- ページと一覧
NOW = N["base"]
# 点検(2026-12-25)で直した: 問3(日足が不明)は一覧へ。問2に間の案。絵の無い問を2つ足した。言葉を短くした。
Q = [
    ("q01", "入る形は、どの足で見る?", f"15分足で見る(今の版)。{NOW}場面。", f"5分足で見る。{N['m5_27']}場面。",
     f"前の答えは「ドル円、5分足」でした。今の版は15分足です。5分足で、待つ時間を今と同じ約7時間にそろえると{N['m5_81']}場面です。"),
    ("q02", "戻りの帯(黄色か橙)は、どちら?", f"広い帯。波の38.2〜78.6%(今の版)。{NOW}場面。", f"資料の帯。50〜61.8%。{N['band']}場面。この絵の場面は消えます。",
     "前の答えは「帯の少し外でもよい」でした。間の案(38.2〜61.8%)は8場面です。間がよければ「2 間」と書いてください。"),
    ("q04", "ネックを大きく抜けた時、追いかける?", f"追いかけない。戻りを待つ(今の版)。{NOW}場面。", f"追いかける。{N['chase']}場面。",
     "大きく = 抜けた足がふだんの2倍より長い、または終値がネックからふだんの足1本分より遠い。ふだん = 15分足14本の値幅の平均。"),
    ("q05", "底から何本待つ?", f"27本(約7時間)より早い抜けは入らない(今の版)。{NOW}場面。", f"12本(約3時間)でよい。{N['wait12']}場面。この絵では「今ここ」で入ります。", ""),
    ("q06", "左の谷は、下の方だけ?", f"下から3分の1の中にある時だけ(今の版)。{NOW}場面。", f"左の谷はどこでもよい。{N['left']}場面。", "3分の1 = 最後の下げの長さの、下から3分の1。売りは上下が逆です。"),
    ("q07", "損切りの「少し外」は、何の足で測る?", "15分足の値幅の平均の半分(今の版)。", "5分足の値幅の平均の半分。", f"前の答えは「平均の0.5倍」でした。場面の数は変わりません。この絵では線の差は{STOPDIFF}pipsです。"),
    ("q08", "売りで、直前の高値を超えた後も、売りを探す?", f"探す(今の版)。{NOW}場面。", f"売りは探すのをやめる。約{N['mirror']}場面。", "買いの時の答えは「買いを探す」でした。売りも同じにしたのは AI です。今の11場面のうち5場面が、この形の売りです。"),
    ("q09", "大きい波の始まりは、どこまでさかのぼる?", f"4時間足250本(約2か月)の中の一番高い所(今の版)。{NOW}場面。", f"500本(約4か月)。{N['start500']}場面。", "買いは一番安い所です。"),
    ("q10", "利確はどこ?", f"大きい波の端(今の版)。{NOW}場面。", f"手前の、一番近い4時間足の谷(買いは山)。{N['target']}場面。", "前の答えは「直近の主要な線」でした。どちらの意味かを確かめます。"),
    ("q11", "細かい決め事は、AI の決めのままでいい?", "今のままでよい(下の一覧)。", "1つずつ絵で聞いてほしい。", "一覧は AI が決めた物です。( )の中は、そこを変えた時の場面の数です(今は11)。"),
    (None, "前の答え「フラッグ等も数える」は、まだ入っていません", "今の形(二番底・三尊)だけで先に進める。", "フラッグ・三角・ウェッジを入れてから進める。", "絵はありません。"),
    (None, "目標の「損益分岐70%」は、どの意味?", "勝つ割合が70%(10回入って7回勝つ)。", "別の意味(言葉で教えてください)。", "絵はありません。成績はまだ数えていません。意味が決まるまで、合格の線は引きません。"),
]
DETAIL = [
    "値段は FXCM の1分足(楽天ではない)。時刻は世界標準時とみなす。期間は2022年1月〜2025年6月",
    "日足はニューヨーク17時で区切る(世界標準時の0時で区切ると8)",
    "値幅の平均は15分足14本(14本は資料)。ならし方は AI(ただの平均にすると7)。どの足の時点で測るかも AI",
    "日足の向き: 山と谷は左右5本(2本・3本で9、7本で12)。始めの1〜2か月は向きがまだ出ないが、入る(1番の1場面。やめると10)",
    "売りは、買いの決まりを全部上下逆にして同じ値で探す",
    "帯は「一番深い押しが帯の中」で見る。入る時の値段が帯を出ていてもよい(値段も帯の中だけにすると8)",
    "大きい波: 4時間足の向きが出た時に始める。78.6%を4時間足の終値で超えたら終わり(78.6%は資料。使い方は AI)。1本の4時間足が波の半分より大きい物は使わない(4割で10、7割で12)。始まりが探す範囲の左端に近い時は範囲を広げる",
    "形: 一番深い足を中心に作る。15分足の谷は左右3本(4本・5本で9)。2回の試しは6本以上離す(12本で10)。同じ高さ = 値幅の平均の半分以内(半分は資料)。三尊の肩は、頭よりそれ以上高い谷",
    "型の長さは12〜136本(1人の先生の18例の一番短い・長い値)",
    "左の谷を測る「最後の下げ」の始まりは、1時間足の山(左右3本。4本で12、5本で13)",
    "右肩はネックから、形の高さの3分の1以上離れる(半分にすると9)",
    "ネック = 試しの間の一番高い山。抜け = 終値が値幅の平均の0.3倍以上抜けた最初の足(0.3は資料)。資料の「次の足も同じ向き」は入れていない",
    "戻りの入り: 一度0.3倍離れて(1倍にすると9)、0.3倍まで戻り(2回まで。資料)、24本以内に(12本で10、48本で12)、前の足の高値(安値)を超えてネックの外で閉じた足",
    "入る値段は、決めた足の終値。1つの押しで、抜けてすぐと戻ってからを1回ずつ",
    "週の始まり6時間の抜けは数えない。値段が3時間より長く飛んだ所の隣の足は使わない(どちらも、変えても同じ)",
    "勝ち負けの数え方(まだ数えていない): 1分足で損切りと利確の先に届いた方。同じ1分なら負け。期限なし。費用は0pipsと1pipsの両方。1回目の入りだけの表も出す",
]
NOTE = "絵は全部、その場面の「決める時」までの足だけです。後の値動きは描いていません。赤や緑の線は、まだ結果ではありません。"
CSS = """body{margin:0 auto;max-width:640px;padding:10px;font-family:sans-serif;font-size:17px;line-height:1.6;background:#f2f2f2;color:#111}
.tag{background:#111;color:#fff;padding:8px;font-weight:bold;text-align:center}
section{background:#fff;margin:16px 0;padding:10px;border-radius:8px}img{width:100%;height:auto;display:block;border:1px solid #ddd}
h2{font-size:20px;margin:4px 0}.a{margin:6px 0;padding:6px 8px;border:2px solid #111;border-radius:6px}small{color:#555;display:block}"""


def img(name):
    return f'<img alt="{name}" src="data:image/png;base64,{base64.b64encode((PNG / (name + ".png")).read_bytes()).decode()}">'


body = []
for k, (name, title, a, b, note) in enumerate(Q, 1):
    extra = "<ul>" + "".join(f"<li>{x}</li>" for x in DETAIL) + "</ul>" if name == "q11" else ""
    body.append(f'<section><h2>問{k} {title}</h2>{img(name) if name else ""}<div class="a"><b>ア</b> {a}</div><div class="a"><b>イ</b> {b}</div>'
                + (f"<small>{note}</small>" if note else "") + extra + "</section>")
(OUT / "questions.html").write_text(
    '<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
    f"<title>大きい波の質問</title><style>{CSS}</style></head><body>\n"
    '<div class="tag">観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>\n'
    f"<p>大きい波の版で、AI が自分で決めた所です。問ごとに ア か イ を教えてください(例: 1ア 2イ)。<br>{NOTE}<br>"
    "場面の数は、その1つだけを変えた時の数です(ドル円、3年半)。</p>\n" + "\n".join(body) + "\n</body></html>\n", encoding="utf-8")
TAIL = (HERE / "questions_tail.md").read_text(encoding="utf-8").splitlines()
md = ["# 大きい波の版: 所有者への質問", "", "観測専用。成績は計算していない。絵のページ: docs/research/big_wave/questions.html", "",
      "答え方: 問ごとに ア か イ。数は「その1つだけ変えた時の場面の数」(今は " + str(NOW) + ")。", ""]
for k, (name, title, a, b, note) in enumerate(Q, 1):
    md += [f"## 問{k} {title}", f"- ア: {a}", f"- イ: {b}"] + ([f"- 補足: {note}"] if note else [])
    md += (["- 一覧:"] + [f"  - {x}" for x in DETAIL] if name == "q11" else []) + [f"- 絵: docs/research/big_wave/pictures/{name}.png" if name else "- 絵: なし", ""]
md += TAIL
(HERE / "questions.md").write_text("\n".join(md), encoding="utf-8")
print(N, STOPDIFF, START, "page MB", (OUT / "questions.html").stat().st_size / 1e6)
