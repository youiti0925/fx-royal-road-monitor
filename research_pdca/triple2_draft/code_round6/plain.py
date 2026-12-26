"""round6(元は code_round5/plain.py。絵の描き方は同じ): 場面を所有者向けの単純な絵にする。判断の足より後は渡さない・描かない。成績は計算しない。
使い方: python plain.py  (B で新しく出た場面の絵、pictures.csv、docs/research/round6/index.html を作る)
"""
import base64
import io
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

from common import Params, load_bars

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False

SRC = REPO / "research_pdca/triple2_draft/round6/scenes.csv"
OUT = REPO / "research_pdca/triple2_draft/round6"
PAGE = REPO / "docs/research/round6/index.html"
BLUE, RED, GREEN, BAND, BLACK = "#1457c8", "#d40000", "#0a8a2a", "#ffcc33", "#111111"
P = Params()
assert (P.start, P.end) == ("2022-01-01", "2025-07-01")
BARS = load_bars(P)
M5, H4 = BARS["M5"], BARS["H4"]


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


def candles(ax, d):
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    face = np.where(up, "#ffffff", "#b4b4b4")
    ax.vlines(x, d.l.values, d.h.values, color="#a8a8a8", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values,
           width=0.72, color=face, edgecolor="#a8a8a8", lw=0.6, zorder=2)


def frame(title):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=200)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.07)
    fig.suptitle(title, fontsize=25, y=0.965)
    for s in ax.spines.values():
        s.set_color("#cccccc")
    ax.set_yticks([])
    return fig, ax


def dates(ax, d, fmt):
    pos = [int(len(d) * f) for f in (0.08, 0.5, 0.92)]
    ax.set_xticks(pos, [jst(d.t.iloc[i]).strftime(fmt) for i in pos], fontsize=13, color="#777777")
    ax.tick_params(length=0)


def label(ax, x, y, text, color, ha="left", va="center", fs=22, **kw):
    ax.text(x, y, text, color=color, fontsize=fs, ha=ha, va=va, zorder=8,
            bbox=dict(fc="white", ec=color, lw=2, pad=3), **kw)


def save(fig, path):
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(96, dither=Image.Dither.NONE).save(path, optimize=True)


def big_picture(n, r, path):
    """4時間足。判断の時までだけ。最後の1本は、できかけの足(5分足の判断の足まで)。"""
    t, j = int(r.decision_i), int(r.h4_j)
    part = M5[(M5.t >= H4.end.iloc[j]) & (M5.index <= t)]
    d = H4.iloc[:j + 1][["t", "o", "h", "l", "c"]]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(),
                                             l=part.l.min(), c=part.c.iloc[-1])])], ignore_index=True)
    i0, i1 = int(r.fib_start_h4), int(r.fib_end_h4)
    first = max(0, min(len(d) - 120, i0 - 10))
    d = d.iloc[first:].reset_index(drop=True)
    x0, x1, last = i0 - first, i1 - first, len(d) - 1
    assert x1 <= last
    short = r.side == "short"
    # 線の両端がろうそくの先に乗っていること
    assert abs((d.h if short else d.l).iloc[x0] - r.fib_start) < 0.002, ("start", n)
    assert abs((d.l if short else d.h).iloc[x1] - r.fib_end) < 0.002, ("end", n)
    fig, ax = frame(f"{n}番 {'売り' if short else '買い'}　大きく見た図")
    candles(ax, d)
    lo50 = (r.fib_382 + r.fib_618) / 2
    blo, bhi = sorted([lo50, r.fib_618])
    right = last + len(d) * 0.30
    ax.axhspan(blo, bhi, xmin=0, xmax=1, color=BAND, alpha=0.35, lw=0, zorder=1)
    ax.plot([x0, x1], [r.fib_start, r.fib_end], color=BLUE, lw=6, zorder=4, solid_capstyle="round")
    ax.plot([x0, x1], [r.fib_start, r.fib_end], "o", color=BLUE, ms=11, zorder=5)
    ylo = min(d.l.min(), blo, r.entry)
    yhi = max(d.h.max(), bhi, r.entry)
    pad = (yhi - ylo) * 0.14
    ax.set_ylim(ylo - pad, yhi + pad)
    ax.set_xlim(-2, right)
    # 「戻りの帯」は帯の上で、流れの線と重ならない側(左寄り)か右の余白
    label(ax, last + len(d) * 0.04, (blo + bhi) / 2, "戻りの帯", "#8a6500", fs=19)
    # 流れ: 線の端の横。左に場所がない時は右
    leftside = (x1 + 2) / (right + 2) > 0.45
    ax.annotate("下げの流れ" if short else "上げの流れ", (x1, r.fib_end), xytext=(-18 if leftside else 18, 0),
                textcoords="offset points", color=BLUE, fontsize=20, ha="right" if leftside else "left",
                va="center", zorder=8, bbox=dict(fc="white", ec=BLUE, lw=2, pad=3))
    # いまここ: 帯の字を避けて、帯の反対側から指す
    mid = (blo + bhi) / 2
    down = r.entry < mid
    y_text = r.entry - (yhi - ylo) * 0.22 if down else r.entry + (yhi - ylo) * 0.22
    y_text = min(max(y_text, ylo - pad * 0.4), yhi + pad * 0.4)
    ax.annotate("いまここ", (last, r.entry), xytext=(last + len(d) * 0.13, y_text), fontsize=22, color=BLACK,
                ha="center", va="center", zorder=9, bbox=dict(fc="white", ec=BLACK, lw=2, pad=3),
                arrowprops=dict(arrowstyle="simple,head_length=1,head_width=1,tail_width=0.35", fc=BLACK, ec=BLACK))
    dates(ax, d, "%Y/%m/%d")
    save(fig, path)


def entry_picture(n, r, path):
    """5分足。判断の足が右端。"""
    t = int(r.decision_i)
    assert str(M5.t.iloc[t]) == r.decision_open_utc
    assert abs(M5.c.iloc[t] - r.entry) < 0.002
    short = r.side == "short"
    pts, necks = json.loads(r.points), json.loads(r.neck_points)
    for i, p in pts:
        assert abs((M5.h if short else M5.l).iloc[i] - p) < 0.002, ("pt", n)
    for i, p in necks:
        assert abs((M5.l if short else M5.h).iloc[i] - p) < 0.002, ("neck", n)
    first = min(t - 119, min(i for i, _ in pts) - 15)
    d = M5.iloc[first:t + 1].reset_index(drop=True)      # 判断の足まで
    last = len(d) - 1
    word = "売り" if short else "買い"
    fig, ax = frame(f"{n}番 {word}　入る所")
    candles(ax, d)
    shape = sorted(pts + necks)
    ax.plot([i - first for i, _ in shape], [p for _, p in shape], color=BLUE, lw=4.5, zorder=4,
            solid_capstyle="round", solid_joinstyle="round")
    ax.plot([i - first for i, _ in pts], [p for _, p in pts], "o", color=BLUE, ms=11, zorder=5)
    ax.plot([i - first for i, _ in necks], [p for _, p in necks], "o", color=BLUE, ms=8, zorder=5)
    # ネックは判断の足まで。斜めで損切りの外まで伸びる時は、抜けた所の少し先で止める
    end = t
    neck_t = r.neck_y0 + r.neck_slope * (t - r.neck_x0)
    if (neck_t > r.stop) if short else (neck_t < r.stop):
        end = min(t, int(r.break_i) + 5)
    nx = np.array([min(i for i, _ in pts) - 6, end])
    ax.plot(nx - first, r.neck_y0 + r.neck_slope * (nx - r.neck_x0), color=BLACK, lw=3, zorder=3)

    # 縦の範囲。利確が遠すぎる時は、端に値段を箱で書く
    ylo = min(d.l.min(), r.entry, r.stop)
    yhi = max(d.h.max(), r.entry, r.stop)
    span = yhi - ylo
    near = (r.target >= ylo - 1.0 * span) if short else (r.target <= yhi + 1.0 * span)
    if near:
        ylo, yhi = min(ylo, r.target), max(yhi, r.target)
    span = yhi - ylo
    ylim = [ylo - span * 0.14, yhi + span * 0.14]
    if not near:
        ylim[0 if short else 1] += (-1 if short else 1) * span * 0.08
    step = ylim[1] - ylim[0]
    if not near:                       # 端の利確の箱と、入る値段の箱が重ならない余白
        need = r.entry - step * 0.30 if short else r.entry + step * 0.30
        ylim = [min(ylim[0], need), ylim[1]] if short else [ylim[0], max(ylim[1], need)]
    ax.set_ylim(*ylim)
    right = last + len(d) * 0.52
    ax.set_xlim(-2, right)
    xr = right - len(d) * 0.02
    x_from = last - 30
    ax.hlines(r.stop, x_from, right, color=RED, lw=4, zorder=6)
    off = (ylim[1] - ylim[0]) * 0.045
    ax.text(xr, r.stop + (off if short else -off), f"損切り {r.stop:.3f}", color=RED, fontsize=20,
            ha="right", va="center", zorder=8, bbox=dict(fc="white", ec=RED, lw=2, pad=3))
    if near:
        ax.hlines(r.target, x_from, right, color=GREEN, lw=4, zorder=6)
        ax.text(xr, r.target + (-off if short else off), f"利確 {r.target:.3f}", color=GREEN, fontsize=20,
                ha="right", va="center", zorder=8, bbox=dict(fc="white", ec=GREEN, lw=2, pad=3))
    else:
        y = ylim[0] + off * 1.1 if short else ylim[1] - off * 1.1
        ax.text(xr, y, f"利確 {r.target:.3f} {'↓下' if short else '↑上'}", color="white", fontsize=20,
                ha="right", va="center", zorder=8, bbox=dict(fc=GREEN, ec=GREEN, pad=5))
    # 入る値段の矢印。右の余白から判断の足を指す
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=9)
    ax.annotate(f"{word} {r.entry:.3f}", (last + 0.8, r.entry),
                xytext=(last + len(d) * 0.29, r.entry - step * 0.13 if short else r.entry + step * 0.13),
                fontsize=22, color="white", ha="center", va="center", zorder=9,
                bbox=dict(fc=BLACK, ec=BLACK, pad=5),
                arrowprops=dict(arrowstyle="simple,head_length=1.2,head_width=1.2,tail_width=0.45", fc=BLACK, ec=BLACK))
    xn = nx[0] - first
    yn = r.neck_y0 + r.neck_slope * (nx[0] - r.neck_x0)
    room = xn > 18                     # 左に場所がない時は、線の左端の下に書く
    if room:
        ax.text(xn, yn, "ネック ", color=BLACK, fontsize=15, ha="right", va="center", zorder=8)
    else:                              # 左に場所がない時は、線の途中で型と反対の側に書く
        xm = xn + (end - first - xn) * 0.55
        ym = r.neck_y0 + r.neck_slope * (xm + first - r.neck_x0)
        gap = (ylim[1] - ylim[0]) * 0.015
        ax.text(xm, ym - gap if short else ym + gap, "ネック", color=BLACK, fontsize=15, ha="center",
                va="top" if short else "bottom", zorder=8, bbox=dict(fc="white", ec="none", pad=1, alpha=0.8))
    dates(ax, d, "%H:%M" if d.t.iloc[-1] - d.t.iloc[0] < pd.Timedelta("20h") else "%-d日%H:%M")
    save(fig, path)
    return near


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(SRC)
    df = df[(df.variant == "B") & ~df.same_as_old9].sort_values(["decision_i", "side"]).reset_index(drop=True)
    total = len(df)
    step = -(-total // 30)          # 30 を超える時は k 個おき
    df = df.iloc[::step].reset_index(drop=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    rows, cards, seen = [], [], {}
    for k, r in enumerate(df.itertuples(), 1):
        a, b = OUT / f"{k:02d}_big.png", OUT / f"{k:02d}_entry.png"
        big_picture(k, r, a)
        near = entry_picture(k, r, b)
        when = jst(r.decision_close_utc)
        side = "売り" if r.side == "short" else "買い"
        notes = []
        if r.side == "long" and r.dow_h4 != "上昇":
            notes.append("4時間足が直前の安値を割った後の買いです。")
        if r.side == "short" and r.dow_h4 != "下降":
            notes.append("4時間足が直前の高値を超えた後の売りです。")
        dup = seen.get(r.pattern_id)
        seen.setdefault(r.pattern_id, k)
        if dup:
            notes.append(f"{dup}番と同じ形で、もう一度入る場面です。")
        far = float(r.neck_gap_pips)            # 点検で足した: 形のネックが帯からどれだけ離れているか(判断の時の値)
        if far >= 20:
            notes.append(f"形ができた所は、帯から約{far / 100:.1f}円離れています（帯に触れたのは前です）。")
        rows.append(dict(number=k, time_utc=r.decision_close_utc, time_japan=when.strftime("%Y-%m-%d %H:%M"), side=side,
                         entry=r.entry, stop=r.stop, target=r.target, stop_pips=round(abs(r.entry - r.stop) * 100, 1),
                         entry_kind="次の足" if r.entry_kind == "A" else "戻って反発", reasons=r.reason_count, combo=r.combo,
                         pattern_from_band_pips=round(far, 1),
                         h4_direction=r.dow_h4, target_line_in_picture=near, big_picture=a.name, entry_picture=b.name))
        img = lambda p: "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
        note = f"<p>{''.join(notes)}</p>" if notes else ""
        cards.append(f'<section><h3><b>{k}番</b> {when:%Y年%-m月%-d日 %H:%M} <span>{side}</span></h3>{note}'
                     f'<img alt="{k}番 大きく見た図" src="{img(a)}"><img alt="{k}番 入る所" src="{img(b)}">'
                     f'<p class="ask">{k}番は　○ ・ ×</p></section>')
    pd.DataFrame(rows).to_csv(OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    buys = sum(x["side"] == "買い" for x in rows)
    n = len(rows)
    far_n = sum(x["pattern_from_band_pips"] >= 20 for x in rows)
    thin = "" if step == 1 else f"新しい {total} 個から {step} 個おきに選びました。"
    html = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>買いを探した場面の絵</title><style>
body{margin:0 auto;max-width:640px;padding:10px;font-family:sans-serif;font-size:17px;line-height:1.6;background:#f2f2f2;color:#111}
.tag{background:#111;color:#fff;padding:8px 10px;font-weight:bold;text-align:center}
section{background:#fff;margin:16px 0;padding:8px;border-radius:8px}
img{width:100%;height:auto;display:block;margin:8px 0;border:1px solid #ddd}
h1{font-size:22px}h3{font-size:19px;margin:4px}h3 span{background:#111;color:#fff;padding:0 10px}
.ask{font-size:24px;text-align:center;font-weight:bold;margin:6px}
</style></head><body>
<div class="tag">観測専用 / READY通知不可 / 売買未使用</div>
<p><b>成績は計算していません。</b>勝ったか負けたかは、調べても見てもいません。絵は、入ると決めた時までで切っています。</p>
""" + f"""<h1>新しく出た場面 {n}個（買い{buys}・売り{n - buys}、ドル円）</h1>
<p>「直前の安値を割っても、買いを探す」にして、新しく出た場面です。{thin}売りも同じ扱いにした場合を入れています（売りもそうするかは、まだ聞いていません）。</p>
<p><b>お願い：</b>番号ごとに、自分ならそこで入るなら ○、入らないなら × を返してください。例「1○ 2× 3○」。<br>
それと、<b>売りも同じ扱い（直前の高値を超えても売りを探す）にしますか？</b></p>
<p>AI が勝手に足した決まりを外した形です。まだ承認はもらっていません。時刻は日本時間です。</p>
<p><b>注意：</b>入り方は、前に見てもらった24個の絵と同じ作りのままです（「入る所が全くだめ」と言われた作り）。入る所の直しは、まだです。<br>
{n}個のうち{far_n}個は、形ができた所が帯から離れています（番号の下に書きました）。</p>
<p>絵の見方：青い太線＝流れと形。黄色い帯＝戻りを待つ場所。黒い線＝ネック。赤＝損切り。緑＝利確。<br>
帯まで戻っていなくても、ほかの理由で入る場面があります。その理由の線は、この絵には描いていません。</p>
""" + "\n".join(cards) + "\n</body></html>\n"
    PAGE.write_text(html, encoding="utf-8")
    print(pd.DataFrame(rows).to_string(index=False))
    print("total new", total, "step", step, "page MB", PAGE.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
