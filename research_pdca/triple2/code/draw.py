"""triple2: CHART_SPEC.md どおりに見本の絵を描く。右端は判断の足。その後は描かない。

値は scenes.csv(find_scenes.py が出した物)と同じ関数の結果だけを使う。
使い方: python draw.py samples|q2|all

点検役が直した所(2026-12-24): 字の重なり(横線の名前は左の端に並べ、重なる時は上下にずらす)、
スマホで読めるように横幅を6インチに、Q2 の組の選び方(M02)、仮の値の一覧(コードだけの決めごと X01〜 を全部出す)。
場面の見つけ方(find_scenes.py)は変えていない。
"""
import json
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd

from common import OUT as ROUND3, Params, dow_states, load_bars

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
plt.rcParams["axes.unicode_minus"] = False

OUT = ROUND3 / "old_charts"
P = Params()
BARS = load_bars(P)
WIDTH = 6.0            # 絵の横幅(インチ)。275dpi で 1650 ピクセル(M05)
C_FIB, C_END, C_FLIP, C_IN, C_STOP, C_TP, C_NECK, C_WAVE = (
    "#8a6a00", "#c00000", "#00777a", "#1457c8", "#d00000", "#b06f00", "#0a8f08", "#6b3fa0")


def upto(tf, j):
    """判断の時までの足だけを返す(後は渡さない)。"""
    return BARS[tf].iloc[:j + 1]


def candles(ax, d, x0):
    x = np.arange(len(d)) + x0
    up = d.c.values >= d.o.values
    col = np.where(up, "#1a9e77", "#d9534f")
    ax.vlines(x, d.l.values, d.h.values, color=col, lw=0.7)
    ax.bar(x, np.maximum(abs(d.c - d.o).values, 0.002), bottom=np.minimum(d.o, d.c).values, width=0.7, color=col, lw=0)


def jst(s, fmt="%Y-%m-%d %H:%M"):
    return (pd.Timestamp(s) + pd.Timedelta("9h")).strftime(fmt)


def ticks(ax, d, x0, fmt, n=4):
    pos = np.linspace(len(d) * 0.1, len(d) * 0.9, n).astype(int)
    ax.set_xticks(pos + x0, [jst(d.t.iloc[i], fmt) for i in pos], fontsize=9)


def mark(ax, x, y, text, color, dx, dy, fs=10):
    ax.plot([x], [y], "o", mfc="none", mec=color, ms=8, mew=1.8, zorder=5)
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", color=color, fontsize=fs,
                ha="center", va="center", zorder=7,
                bbox=dict(fc="white", ec=color, alpha=0.9, pad=1.5),
                arrowprops=dict(arrowstyle="->", color=color, lw=1))


def level_labels(ax, items, fs=9, height_in=4.6):
    """横線の名前を左の端に並べる。重なる時は上下にずらし、ずれた時は線まで細い矢印を引く。
    items: (値段, 字, 色)。値段が画面の外なら上か下の端に置く。"""
    if not items:
        return
    ylo, yhi = ax.get_ylim()
    gap = (fs * 1.9 / 72) / height_in * (yhi - ylo)
    top, bot = yhi - gap * 0.6, ylo + gap * 0.6
    items = sorted(items, key=lambda i: i[0])
    ys = [min(max(i[0], bot), top) for i in items]
    for k in range(1, len(ys)):
        ys[k] = max(ys[k], ys[k - 1] + gap)
    if ys[-1] > top:
        ys[-1] = top
        for k in range(len(ys) - 2, -1, -1):
            ys[k] = min(ys[k], ys[k + 1] - gap)
    tr = ax.get_yaxis_transform()
    for (y0, text, color), y in zip(items, ys):
        box = dict(fc="white", ec=color, lw=0.6, alpha=0.92, pad=1.2)
        moved = abs(y - y0) > gap * 0.45 and ylo < y0 < yhi
        if moved:
            ax.annotate(text, (0.36, y0), xytext=(0.012, y), xycoords=tr, textcoords=tr, color=color, fontsize=fs,
                        va="center", ha="left", zorder=12, bbox=box,
                        arrowprops=dict(arrowstyle="-", color=color, lw=0.7, shrinkA=0, shrinkB=0))
        else:
            ax.text(0.012, y, text, color=color, fontsize=fs, va="center", ha="left", transform=tr, zorder=12, bbox=box)


def pane_h4(ax, r):
    j = int(r.h4_j)
    full = upto("H4", j)
    long = r.side == "long"
    first = max(0, j - P.bars_h4 + 1)
    first = min(first, max(0, int(r.fib_start_h4) - 5))
    d = full.iloc[first:]
    candles(ax, d, 0)
    X = lambda i: i - first
    right = len(d) - 0.5
    ax.set_xlim(-1, right)
    ys = [d.l.min(), d.h.max(), r.fib_50, r.fib_618, r.fib_786, r.target]
    if pd.notna(r.flip_lo):
        ys += [r.flip_lo, r.flip_hi]
    ylo, yhi = min(ys), max(ys)
    pad = (yhi - ylo) * 0.12          # ①②の字が枠の中に入るように上下をあける
    ax.set_ylim(ylo - pad, yhi + pad)
    labels = []

    # 山と谷(確定した物だけ)
    seq = dow_states(full, P.k_htf)[1][-1]
    prev = {}
    shown = [p for p in seq if p[1] >= first]
    for p in seq:
        kind, i, price = p
        label = None
        if kind in prev:
            up = price > prev[kind]
            label = {("H", True): "高値更新", ("H", False): "高値切下げ",
                     ("L", True): "安値切上げ", ("L", False): "安値更新"}[(kind, up)]
        prev[kind] = price
        if i < first:
            continue
        ax.plot(X(i), price, "o", color="#555", ms=3)
        if label and p in shown[-6:]:
            ax.annotate(label, (X(i), price), xytext=(0, 9 if kind == "H" else -9), textcoords="offset points",
                        ha="center", va="center", fontsize=7.5, color="#444")

    # フィボ(波は始点から端まで。横線は左の端まで細い点線でのばし、名前を左に書く)
    ax.axhspan(min(r.fib_50, r.fib_618), max(r.fib_50, r.fib_618), color="#f5c542", alpha=0.25, lw=0)
    sx, ex = X(r.fib_start_h4), min(X(r.fib_end_h4), right - 0.5)
    ax.plot([sx, ex], [r.fib_start, r.fib_end], ":", color=C_WAVE, lw=1.8)
    mark(ax, sx, r.fib_start, "①始点", C_WAVE, -30, -20 if long else 20, fs=9)
    mark(ax, ex, r.fib_end, "②直近の端", C_WAVE, -46, 20 if long else -20, fs=9)
    for val, name in ((r.fib_382, "38.2%"), (r.fib_50, "50%"), (r.fib_618, "61.8%"), (r.fib_start, "100%(始点)")):
        ax.hlines(val, -1, right, color=C_FIB, lw=0.5, ls=":")
        ax.hlines(val, max(0, sx), right, color=C_FIB, lw=0.9)
        labels.append((val, name, C_FIB))
    ax.hlines(r.fib_786, -1, right, color=C_END, lw=0.5, ls=":")
    ax.hlines(r.fib_786, max(0, sx), right, color=C_END, lw=1.4)
    labels.append((r.fib_786, "78.6% 実体で越えたら終わり", C_END))

    # 転換ライン(①②タッチ、③突破)
    if pd.notna(r.flip_lo):
        a, b, m = int(r.flip_a_h4), int(r.flip_b_h4), int(r.flip_break_h4)
        ax.add_patch(Rectangle((X(a), r.flip_lo), right - X(a), max(r.flip_hi - r.flip_lo, 0.01),
                               color=C_FLIP, alpha=0.3, lw=0))
        ax.hlines([r.flip_lo, r.flip_hi], X(a), right, color=C_FLIP, lw=0.7)
        top = lambda i: full.h.iloc[i] if long else full.l.iloc[i]
        s = 1 if long else -1
        mark(ax, X(a), top(a), "①", C_FLIP, -10, 26 * s)
        mark(ax, X(b), top(b), "②", C_FLIP, 10, 26 * s)
        mark(ax, X(m), full.c.iloc[m], "③突破", C_FLIP, 28, 24 * s, fs=9)
        labels.append(((r.flip_lo + r.flip_hi) / 2, "転換ライン(①②で止まり③で突破)", C_FLIP))
    ax.hlines(r.target, -1, right, color="#d18b00", lw=1.5)
    labels.append((r.target, f"0%=利確 {r.target:.3f}", C_TP))
    wl = r.wall_price
    if ylo - pad < wl < yhi + pad:
        ax.hlines(wl, -1, right, color="#777", ls="--", lw=1)
        labels.append((wl, f"{r.wall_label} {wl:.3f}", "#555"))

    # 下段の範囲
    m5 = upto("M5", int(r.decision_i)).iloc[-P.bars_m5:]
    x_from = X(int(np.searchsorted(full.end.values, m5.t.iloc[0], side="right")))
    ax.add_patch(Rectangle((x_from - 0.5, m5.l.min()), right - x_from + 0.4, m5.h.max() - m5.l.min(),
                           fill=False, ec="black", lw=1.4, zorder=4))
    level_labels(ax, labels, fs=8.5)
    ticks(ax, d, 0, "%y/%m/%d")
    ax.set_title(f"上の段: 4時間足 {len(d)}本(右端は確定した最後の4時間足)\n"
                 "紫の点線=フィボを引いた波 黄の帯=50〜61.8% 黒い枠=下の段の範囲", fontsize=10)


def pane_m5(ax, r, q2=False, small=False, zoom=False):
    i = int(r.decision_i)
    full = upto("M5", i)
    n = P.bars_m5 if not small else 120
    first = max(0, len(full) - n)
    long = r.side == "long"
    points = json.loads(r.points)
    necks = json.loads(r.neck_points)
    first = max(0, min(first, points[0][0] - 10))
    if zoom:
        first = max(0, min(len(full) - 60, points[0][0] - 12))
    d = full.iloc[first:]
    X = lambda k: k - first
    right = len(d) - 0.5
    candles(ax, d, 0)
    ax.set_xlim(-1, right)
    ys = [d.l.min(), d.h.max(), r.entry, r.stop]
    span = max(ys) - min(ys)
    extra = [r.fib_50, r.fib_618] + ([] if small or zoom else [r.target])
    if pd.notna(r.flip_lo):
        extra += [r.flip_lo, r.flip_hi]
    # 遠い線のためにろうそくがつぶれないようにする(画面の外の線は端に値段を書く)
    ys += [v for v in extra if min(ys[:4]) - 0.5 * span <= v <= max(ys[:4]) + 0.5 * span]
    if q2:
        ys += [r.fib_50, r.fib_618]
    ylo, yhi = min(ys), max(ys)
    pad = (yhi - ylo) * 0.09
    ylo, yhi = ylo - pad, yhi + pad
    ax.set_ylim(ylo, yhi)
    inside = lambda v: ylo < v < yhi
    fs = 7 if small else 9
    labels = []

    b_lo, b_hi = sorted((r.fib_50, r.fib_618))
    ax.axhspan(b_lo, b_hi, color="#f5c542", alpha=0.25, lw=0)
    for val, name, col in ((r.fib_50, "フィボ50%", C_FIB), (r.fib_618, "フィボ61.8%", C_FIB), (r.fib_786, "78.6%", C_END)):
        if inside(val):
            ax.hlines(val, -1, right, color=col, lw=0.8)
            labels.append((val, name, col))
    if pd.notna(r.flip_lo):
        if r.flip_hi > ylo and r.flip_lo < yhi:
            ax.axhspan(r.flip_lo, max(r.flip_hi, r.flip_lo + 0.005), color=C_FLIP, alpha=0.3, lw=0)
            labels.append((min(max((r.flip_lo + r.flip_hi) / 2, ylo), yhi), "転換ライン", C_FLIP))
        elif not small:
            up = r.flip_lo >= yhi
            labels.append((np.inf if up else -np.inf,
                           f"転換ライン {r.flip_lo:.3f}〜{r.flip_hi:.3f} は{'上' if up else '下'}の外", C_FLIP))

    # 型の点とネックライン
    kind = r.pattern_kind
    names = {"double": ["1", "2"], "triple": ["1", "2", "3"], "hs": ["左肩", "頭", "右肩"]}[kind]
    for (k, price), name in zip(points, names):
        if zoom or small:
            mark(ax, X(k), price, name, "#222", 0, -22 if long else 22, fs=fs + 1)
        else:
            ax.plot(X(k), price, "o", mfc="none", mec="#222", ms=5)
    x0 = X(points[0][0])
    nx = np.array([x0, right])
    ny = r.neck_y0 + r.neck_slope * (nx + first - r.neck_x0)
    ax.plot(nx, ny, color=C_NECK, lw=2)
    for k, price in necks:
        ax.plot(X(k), price, "s", color=C_NECK, ms=4)
    ax.text(x0, r.neck_y0 + r.neck_slope * (x0 + first - r.neck_x0), "ネックライン ", color=C_NECK,
            fontsize=fs, ha="right", va="center", clip_on=True, zorder=8,
            bbox=dict(fc="white", ec="none", alpha=0.7, pad=0.3))

    if zoom:
        m = int(r.break_i)
        mark(ax, X(m), full.c.iloc[m], "抜けた足", C_NECK, -34, 30 if long else -30, fs=9)

    # 入る所・損切り・利確(判断の足で決まる値)
    ax.plot(len(d) - 1, r.entry, "<", color=C_IN, ms=9, zorder=8)
    ax.hlines(r.entry, -1, right, color=C_IN, lw=0.9, ls="--")
    ax.hlines(r.stop, -1, right, color=C_STOP, lw=0.8, ls="--")
    ax.hlines(r.stop, x0, right, color=C_STOP, lw=1.8)
    ax.plot(X(points[-1][0]), r.stop_edge, "x", color=C_STOP, ms=8, mew=2)
    if not small:
        labels.append((r.entry, f"入り方{r.entry_kind} {r.entry:.3f}", C_IN))
        labels.append((r.stop, f"損切り {r.stop:.3f}", C_STOP))
    if inside(r.target):
        ax.hlines(r.target, -1, right, color="#d18b00", lw=1.8)
        labels.append((r.target, f"利確 {r.target:.3f}", C_TP))
    elif not small:
        up = r.target >= yhi
        labels.append((np.inf if up else -np.inf, f"利確 {r.target:.3f} は{'上' if up else '下'}の外", C_TP))
    if q2 and (zoom or small):
        neck = r.neck_at_break
        arrows = [(neck, r.neck_gap_pips, r.neck_gap_atr, "ネック", 0.56)]
        if pd.notna(r.flip_gap_pips):
            edge = r.flip_lo if r.flip_lo > b_hi else r.flip_hi
            arrows.append((edge, r.flip_gap_pips, r.flip_gap_atr, "転換ライン", 0.8))
        for val, pips, atrs, name, xf in arrows:
            xx = right * xf
            if pips > 0:
                edge = b_hi if val > b_hi else b_lo
                ax.annotate("", (xx, val), (xx, edge), arrowprops=dict(arrowstyle="<->", color="red", lw=2), zorder=9)
                text, ym = f"{name}\n{pips} pips\nATRの{atrs}倍", (val + edge) / 2
            else:
                text, ym = f"{name}は\n帯の中", min(max(val, b_lo), b_hi)
            if not small:
                ax.text(xx - 1.5, min(max(ym, ylo + pad), yhi - pad), text, color="red", fontsize=8.5, va="center",
                        ha="right", zorder=9, linespacing=1.15, bbox=dict(fc="white", ec="red", pad=1, alpha=0.85))
    level_labels(ax, labels, fs=fs, height_in=4.6 if not small else 2.0)
    if zoom:
        ticks(ax, d, 0, "%m/%d %H:%M")
        kinds = [f"実体がATRの{r.candle_body_atr:.2f}倍"]
        kinds += [t for f, t in ((r.candle_engulf, "包み足"), (r.candle_pin, "ピンバー"), (r.candle_big, "大きい実体"),
                                 (r.candle_harami, "はらみ足"), (r.candle_long_counter_wick, "逆向きの長いヒゲ")) if f]
        head = "確認足の条件を満たす" if r.confirm_ok else "確認足の条件に届かない"
        ax.set_title(f"下の段の拡大: 直近の5分足 {len(d)}本(右端が判断の足)\n"
                     f"抜けた足(緑の丸): ネックを越えた幅はATRの{r.break_width_atr:.2f}倍\n"
                     f"判断の足(右端): {'・'.join(kinds)}\n→ {head}", fontsize=10)
    elif not small:
        ticks(ax, d, 0, "%m/%d %H:%M")
        ax.set_title(f"下の段: 5分足 {len(d)}本(右端が判断の足。この後は描いていない)\n"
                     f"損切り=型の端(×)の外へATRの{P.stop_atr}倍 利確=4時間足の直近の" + ("高値" if long else "安値"),
                     fontsize=10)


# ---------------------------------------------------------------- 表と説明
def yn(x):
    return "はい" if x else "いいえ"


def reason_table(ax, r):
    ax.axis("off")
    if pd.isna(r.flip_gap_pips):
        flip, fd = "ない", "線なし"
    else:
        flip = "ある・着いた" if r.reason_flip else "ある・未到達"
        fd = f"線が帯の外へ {r.flip_gap_pips} pips(ATRの{r.flip_gap_atr}倍)"
    depth = "不明" if pd.isna(r.retrace_pct) else f"一番深い戻り {r.retrace_pct}%"
    rows = [["根拠", "ある・ない", "帯(50〜61.8%)からの距離など"],
            ["A フィボの帯", "着いた" if r.reason_fib else "着いていない", depth],
            ["B 反転パターン", f"{r.pattern}", f"ネックが帯の外へ {r.neck_gap_pips} pips(ATRの{r.neck_gap_atr}倍)"],
            ["C 転換ライン", flip, fd]]
    t = ax.table(cellText=rows, colWidths=[0.24, 0.22, 0.54], bbox=[0, 0.2, 1, 0.8], cellLoc="left")
    t.auto_set_font_size(False)
    t.set_fontsize(8.5)
    ax.text(0, 0.04, f"根拠の数: {r.reason_count}(帯の外は数えない・仮 V02)  {r.combo}",
            fontsize=10.5, transform=ax.transAxes)


USED = ["D04", "D05", "D06", "D07", "D08", "D09", "D10", "D11", "T02", "T03", "T04", "T05", "S01", "S02", "S03", "S04",
        "S05", "W02", "W06", "W08", "W09", "H05", "H07", "H08", "H09", "B01", "B03", "B04", "B05", "B08", "B10", "B11",
        "B12", "B13", "P03", "P05", "P06b", "P07", "P08", "P09", "P11", "P12", "P13", "L02", "L03", "L04", "L05", "L06",
        "L07", "L08", "L10", "L11", "L12", "V02", "V03", "V05", "N03", "N05", "N07", "N08", "N09", "N10", "N11", "E02",
        "E03", "E06", "E07", "E08", "E09", "E10", "C01", "C02", "C03", "C05", "F01", "F03", "F07", "F08", "F10", "F11",
        "F12", "R02", "R04", "R06", "R08", "R09", "J01", "J04", "J05", "J06", "J09", "J10", "Z01", "M01", "M02", "M03",
        "M04", "M05"]
USED += sorted(k for k in P.rows if k.startswith("X"))      # コードだけの決めごと(点検役が表に足した)


def provisional_text():
    parts = []
    for k in USED:
        row = P.rows[k]
        if not row["open"]:
            continue
        v = row["value"] if k.startswith("X") else row["value"].split("。")[0]
        parts.append(f"{k} {row['item'].split(' ', 1)[1]}={v}")
    half = (len(parts) + 1) // 2
    cols = []
    for block in (parts[:half], parts[half:]):
        lines = []
        for p in block:
            lines += textwrap.wrap(p, 27, subsequent_indent="  ")
        cols.append("\n".join(lines))
    # 2つの列の行数をそろえる
    return cols


PROV = provisional_text()


def footer_text(r):  # CORE K44 K47 K50
    e8 = [("上位足の向き", "一致"), ("ダウ", "一致"), ("サポレジ", "未定義"), ("型", "未定義"),
          ("ローソク足", "未定義"), ("インジケーター", "不明(使わない)"), ("ファンダ", "不明(未収集)"), ("リスクの位置", "未定義")]
    six = [("1 ダウは明確か", "未定義"), ("2 線は引けるか", "未定義"), ("3 上位と下位は一致か", "未定義"),
           ("4 移動平均など", "未計算"), ("5 明確な値動きか", "未定義"), ("6 損切り位置は明確か", "未定義")]
    text = ("8項目: " + " / ".join(f"{a}={b}" for a, b in e8)
            + "\n6つの質問: " + " / ".join(f"{a}={b}" for a, b in six)
            + f"\n抜けの3サイン: ビルドアップ={'あり' if r.buildup else 'なし'} / 上位足と同じ向き=はい / 損切りの蓄積=未確認(記録だけ)"
            + f"\n急変: {yn(r.crisis)} / 158円より上の買い: {yn(r.intervention)} / 上位足の壁: {yn(r.wall)}"
              f"({r.wall_label}まで {r.wall_pips} pips)"
            + "\n発表: 表なし / ファンダメンタルズ: 未収集 / 要人発言: 未収集(円の通貨)"
            + "\n斜めの線と収束の判定: まだ作っていない(期間とタッチの近さが未定 P17・P19・P20)。フラッグ等も未作成(P14)"
            + f"\nドル円 / 5分足 / 判断の足が確定した時刻: 日本時間 {jst(r.decision_close_utc)}"
              f"(世界標準時 {r.decision_close_utc[:16]})  場面番号 {r.scene_id}")
    return "\n".join("\n".join(textwrap.wrap(x, 42, subsequent_indent="    ")) for x in text.split("\n"))


def footer(ax, r, height):
    """height はこの欄の高さ(インチ)。字が重ならないように上から順に置く。"""
    ax.axis("off")
    y = 0.0

    def put(text, size, x=0.0, spacing=1.35, move=True):
        nonlocal y
        ax.text(x, 1 - y / height, text, fontsize=size, va="top", transform=ax.transAxes, linespacing=spacing)
        used = (text.count("\n") + 1) * size * spacing / 72 + 0.12
        if move:
            y += used
        return used

    put(footer_text(r), 9, spacing=1.45)
    put("この絵に使った仮の値(全部「仮」。番号は ASSUMPTIONS.csv。\nXで始まる番号は、コードを書く時に置いた決めごと)", 9)
    used = max(put(col, 6.5, x, move=False) for col, x in zip(PROV, (0, 0.51)))
    y += used


def footer_height(r):
    n = footer_text(r).count("\n") + 1
    prov = max(c.count("\n") + 1 for c in PROV)
    return (n * 9 * 1.45 + prov * 6.5 * 1.35 + 4 * 9 * 1.4 + 50) / 72


def save_png(fig, path):
    """色を256色に減らして保存する(1枚 3.6MB → 約0.9MB。線の色は残る)。"""
    fig.savefig(path)
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(path).convert("RGB")
    im.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(path, optimize=True)


def chart(r, name, head, q2=False):  # CORE K60
    side = "買い" if r.side == "long" else "売り"
    rr = "計算できない" if pd.isna(r.rr) else f"{r.rr:.2f}"
    rr_note = "" if pd.notna(r.rr) and r.rr >= P.rr_min else " → 2.0未満は見送り"
    lines = [(x, 12) for x in head.split("\n")]
    lines += [(f"{jst(r.decision_close_utc)}(日本時間) ドル円 5分足", 10.5),
              (f"{side}の形: {r.pattern}・入り方{r.entry_kind}", 10.5),
              (f"向き 週足:{r.dow_w} 日足:{r.dow_d} 4時間足:{r.dow_h4} 1時間足:{r.dow_h1}", 10.5),
              (f"リスクリワード {rr}{rr_note}", 14),
              (f"入る {r.entry:.3f} / 損切り {r.stop:.3f} / 利確 {r.target:.3f}", 10.5)]
    head_h = sum(s * 1.3 / 72 for _, s in lines) + 0.15
    foot = footer_height(r)
    heights = [head_h, 4.6, 4.6, 4.6, 1.3, foot]           # 題, 4時間足, 5分足, 拡大, 表, 説明(インチ)
    gaps = [0.55, 0.85, 1.2, 0.45, 0.1]
    total = sum(heights) + sum(gaps) + 0.3
    fig = plt.figure(figsize=(WIDTH, total), dpi=275)

    def box(top, h, width=0.86):
        return fig.add_axes([0.02, (total - top - h) / total, width, h / total])
    y = heights[0] + gaps[0]
    a1 = box(y, heights[1]); y += heights[1] + gaps[1]
    a2 = box(y, heights[2]); y += heights[2] + gaps[2]
    a5 = box(y, heights[3]); y += heights[3] + gaps[3]
    a3 = box(y, heights[4], 0.96); y += heights[4] + gaps[4]
    a4 = box(y, foot, 0.96)
    for ax in (a1, a2, a5):
        ax.yaxis.tick_right()
        ax.tick_params(axis="y", labelsize=9)
    pane_h4(a1, r)
    pane_m5(a2, r, q2=q2)
    pane_m5(a5, r, q2=q2, zoom=True)
    reason_table(a3, r)
    footer(a4, r, foot)
    yy = 0.06
    for text, size in lines:
        fig.text(0.02, 1 - yy / total, text, fontsize=size, va="top")
        yy += size * 1.3 / 72
    save_png(fig, OUT / name)
    plt.close(fig)


def spaced(df, n):
    """時刻の順に並んだ物から等間隔に n 件(M01)。"""
    if len(df) <= n:
        return df
    return df.iloc[np.unique(np.linspace(0, len(df) - 1, n).round().astype(int))]


def why(r):
    return "見送り: " + r.skip if r.skip else "条件を全部満たした"


def wrap(text, n=30):
    return "\n".join(textwrap.wrap(text, n))


def samples(df):
    m = df[df.stream == "main"].sort_values("decision_i")
    chosen = []
    for prefix, group, n, label in (
            ("sample3", m[m.reason_count == 3], P.n_sample, "根拠3つ"),
            ("sample2", m[m.combo.isin(["型+フィボ", "型+転換"])], 8, "根拠2つ"),      # X31
            ("skip", m[m.reason_count == 1], P.n_skip, "根拠1つ")):
        pick = spaced(group, n)
        for k, (_, r) in enumerate(pick.iterrows(), 1):
            head = f"見本 {label} {k}/{len(pick)}(全{len(group)}場面から)\n" + wrap(why(r))
            chart(r, f"{prefix}_{k:02d}.png", head)
            chosen.append((f"{prefix}_{k:02d}.png", r.scene_id))
    return chosen


def q2_sets(df):
    q = df[(df.stream == "q2") & (df.entry_kind == "A")].sort_values("decision_i")
    has = q[q.flip_lo.notna()].copy()
    has["dist"] = has[["neck_gap_pips", "flip_gap_pips"]].max(axis=1)
    has = has.sort_values(["dist", "decision_i"], kind="stable")
    pick = has.head(P.n_q2)            # M02: 距離の小さい方から(等間隔では遠い場面ばかりになった)
    chosen = []
    fig, axes = plt.subplots(6, 2, figsize=(WIDTH, 17.5), dpi=275)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.925, bottom=0.005, hspace=0.26, wspace=0.05)
    for ax in axes.flat:
        ax.axis("off")
    for k, ((_, r), ax) in enumerate(zip(pick.iterrows(), axes.flat), 1):
        head = (f"Q2 の {k}番(距離の小さい方から{len(pick)}場面。全{len(has)}場面)\n"
                f"帯の外へ: ネック {r.neck_gap_pips} pips / 転換ライン {r.flip_gap_pips} pips\n" + wrap(why(r)))
        chart(r, f"q2_{k:02d}.png", head, q2=True)
        chosen.append((f"q2_{k:02d}.png", r.scene_id))
        ax.axis("on")
        ax.set_xticks([])
        ax.set_yticks([])
        pane_m5(ax, r, q2=True, small=True)
        ax.set_title(f"{k}番 {jst(r.decision_close_utc, '%y/%m/%d')}\nネック {r.neck_gap_pips} / 線 {r.flip_gap_pips} pips",
                     fontsize=10)
    fig.suptitle("Q2 帯のどこまで外でよいか(外れた距離の小さい順)\n黄=フィボ50〜61.8% 青緑=転換ライン 緑=ネックライン\n"
                 "赤い矢印=帯からの外れ(距離はpips・値は全部仮)", fontsize=11)
    save_png(fig, OUT / "q2_list.png")
    plt.close(fig)
    chosen.append(("q2_list.png", " ".join(pick.scene_id)))
    no = spaced(q[q.flip_lo.isna()], P.n_noflip)
    for k, (_, r) in enumerate(no.iterrows(), 1):
        chart(r, f"q2_noflip_{k:02d}.png",
              f"転換ラインがない組(型とフィボの波) {k}/{len(no)}\nネックが帯の外へ {r.neck_gap_pips} pips\n" + wrap(why(r)), q2=True)
        chosen.append((f"q2_noflip_{k:02d}.png", r.scene_id))
    return chosen


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    df = pd.read_csv(ROUND3 / "scenes.csv")
    df["skip"] = df["skip"].fillna("")
    OUT.mkdir(exist_ok=True)
    chosen = []
    if what in ("samples", "all"):
        chosen += samples(df)
    if what in ("q2", "all"):
        chosen += q2_sets(df)
    path = OUT / f"index_{what}.csv"
    pd.DataFrame(chosen, columns=["file", "scene_id"]).to_csv(path, index=False)
    print(len(chosen), "枚")


if __name__ == "__main__":
    main()
