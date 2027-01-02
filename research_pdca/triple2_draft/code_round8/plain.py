"""round8 の絵とページ(描き方は code_round7/plain.py から)。
値は round8/scenes.csv(基本の組)から取る。判断の足より後は渡さない・描かない。成績は計算しない。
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

PAGE = REPO / "docs/research/round8/index.html"
PNG = F.OUT / "pictures"
BLUE, RED, GREEN, BAND, BLACK = "#1457c8", "#d40000", "#0a8a2a", "#ffcc33", "#111111"
N_DRAW = 24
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


def entry_picture(n, r, path):
    base, t = BARS["M15"], int(r.i)
    assert str(base.end.iloc[t]) == r.time and abs(base.c.iloc[t] - r.entry) < 0.002
    lo_i, nk = int(r.low_i), int(r.neck_i)
    first = max(0, min(t - 90, lo_i - 30, nk - 12))
    d = base.iloc[first:t + 1].reset_index(drop=True)          # 判断の足まで
    last = len(d) - 1
    long = r.side == "long"
    word, _, bottom = side_words(r)
    low = (base.l if long else base.h).iloc[lo_i]
    assert abs(low - r.low) < 0.002 and abs((base.h if long else base.l).iloc[nk] - r.neck) < 0.002, n
    fig, ax = frame(f"{n}番 {word}　③ 入る所(15分足)")
    candles(ax, d)
    band(ax, r)
    ylo, yhi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = yhi - ylo
    near = ylo - span * 0.6 <= r.g1 <= yhi + span * 0.6
    if near:
        ylo, yhi = min(ylo, r.g1), max(yhi, r.g1)
    span = yhi - ylo
    ylim = (ylo - span * 0.14, yhi + span * 0.14)
    ax.set_ylim(*ylim)
    step = ylim[1] - ylim[0]
    right = last + len(d) * 0.62
    ax.set_xlim(-2, right)
    # ネック
    xa = max(nk - first - 3, 0)
    ax.hlines(r.neck, xa, last + 2, color=BLACK, lw=4, zorder=5)
    ax.text(xa, r.neck + step * 0.012 * (1 if long else -1), "ネック", fontsize=16, zorder=8,
            va="bottom" if long else "top", bbox=dict(fc="white", ec="none", pad=1, alpha=0.85))
    # 押しの底 / 戻りの上
    x = lo_i - first
    ax.plot([x], [low], "o", ms=17, color=BLUE, mec="white", mew=2, zorder=9)
    ax.text(min(max(x, len(d) * 0.1), last * 0.9), low - step * 0.035 * (1 if long else -1), bottom, color=BLUE,
            fontsize=17, ha="center", va="top" if long else "bottom", zorder=9,
            bbox=dict(fc="white", ec=BLUE, lw=1.5, pad=2))
    # 損切り・利確・入る所
    x_from = last - 14
    ax.hlines(r.stop, x_from, right, color=RED, lw=3.5, zorder=6)
    if near:
        ax.hlines(r.g1, x_from, right, color=GREEN, lw=3.5, zorder=6)
    tshow = r.g1 if near else (ylim[1] - step * 0.05 if r.g1 > r.entry else ylim[0] + step * 0.05)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=9)
    ys = spread([r.stop, r.entry, tshow], step * 0.085, ylim[0] + step * 0.05, ylim[1] - step * 0.05)
    xr = right - len(d) * 0.015
    box(ax, xr, ys[0], f"損切り {r.stop:.3f}", RED, ha="right")
    arrow = "" if near else (" ↑上" if r.g1 > r.entry else " ↓下")
    box(ax, xr, ys[2], f"利確 {r.g1:.3f}{arrow}", GREEN, ha="right", fill=not near)
    ax.annotate(f"{word} {r.entry:.3f}", (last + 0.8, r.entry), xytext=(xr, ys[1]), fontsize=19, color="white",
                ha="right", va="center", zorder=10, bbox=dict(fc=BLACK, ec=BLACK, pad=5),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=3))
    dates(ax, d, "%-d日%H:%M")
    save(fig, path)


def notes(r):
    out = []
    if r.kind == "B" and r.below_neck:
        out.append("ネックの内側に戻ったまま入っています")
    if r.x_wall_round:
        out.append("切りのいい値段がすぐ先")
    if r.x_wall_dw:
        out.append("日足・週足の線がすぐ先")
    if r.x_158:
        out.append("158円より上の買い")
    if r.x_spike:
        out.append("急な値動きの直後")
    if r.x_small_body:
        out.append("入る足の勢いが弱い")
    if r.x_no_buildup:
        out.append("抜ける前の溜めがない")
    return out


def main():
    s = pd.read_csv(F.OUT / "scenes.csv", encoding="utf-8-sig").sort_values(["i", "side", "kind"]).reset_index(drop=True)
    # 決まった選び方: 時刻の順に並べて、等間隔に 24 個(手で選ばない)
    idx = [int(j * len(s) / N_DRAW) for j in range(N_DRAW)] if len(s) > N_DRAW else list(range(len(s)))
    d = s.iloc[idx].reset_index(drop=True)
    assert set(d.side) == {"long", "short"} and set(d.time.str[:4]) == set(s.time.str[:4])
    PNG.mkdir(parents=True, exist_ok=True)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.png"):
        old.unlink()
    img = lambda p: "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
    rows, cards = [], []
    for n, r in enumerate(d.itertuples(), 1):
        files = [PNG / f"{n:02d}_{k}.png" for k in ("big", "mid", "entry")]
        big_picture(n, r, files[0])
        middle_picture(n, r, files[1])
        entry_picture(n, r, files[2])
        word = side_words(r)[0]
        when = jst(r.time)
        how = {"A": "抜けてすぐ", "B": "戻ってから"}[r.kind]
        why = notes(r)
        rows.append(dict(number=n, scene_index=idx[n - 1], time_utc=r.time, time_japan=when.strftime("%Y-%m-%d %H:%M"),
                         side=word, entry_type=r.kind, shape=r.shape, entry=r.entry, stop=r.stop, target=r.g1,
                         stop_pips=r.stop_pips, target_over_stop=r.rr1, notes="・".join(why),
                         big_picture="pictures/" + files[0].name, middle_picture="pictures/" + files[1].name,
                         entry_picture="pictures/" + files[2].name))
        note = f'<p class="why">気になる点：{"、".join(why)}</p>' if why else ""
        cards.append(
            f'<section><h3><b>{n}番</b> {when:%Y年%-m月%-d日 %H:%M} <span>{word}</span></h3>'
            f'<p>入り方は「{how}」。損切りまで {r.stop_pips:.0f}pips、利確まではその {r.rr1:.1f}倍。</p>{note}'
            + "".join(f'<img alt="{n}番 {a}" src="{img(p)}">'
                      for a, p in zip(("大きく見た図", "中くらいの図", "入る所"), files))
            + "</section>")
    pd.DataFrame(rows).to_csv(F.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    na, nb = int((s.kind == "A").sum()), int((s.kind == "B").sum())
    years = "".join(f"<td>{int((s.time.str[:4] == str(y)).sum())}</td>" for y in range(2022, 2026))
    html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>入る所の作り直し(8回目)</title><style>
body{{margin:0 auto;max-width:720px;padding:10px;font-family:sans-serif;font-size:17px;line-height:1.6;background:#f2f2f2;color:#111}}
.tag{{background:#111;color:#fff;padding:8px 10px;font-weight:bold;text-align:center}}
section{{background:#fff;margin:16px 0;padding:8px;border-radius:8px}}
img{{width:100%;height:auto;display:block;margin:8px 0;border:1px solid #ddd}}
h1{{font-size:23px}}h2{{font-size:20px}}h3{{font-size:19px;margin:4px}}h3 span{{background:#111;color:#fff;padding:0 10px}}
p{{margin:6px 4px}}.why{{color:#b00000}}
table{{border-collapse:collapse;width:100%;background:#fff}}td,th{{border:1px solid #999;padding:4px;text-align:center}}
</style></head><body>
<div class="tag">観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>
<h1>場面は {len(s)}個でした(3年半。月に約{len(s) / 42:.1f}個)</h1>
<p>ドル円。抜けてすぐ {na}個、戻ってから {nb}個。買い {int((s.side == "long").sum())}個、売り {int((s.side == "short").sum())}個。</p>
<table><tr><th>2022</th><th>2023</th><th>2024</th><th>2025(6月まで)</th></tr><tr>{years}</tr></table>
<h2>探し方</h2>
<p>1. 4時間足の大きい波を見る(日足が逆なら見ない)。<br>
2. 波の4割〜8割弱まで戻る(黄色の帯。濃い所は半分〜6割)。<br>
3. 15分足で向きが変わる(黒い線＝ネックを抜ける)。<br>
4. 抜けてすぐ入る。または、戻ってから入る。<br>
損切りは押しの底(戻りの上)の少し外。利確は大きい波の端。利確が損切りの2倍より近い時は入りません。</p>
<p>下は {len(d)}個。時刻の順に等間隔で取りました(良い物を選んでいません)。時刻は日本時間。絵は入ると決めた時までです。</p>
<p>赤い字は、気になる点です(資料にあるのに<b>まだ入れていない決まり</b>に当たる、など)。</p>
<p class="why">「戻ってから」の{nb}個のうち{int(((s.kind == "B") & s.below_neck).sum())}個は、戻りがネックを越えてしまった所で入っています。ここは作りがおかしい可能性があります。</p>
{''.join(cards)}
</body></html>
"""
    PAGE.write_text(html, encoding="utf-8")
    print(pd.DataFrame(rows)[["number", "time_japan", "side", "entry_type", "shape", "target_over_stop", "notes"]].to_string(index=False))
    print(len(s), len(d), "page MB", PAGE.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
