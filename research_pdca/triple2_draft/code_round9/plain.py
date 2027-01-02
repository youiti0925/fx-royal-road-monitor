"""round9 の絵とページ(描き方は code_round8/plain.py から)。1つの押し = 1つの場面。
値は round9/scenes.csv(基本の組)から取る。判断の足より後は渡さない・描かない。成績は計算しない。
使い方: python run.py してから python plain.py
"""
import base64
import io
import sys
from pathlib import Path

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

PAGE = REPO / "docs/research/round9/index.html"
PNG = F.OUT / "pictures"
BLUE, RED, GREEN, BAND, BLACK = "#1457c8", "#d40000", "#0a8a2a", "#ffcc33", "#111111"
N_DRAW = 30
BARS = F.all_bars(F.params())


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


def candles(ax, d):
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values,
           width=0.72, color=np.where(up, "#ffffff", "#b4b4b4"), edgecolor="#999999", lw=0.6, zorder=2)


def frame(title):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=150)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.07)
    fig.suptitle(title, fontsize=22, y=0.965)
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
    """波の端から f だけ戻った値段(買いも売りも同じ式)。"""
    return r.wave_end - f * (r.wave_end - r.wave_start)


def band(ax, r):
    """帯 = 38.2〜78.6%(濃い所は 50〜61.8%)。"""
    for a, b, al in ((.382, .50, .16), (.50, .618, .40), (.618, .786, .16)):
        y0, y1 = sorted([level(r, a), level(r, b)])
        ax.axhspan(y0, y1, color=BAND, alpha=al, lw=0, zorder=1)
    return sorted([level(r, .382), level(r, .786)])


def upto(r, tf):
    """大きい足: 判断の時までに確定した足 + できかけの足(15分足の判断の足まで)。"""
    base, t = BARS["M15"], int(r.i)
    close = base.end.iloc[t]
    d = BARS[tf][BARS[tf].end <= close]
    part = base.iloc[:t + 1]
    part = part[part.t >= d.end.iloc[-1]]
    d = d[["t", "o", "h", "l", "c"]]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(),
                                             l=part.l.min(), c=part.c.iloc[-1])])])
    return d.reset_index(drop=True)


def now_mark(ax, x, y, xt, yt, fs=19):
    ax.plot([x], [y], "o", color=BLACK, ms=10, zorder=9)
    ax.annotate("いまここ", (x, y), xytext=(xt, yt), fontsize=fs, ha="center", va="center", zorder=9,
                bbox=dict(fc="white", ec=BLACK, lw=2, pad=3), arrowprops=dict(arrowstyle="->", color=BLACK, lw=2.5))


def side_words(r):
    long = r.side == "long"
    return ("買い" if long else "売り"), ("上げ" if long else "下げ"), ("押しの底" if long else "戻りの上")


def big_picture(n, r, path):
    d = upto(r, "H4")
    i0, i1 = int(r.wave_start_h4), int(r.wave_end_h4)
    first = max(0, min(len(d) - 120, i0 - 10))
    d = d.iloc[first:].reset_index(drop=True)
    x0, x1, last = i0 - first, i1 - first, len(d) - 1
    long = r.side == "long"
    assert x1 <= last
    assert abs((d.l if long else d.h).iloc[x0] - r.wave_start) < 0.002, ("start", n)
    assert abs((d.h if long else d.l).iloc[x1] - r.wave_end) < 0.002, ("end", n)
    word, way, _ = side_words(r)
    fig, ax = frame(f"{n}番 {word}　① 大きく見た図(4時間足)")
    candles(ax, d)
    blo, bhi = band(ax, r)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=5, zorder=4, solid_capstyle="round")
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=BLUE, ms=9, zorder=5)
    ylo, yhi = min(d.l.min(), blo), max(d.h.max(), bhi)
    pad = (yhi - ylo) * 0.12
    ax.set_ylim(ylo - pad, yhi + pad)
    ax.set_xlim(-2, last + len(d) * 0.34)
    box(ax, last + len(d) * 0.05, level(r, .559), "帯", "#8a6500")
    # 「いまここ」は帯の外(押しの先)に置いて、「帯」の字と重ねない
    yt = blo - (yhi - ylo) * 0.10 if long else bhi + (yhi - ylo) * 0.10
    now_mark(ax, last, r.entry, last + len(d) * 0.17, min(max(yt, ylo - pad * 0.5), yhi + pad * 0.5), 20)
    k = x0 + (x1 - x0) * 0.4
    y = r.wave_start + (r.wave_end - r.wave_start) * 0.4
    box(ax, max(k, len(d) * 0.17), y, f"大きい{way}", BLUE, fs=16, ha="center")
    if r.spike:
        ax.plot([x1], [r.wave_end], "o", ms=20, mfc="none", mec=RED, mew=3, zorder=8)
    dates(ax, d, "%Y/%m/%d")
    save(fig, path)


def middle_picture(n, r, path):
    d = upto(r, "H1").iloc[-120:].reset_index(drop=True)
    last = len(d) - 1
    fig, ax = frame(f"{n}番　② 中くらいの図(1時間足・約5日)")
    candles(ax, d)
    blo, bhi = band(ax, r)
    ylo, yhi = min(d.l.min(), r.entry), max(d.h.max(), r.entry)
    pad = (yhi - ylo) * 0.10
    ax.set_ylim(ylo - pad, yhi + pad)
    ax.set_xlim(-2, last + 34)
    y0, y1 = max(blo, ylo - pad), min(bhi, yhi + pad)
    if y1 > y0:
        box(ax, last + 4, y0 + (y1 - y0) * 0.5, "帯", "#8a6500")
    step = (yhi - ylo) * 0.20
    now_mark(ax, last, r.entry, last + 20, r.entry + (step if r.entry < (ylo + yhi) / 2 else -step), 18)
    dates(ax, d, "%-m/%-d %H時")
    save(fig, path)


def spread(values, gap, lo, hi):
    """箱の高さを重ならないようにずらす。"""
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


KIND = {"A": "抜けてすぐ", "B": "戻ってから"}


def entry_picture(n, g, path, part=""):
    """g = 同じ抜けから出た入り方(1つか2つ)。最後の判断の足まで描く。"""
    base = BARS["M15"]
    r, rl = g[0], g[-1]
    t = int(rl.i)
    for x in g:
        assert str(base.end.iloc[int(x.i)]) == x.time and abs(base.c.iloc[int(x.i)] - x.entry) < 0.002
        assert (x.low_i, x.neck_i, x.wave_end) == (r.low_i, r.neck_i, r.wave_end)
    lo_i, nk, q = int(r.low_i), int(r.neck_i), int(r.low2_i)
    first = max(0, min(t - 90, lo_i - 30, nk - 12))
    d = base.iloc[first:t + 1].reset_index(drop=True)          # 判断の足まで
    last = len(d) - 1
    long = r.side == "long"
    sg = 1 if long else -1
    word, _, bottom = side_words(r)
    ext = base.l if long else base.h
    low = ext.iloc[lo_i]
    assert abs(low - r.low) < 0.002 and abs((base.h if long else base.l).iloc[nk] - r.neck) < 0.002, n
    fig, ax = frame(f"{n}番 {word}　③ 入る所{part}(15分足)")
    candles(ax, d)
    band(ax, r)
    stops = [x.stop for x in g]
    ylo, yhi = min(d.l.min(), *stops), max(d.h.max(), *stops)
    span = yhi - ylo
    near = ylo - span * 0.6 <= r.g1 <= yhi + span * 0.6
    if near:
        ylo, yhi = min(ylo, r.g1), max(yhi, r.g1)
    span = yhi - ylo
    # 入る向きの側に、矢印の字を置く空きを作る
    ylim = (ylo - span * (0.14 if long else 0.42), yhi + span * (0.42 if long else 0.14))
    ax.set_ylim(*ylim)
    step = ylim[1] - ylim[0]
    right = last + len(d) * 0.55
    ax.set_xlim(-2, right)
    # ネック(2回試した時は間の線)
    xa = max(nk - first - 3, 0) if q < 0 else max(lo_i - first - 3, 0)
    ax.hlines(r.neck, xa, last + 2, color=BLACK, lw=4, zorder=5)
    ax.plot([nk - first], [r.neck], "s", color=BLACK, ms=7, zorder=6)
    ax.text(last + 6, r.neck, "ネック", fontsize=16, zorder=8, ha="left", va="center",
            bbox=dict(fc="white", ec="none", pad=1, alpha=0.85))
    # 押しの底 / 戻りの上
    x = lo_i - first
    ax.plot([x], [low], "o", ms=16, color=BLUE, mec="white", mew=2, zorder=9)
    ax.text(min(max(x, len(d) * 0.12), last * 0.9), low - step * 0.03 * sg, bottom, color=BLUE,
            fontsize=16, ha="center", va="top" if long else "bottom", zorder=9,
            bbox=dict(fc="white", ec=BLUE, lw=1.5, pad=2))
    if q >= 0:
        ax.plot([q - first], [ext.iloc[q]], "o", ms=14, color="white", mec=BLUE, mew=3, zorder=9)
    # 損切り・利確
    x_from = int(r.i) - first - 6
    for v in stops:
        ax.hlines(v, x_from, right, color=RED, lw=3, zorder=6)
    if near:
        ax.hlines(r.g1, x_from, right, color=GREEN, lw=3.5, zorder=6)
    tshow = r.g1 if near else (ylim[1] if r.g1 > r.entry else ylim[0])
    ys = spread(np.clip([np.mean(stops), tshow], ylim[0] + step * 0.045, ylim[1] - step * 0.045), step * 0.09, ylim[0] + step * 0.045, ylim[1] - step * 0.045)
    xr = right - len(d) * 0.015
    lo_s, hi_s = f"{min(stops):.3f}", f"{max(stops):.3f}"
    box(ax, xr, ys[0], f"損切り {lo_s}" if lo_s == hi_s else f"損切り {lo_s}\n〜{hi_s}", RED, ha="right", fs=17)
    arrow = "" if near else (" ↑上" if r.g1 > r.entry else " ↓下")
    box(ax, xr, ys[1], f"利確 {r.g1:.3f}{arrow}", GREEN, ha="right", fill=not near, fs=17)
    # 入る所の矢印(入り方ごと)
    edge = yhi if long else ylo
    xs = [int(x.i) - first for x in g]
    if len(g) == 2:                                   # 左右に分けて字が重ならないようにする
        lab_x = [len(d) * 0.3, len(d) * 1.02]
    else:
        lab_x = [min(max(xs[0] - len(d) * 0.12, len(d) * 0.3), last)]
    lab_y = [edge + sg * span * 0.14] * len(g)
    for x, xi, tx, ty in zip(g, xs, lab_x, lab_y):
        ax.plot([xi], [x.entry], "o", color=BLACK, ms=9, zorder=10)
        ax.annotate(f"{KIND[x.kind]} で{word}\n{x.entry:.3f}", (xi, x.entry), xytext=(tx, ty), fontsize=17,
                    color="white", ha="center", va="center", zorder=11, bbox=dict(fc=BLACK, ec=BLACK, pad=4),
                    arrowprops=dict(arrowstyle="->", color=BLACK, lw=2.5, shrinkB=5))
    dates(ax, d, "%-d日%H:%M")
    save(fig, path)


def notes(g):
    out = []
    def add(x):
        if x not in out:
            out.append(x)
    for r in g:
        if r.spike:
            add("波の端が1本の長いひげ(①の赤い丸)")
        if r.x_wall_round:
            add("切りのいい値段がすぐ先")
        if r.x_wall_dw:
            add("日足・週足の線がすぐ先")
        if r.x_158:
            add("158円より上の買い")
        if r.x_spike:
            add("急な値動きの直後")
        if r.x_small_body:
            add("抜けてすぐの足の勢いが弱い")
        if r.x_no_buildup:
            add("抜ける前の溜めがない")
    return out


def main():
    s = pd.read_csv(F.OUT / "scenes.csv", encoding="utf-8-sig").sort_values(["i", "side", "kind"]).reset_index(drop=True)
    scenes = [list(g.itertuples()) for _, g in s.groupby("scene", sort=True)]
    assert [g[0].i for g in scenes] == sorted(g[0].i for g in scenes)
    total = len(scenes)
    # 決まった選び方: 30個以下なら全部。多ければ時刻順に k 個おき(手で選ばない)
    k = -(-total // N_DRAW)
    picked = list(range(0, total, k))
    PNG.mkdir(parents=True, exist_ok=True)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.png"):
        old.unlink()
    img = lambda p: "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
    rows, cards = [], []
    for si in picked:
        g = scenes[si]
        n, r = si + 1, g[0]
        later = [x for x in g if x.brk_i != r.brk_i]      # 別の抜けから出た2つ目。絵にすると1つ目の後の値動きが写る
        drawn = [x for x in g if x.brk_i == r.brk_i]
        files = [PNG / f"{n:02d}_big.png", PNG / f"{n:02d}_mid.png"]
        big_picture(n, r, files[0])
        middle_picture(n, r, files[1])
        files.append(PNG / f"{n:02d}_entry.png")
        entry_picture(n, drawn, files[-1])
        word = side_words(r)[0]
        when = jst(r.time)
        how = "と".join(f"「{KIND[x.kind]}」" for x in drawn)
        why = notes(g)
        for x in g:
            rows.append(dict(scene=n, entry_type=x.kind, time_utc=x.time, time_japan=jst(x.time).strftime("%Y-%m-%d %H:%M"),
                             side=word, entry=x.entry, stop=x.stop, target=x.g1, stop_pips=x.stop_pips,
                             target_over_stop=x.rr1, spike=x.spike, notes="・".join(why),
                             big_picture="pictures/" + files[0].name, middle_picture="pictures/" + files[1].name,
                             entry_picture="" if x in later else "pictures/" + files[2].name))
        detail = "<br>".join(f"{KIND[x.kind]}：{jst(x.time):%-m月%-d日 %H:%M}、損切りまで {x.stop_pips:.0f}pips、利確まではその {x.rr1:.1f}倍"
                             for x in drawn)
        note = f'<p class="why">気になる点：{"、".join(why)}</p>' if why else ""
        if later:
            note += "<p>この場面には後で2つ目の入り(戻ってから)があり、数に入れています。絵にすると1つ目より後の値動きが写るので、出していません。○×は上の絵だけで付けてください。</p>"
        alts = ["大きく見た図", "中くらいの図", "入る所"]
        cards.append(
            f'<section><h3><b>{n}番</b> {when:%Y年%-m月%-d日} <span>{word}</span></h3>'
            f'<p>入り方は{how}。<br>{detail}</p>{note}'
            + "".join(f'<img alt="{n}番 {a}" src="{img(p)}">' for a, p in zip(alts, files))
            + "<p class=ask>この場面は　○　／　×</p></section>")
    pd.DataFrame(rows).to_csv(F.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    na, nb = int((s.kind == "A").sum()), int((s.kind == "B").sum())
    firsts = pd.Series([g[0].time[:4] for g in scenes])
    years = "".join(f"<td>{int((firsts == str(y)).sum())}</td>" for y in range(2022, 2026))
    yin = "".join(f"<td>{int((s.time.str[:4] == str(y)).sum())}</td>" for y in range(2022, 2026))
    buy = sum(g[0].side == "long" for g in scenes)
    shown = "全部です" if k == 1 else f"時刻の順に{k}個おきに取った {len(picked)}個です"
    html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>入る所の作り直し(9回目)</title><style>
body{{margin:0 auto;max-width:720px;padding:10px;font-family:sans-serif;font-size:17px;line-height:1.6;background:#f2f2f2;color:#111}}
.tag{{background:#111;color:#fff;padding:8px 10px;font-weight:bold;text-align:center}}
section{{background:#fff;margin:16px 0;padding:8px;border-radius:8px}}
img{{width:100%;height:auto;display:block;margin:8px 0;border:1px solid #ddd}}
h1{{font-size:23px}}h2{{font-size:20px}}h3{{font-size:19px;margin:4px}}h3 span{{background:#111;color:#fff;padding:0 10px}}
p{{margin:6px 4px}}.why{{color:#b00000}}.ask{{font-size:21px;font-weight:bold;text-align:center}}
table{{border-collapse:collapse;width:100%;background:#fff}}td,th{{border:1px solid #999;padding:4px;text-align:center}}
</style></head><body>
<div class="tag">観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>
<h1>場面は {total}個でした(3年半。月に約{total / 42:.1f}個)</h1>
<p><b>お願い：番号ごとに ○ か × を教えてください。</b></p>
<p>ドル円。入る回数は {len(s)}回(抜けてすぐ {na}回、戻ってから {nb}回)。場面は買い {buy}個、売り {total - buy}個。</p>
<table><tr><th></th><th>2022</th><th>2023</th><th>2024</th><th>2025(6月まで)</th></tr><tr><th>場面</th>{years}</tr><tr><th>入る回数</th>{yin}</tr></table>
<h2>探し方(売りの場合。買いは上下が逆)</h2>
<p>1. 4時間足の大きい下げを見る(日足が逆なら見ない)。<br>
2. 下げの4割〜8割弱まで戻る(黄色の帯。濃い所は半分〜6割)。<br>
3. 黒い線＝ネック。戻りの上を付ける直前の、小さい谷です。戻りの上を2回試した時は、その間の谷です。<br>
4. 15分足がネックを割って閉じたら入る(抜けてすぐ)。または、ネックの近くまで戻ってから、もう一度ネックの下で閉じたら入る(戻ってから)。<br>
白い丸は、戻りの上(押しの底)を2回目に試した所です。<br>
損切りは戻りの上の少し外。利確は大きい下げの端。利確が損切りの2倍より近い時は入りません。</p>
<h2>前(8回目)から変えた所</h2>
<p>・ネックの内側では入らないようにしました。<br>・ネックの決め方を変えました(上の3)。<br>・同じ戻りの2つの入り方は、1つの場面にまとめました。</p>
<p>下の場面は{shown}(良い物を選んでいません)。時刻は日本時間。絵は入ると決めた時までです。</p>
<p>赤い字は気になる点です(資料にあるのに<b>まだ入れていない決まり</b>に当たる、など)。</p>
{''.join(cards)}
</body></html>
"""
    PAGE.write_text(html, encoding="utf-8")
    print(pd.DataFrame(rows)[["scene", "time_japan", "side", "entry_type", "target_over_stop", "notes"]].to_string(index=False))
    print(total, len(picked), "page MB", PAGE.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
