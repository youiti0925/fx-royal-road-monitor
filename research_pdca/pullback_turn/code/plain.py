"""round10 の絵とページ(描き方は code_round9/plain.py。足を差し替えられるようにし、矢印を短くした)。
値は round10/scenes_<段>.csv から取る。判断の足より後は渡さない・描かない。成績は計算しない。
使い方: python run.py report してから python plain.py
"""
import base64
import io
import sys

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

import finder as F
from common import REPO

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False

PAGE = REPO / "docs/research/round10/index.html"
PNG = F.OUT / "pictures"
BLUE, RED, GREEN, BAND, BLACK = "#1457c8", "#d40000", "#0a8a2a", "#ffcc33", "#111111"
N_DRAW = 20
DPI = 100
AXH = 6 * 0.82 * 72          # 絵の中の高さ(ポイント)
BARS = F.all_bars(F.params())
NAME = {"M1": "1分足", "M5": "5分足", "M15": "15分足", "M30": "30分足", "H1": "1時間足", "H4": "4時間足", "D": "日足"}
KIND = {"A": "抜けてすぐ", "B": "戻ってから"}
FMT = {"H1": "%-m/%-d", "M15": "%-m/%-d %H時", "M5": "%-d日%H:%M", "M1": "%-d日%H:%M"}


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


def candles(ax, d):
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values,
           width=0.72, color=np.where(up, "#ffffff", "#b4b4b4"), edgecolor="#999999", lw=0.5, zorder=2)


def frame(title):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=DPI)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.07)
    fig.suptitle(title, fontsize=21, y=0.965)
    for s in ax.spines.values():
        s.set_color("#cccccc")
    ax.set_yticks([])
    return fig, ax


def dates(ax, d, fmt):
    pos = [int((len(d) - 1) * f) for f in (0.08, 0.5, 0.92)]
    ax.set_xticks(pos, [jst(d.t.iloc[i]).strftime(fmt) for i in pos], fontsize=13, color="#777777")
    ax.tick_params(length=0)


def box(ax, x, y, text, color, fs=18, ha="left", va="center", fill=False, z=10):
    ax.text(x, y, text, color="white" if fill else color, fontsize=fs, ha=ha, va=va, zorder=z,
            bbox=dict(fc=color if fill else "white", ec=color, lw=2, pad=3))


def save(fig, path):
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(path, optimize=True)


def level(r, f):
    return r.wave_end - f * (r.wave_end - r.wave_start)


def band(ax, r):
    for a, b, al in ((.382, .50, .16), (.50, .618, .40), (.618, .786, .16)):
        y0, y1 = sorted([level(r, a), level(r, b)])
        ax.axhspan(y0, y1, color=BAND, alpha=al, lw=0, zorder=1)
    return sorted([level(r, .382), level(r, .786)])


def upto(r, entry_tf, tf):
    """判断の時までに確定した足 + できかけの足(入る足の判断の足まで)。"""
    base, t = BARS[entry_tf], int(r.i)
    close = base.end.values[t]
    d = BARS[tf].iloc[:int(np.searchsorted(BARS[tf].end.values, close, side="right"))]
    s = int(np.searchsorted(base.t.values, d.end.values[-1]))
    part = base.iloc[s:t + 1]
    d = d[["t", "o", "h", "l", "c"]].iloc[-600:]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(),
                                             l=part.l.min(), c=part.c.iloc[-1])])])
    return d.reset_index(drop=True), int(np.searchsorted(BARS[tf].end.values, close, side="right"))


def marks(ax, r, x, ylim, blo, bhi):
    """「いまここ」(短い矢印)と「帯」の字。重ならない側を選ぶ。"""
    sg = 1 if r.side == "long" else -1
    ppp = AXH / (ylim[1] - ylim[0])
    at = lambda y: (y - ylim[0]) * ppp
    y0, y1 = max(blo, ylim[0]), min(bhi, ylim[1])
    by = float(np.clip(np.clip(level(r, .559), y0, y1), ylim[0] + 16 / ppp, ylim[1] - 16 / ppp)) if y1 > y0 else None
    dys = [-sg * 45, sg * 45, -sg * 85, sg * 85]
    ok = [v for v in dys if 16 < at(r.entry) + v < AXH - 16 and (by is None or abs(at(r.entry) + v - at(by)) > 34)]
    dy = ok[0] if ok else dys[0]
    if by is not None:
        box(ax, x + (ax.get_xlim()[1] - x) * 0.45, by, "帯", "#8a6500", 17, ha="center")
    ax.plot([x], [r.entry], "o", color=BLACK, ms=9, zorder=9)
    ax.annotate("いまここ", (x, r.entry), xytext=(38, dy), textcoords="offset points", fontsize=17, ha="center",
                va="center", zorder=11, bbox=dict(fc="white", ec=BLACK, lw=2, pad=3),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=2.2, shrinkA=0, shrinkB=4))


def side_words(r):
    long = r.side == "long"
    return ("買い" if long else "売り"), ("上げ" if long else "下げ"), ("押しの底" if long else "戻りの上")


def big_picture(head, ladder, r, path):
    wave, entry, _, _ = F.LADDERS[ladder]
    d, closed = upto(r, entry, wave)
    cut_off = closed - min(closed, 600)          # d の先頭が全体の何本目か
    i0, i1 = int(r.wave_start_h4) - cut_off, int(r.wave_end_h4) - cut_off
    first = max(0, min(len(d) - 120, i0 - 10))
    d = d.iloc[first:].reset_index(drop=True)
    x0, x1, last = i0 - first, i1 - first, len(d) - 1
    long = r.side == "long"
    assert 0 <= x0 < x1 <= last
    assert abs((d.l if long else d.h).iloc[x0] - r.wave_start) < 0.002, ("start", head)
    assert abs((d.h if long else d.l).iloc[x1] - r.wave_end) < 0.002, ("end", head)
    _, way, _ = side_words(r)
    fig, ax = frame(f"{head}　① 大きく見た図({NAME[wave]})")
    candles(ax, d)
    blo, bhi = band(ax, r)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=5, zorder=4, solid_capstyle="round")
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=BLUE, ms=9, zorder=5)
    ylo, yhi = min(d.l.min(), blo), max(d.h.max(), bhi)
    pad = (yhi - ylo) * 0.12
    ylim = (ylo - pad, yhi + pad)
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, last + len(d) * 0.30)
    marks(ax, r, last, ylim, blo, bhi)
    k = x0 + (x1 - x0) * 0.4
    y = r.wave_start + (r.wave_end - r.wave_start) * 0.4
    box(ax, min(max(k, len(d) * 0.17), len(d) * 0.85), y, f"大きい{way}", BLUE, fs=16, ha="center")
    if r.spike:
        ax.plot([x1], [r.wave_end], "o", ms=20, mfc="none", mec=RED, mew=3, zorder=8)
    dates(ax, d, FMT[wave] if wave in FMT else "%-m/%-d")
    save(fig, path)


def middle_picture(head, ladder, r, path):
    _, entry, _, mid = F.LADDERS[ladder]
    d = upto(r, entry, mid)[0].iloc[-120:].reset_index(drop=True)
    last = len(d) - 1
    fig, ax = frame(f"{head}　② 中くらいの図({NAME[mid]})")
    candles(ax, d)
    blo, bhi = band(ax, r)
    ylo, yhi = min(d.l.min(), r.entry), max(d.h.max(), r.entry)
    pad = (yhi - ylo) * 0.10
    ylim = (ylo - pad, yhi + pad)
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, last + 34)
    marks(ax, r, last, ylim, blo, bhi)
    dates(ax, d, FMT[mid])
    save(fig, path)


def spread(values, gap, lo, hi):
    order = np.argsort(values)
    y = np.array(values, float)[order]
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] + gap)
    y -= max(0, y[-1] - hi)
    for i in range(len(y) - 2, -1, -1):
        y[i] = min(y[i], y[i + 1] - gap)
    out = np.empty(len(y))
    out[order] = y
    return out


def entry_picture(head, ladder, r, path):
    """1つ目の入り(判断の足)まで描く。入る印はそれ1つ。"""
    entry = F.LADDERS[ladder][1]
    base = BARS[entry]
    t = int(r.i)
    assert str(pd.Timestamp(base.end.iloc[t])) == r.time and abs(base.c.iloc[t] - r.entry) < 0.002
    lo_i, nk, q = int(r.low_i), int(r.neck_i), int(r.low2_i)
    first = max(0, min(t - 90, lo_i - 30, nk - 12))
    d = base.iloc[first:t + 1].reset_index(drop=True)          # 判断の足まで
    last = len(d) - 1
    long = r.side == "long"
    sg = 1 if long else -1
    word, _, bottom = side_words(r)
    ext = base.l if long else base.h
    low = ext.iloc[lo_i]
    assert abs(low - r.low) < 0.002 and abs((base.h if long else base.l).iloc[nk] - r.neck) < 0.002, head
    fig, ax = frame(f"{head}　③ 入る所({NAME[entry]})")
    candles(ax, d)
    band(ax, r)
    ylo, yhi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = yhi - ylo
    near = ylo - span * 0.6 <= r.g1 <= yhi + span * 0.6
    if near:
        ylo, yhi = min(ylo, r.g1), max(yhi, r.g1)
    span = yhi - ylo
    ylim = (ylo - span * (0.14 if long else 0.30), yhi + span * (0.30 if long else 0.14))
    ax.set_ylim(*ylim)
    step = ylim[1] - ylim[0]
    ppp = AXH / step
    right = last + len(d) * 0.55
    ax.set_xlim(-2, right)
    xa = max(nk - first - 3, 0) if q < 0 else max(lo_i - first - 3, 0)
    ax.hlines(r.neck, xa, last + 2, color=BLACK, lw=3.5, zorder=5)
    ax.plot([nk - first], [r.neck], "s", color=BLACK, ms=7, zorder=6)
    ax.text(last + len(d) * 0.03, r.neck, "ネック", fontsize=15, zorder=8, ha="left", va="center",
            bbox=dict(fc="white", ec="none", pad=1, alpha=0.85))
    x = lo_i - first
    ax.plot([x], [low], "o", ms=13, color=BLUE, mec="white", mew=2, zorder=9)
    ax.text(min(max(x, len(d) * 0.14), last * 0.88), low - 16 / ppp * sg, bottom, color=BLUE,
            fontsize=15, ha="center", va="top" if long else "bottom", zorder=9,
            bbox=dict(fc="white", ec=BLUE, lw=1.5, pad=2))
    if q >= 0:
        ax.plot([q - first], [ext.iloc[q]], "o", ms=11, color="white", mec=BLUE, mew=2.5, zorder=9)
    x_from = last - len(d) * 0.07
    ax.hlines(r.stop, x_from, right, color=RED, lw=3, zorder=6)
    if near:
        ax.hlines(r.g1, x_from, right, color=GREEN, lw=3.5, zorder=6)
    tshow = r.g1 if near else (ylim[1] if r.g1 > r.entry else ylim[0])
    edge = step * 0.045
    ys = spread(np.clip([r.stop, tshow], ylim[0] + edge, ylim[1] - edge), step * 0.09, ylim[0] + edge, ylim[1] - edge)
    xr = right - len(d) * 0.015
    box(ax, xr, ys[0], f"損切り {r.stop:.3f}", RED, ha="right", fs=16)
    arrow = "" if near else (" ↑上" if r.g1 > r.entry else " ↓下")
    box(ax, xr, ys[1], f"利確 {r.g1:.3f}{arrow}", GREEN, ha="right", fill=not near, fs=16)
    # 入る所の矢印(短く)。利確の字に当たる時は左へ逃がす
    dx, dy = 52, sg * 50
    if abs((ys[1] - r.entry) * ppp - dy) < 56:
        dx = -62
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=10)
    ax.annotate(f"{KIND[r.kind]}で{word}\n{r.entry:.3f}", (last, r.entry), xytext=(dx, dy), textcoords="offset points",
                fontsize=15, color="white", ha="center", va="center", zorder=11, bbox=dict(fc=BLACK, ec=BLACK, pad=4),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=2.2, shrinkA=0, shrinkB=5))
    dates(ax, d, FMT[entry])
    save(fig, path)


DRAW = {"L1": "1時間足の組", "L3": "15分足の組"}
ROWS = [("L0", "4時間足の波 → 15分足で入る(前回の大きい版)"), ("L1", "1時間足の波 → 5分足で入る"),
        ("L2", "1時間足の波 → 1分足で入る"), ("L4", "30分足の波 → 5分足で入る"), ("L3", "15分足の波 → 1分足で入る")]


def count_tables(c):
    c = c[c.zone == "38.2〜78.6%"].set_index("ladder")
    out = []
    for key, title in ROWS:
        r = c.loc[key]
        out.append(f"<h3>{title}</h3><table><tr><th>場面</th><th>月に</th><th>入る回数</th><th>買い/売り(場面)</th></tr>"
                   f"<tr><td>{int(r.scenes)}個</td><td>{r.scenes_per_month:.1f}個</td><td>{int(r.entries)}回</td>"
                   f"<td>{int(r.buy_scenes)}/{int(r.sell_scenes)}</td></tr>"
                   f"<tr><th>損切りの幅</th><th>利確の幅</th><th>底(上)から入るまで</th><th>手数料0.3pipsは損切りの</th></tr>"
                   f"<tr><td>{r.median_stop_pips:.0f}pips</td><td>{r.median_target_pips:.0f}pips</td>"
                   f"<td>{f"{r.median_hours:.1f}時間" if r.median_hours >= 1 else f"{r.median_hours * 60:.0f}分"}</td><td>{r.spread03_pct_of_stop:.1f}%</td></tr></table>")
    return "".join(out)


def main():
    PNG.mkdir(parents=True, exist_ok=True)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.png"):
        old.unlink()
    img = lambda p: "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
    rows, sections = [], []
    for ladder, label in DRAW.items():
        s = pd.read_csv(F.OUT / f"scenes_{ladder}.csv", encoding="utf-8-sig").sort_values(["i", "side", "kind"])
        firsts = s.drop_duplicates("scene").sort_values("i").reset_index(drop=True)    # 場面ごとの1つ目の入り
        total = len(firsts)
        # 決まった選び方: 時刻順に並べ、全体を20等分した各区切りの真ん中の1個(手で選ばない)
        picked = list(range(total)) if total <= N_DRAW else [int((j + .5) * total / N_DRAW) for j in range(N_DRAW)]
        sel = firsts.iloc[picked]
        assert set(sel.side) == {"long", "short"} and set(sel.time.str[:4]) == set(firsts.time.str[:4]) and len(set(sel.time.str[:4])) == 4
        cards = []
        for r in sel.itertuples():
            n = int(r.scene)
            word = side_words(r)[0]
            head = f"{n}番 {word}"
            files = [PNG / f"{ladder}_{n:03d}_{x}.png" for x in ("big", "mid", "entry")]
            big_picture(head, ladder, r, files[0])
            middle_picture(head, ladder, r, files[1])
            entry_picture(head, ladder, r, files[2])
            when = jst(r.time)
            rows.append(dict(ladder=ladder, scene=n, entry_type=r.kind, time_utc=r.time, time_japan=when.strftime("%Y-%m-%d %H:%M"),
                             side=word, entry=r.entry, stop=r.stop, target=r.g1, stop_pips=r.stop_pips, target_over_stop=r.rr1,
                             spike=r.spike, big_picture="pictures/" + files[0].name, middle_picture="pictures/" + files[1].name,
                             entry_picture="pictures/" + files[2].name))
            alts = ["大きく見た図", "中くらいの図", "入る所"]
            cards.append(
                f'<section><h3><b>{label} {n}番</b> {when:%Y年%-m月%-d日 %H:%M} <span>{word}</span></h3>'
                f'<p>入り方は「{KIND[r.kind]}」。損切りまで {r.stop_pips:.0f}pips、利確まではその {r.rr1:.1f}倍。</p>'
                + "".join(f'<img loading="lazy" alt="{label} {n}番 {a}" src="{img(p)}">' for a, p in zip(alts, files))
                + "<p class=ask>この場面は　○　／　×</p></section>")
        wave, entry = F.LADDERS[ladder][:2]
        sections.append(f'<h2 id="{ladder}">{label}({NAME[wave]}の波 → {NAME[entry]}で入る)</h2>'
                        f'<p>全部で{total}個。下は時刻の順に並べて、同じ間隔で取った{len(sel)}個です(良い物を選んでいません)。</p>' + "".join(cards))
    pd.DataFrame(rows).to_csv(F.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    c = pd.read_csv(F.OUT / "counts.csv", encoding="utf-8-sig")
    html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>細かい版(足を下げた版)</title><style>
body{{margin:0 auto;max-width:720px;padding:10px;font-family:sans-serif;font-size:17px;line-height:1.6;background:#f2f2f2;color:#111}}
.tag{{background:#111;color:#fff;padding:8px 10px;font-weight:bold;text-align:center}}
section{{background:#fff;margin:16px 0;padding:8px;border-radius:8px}}
img{{width:100%;height:auto;aspect-ratio:1/1;display:block;margin:8px 0;border:1px solid #ddd}}
h1{{font-size:23px}}h2{{font-size:20px}}h3{{font-size:18px;margin:12px 4px 4px}}h3 span{{background:#111;color:#fff;padding:0 10px}}
p{{margin:6px 4px}}.ask{{font-size:21px;font-weight:bold;text-align:center}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:15px}}td,th{{border:1px solid #999;padding:4px;text-align:center}}
th{{background:#eee;font-weight:normal}}
</style></head><body>
<div class="tag">観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>
<h1>足を下げると、場面は増えました</h1>
<p>ドル円、2022年〜2025年6月(3年半)。同じ見方のまま、足だけを下げて数えました。勝ち負けは数えていません。</p>
<p><b>お願い:番号ごとに ○ か × を教えてください。</b><br>
<a href="#L1">1時間足の組の絵へ</a>　／　<a href="#L3">15分足の組の絵へ</a></p>
{count_tables(c)}
<p>数字の幅と時間は、まん中の値です。足の組み合わせは AI が仮に決めました。これでよいか教えてください。</p>
<h2>探し方(売りの場合。買いは上下が逆)</h2>
<p>1. 大きい下げを見る(1つ上の足が上向きなら見ない)。<br>
2. 下げの4割〜8割弱まで戻る(黄色の帯。濃い所は半分〜6割)。<br>
3. 黒い線=ネック。戻りの上を付ける直前の、小さい谷です。戻りの上を2回試した時は、その間の谷です。<br>
4. 足がネックを割って閉じたら入る(抜けてすぐ)。または、ネックの近くまで戻ってから、もう一度下で閉じたら入る(戻ってから)。<br>
白い丸は、戻りの上(押しの底)を2回目に試した所です。赤い丸は、大きい波の端が長いひげの所です。<br>
損切りは戻りの上の少し外。利確は大きい下げの端。利確が損切りの2倍より近い時は入りません。</p>
<p>時刻は日本時間。絵は最初に入ると決めた時までです。まだ入れていない決まり(発表の前後はしない、など)があります。</p>
{''.join(sections)}
</body></html>
"""
    PAGE.write_text(html, encoding="utf-8")
    print(pd.DataFrame(rows)[["ladder", "scene", "time_japan", "side", "entry_type", "target_over_stop"]].to_string(index=False))
    print("page MB", PAGE.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
