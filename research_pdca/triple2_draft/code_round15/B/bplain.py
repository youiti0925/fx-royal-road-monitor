"""案Bの絵とページ。ろうそく・帯・大きい図・「判断より後の足が無いか」の確かめは code_round14/plain.py をそのまま使う。
使い方: python brun.py report してから python bplain.py。成績は計算しない。"""
import base64
import importlib.util
import sys

sys.dont_write_bytecode = True
import bfind as B          # キャッシュの場所を先に決める
import numpy as np
import pandas as pd

F = B.F
_spec = importlib.util.spec_from_file_location("plain14", B.ROOT / "code_round14/plain.py")   # round7 にも plain.py があるので場所で指す
P14 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P14)
BARS = P14.BARS
PNG = B.OUT / "B_pictures"
PAGE = B.ROOT.parent.parent / "docs/research/round15/index_B.html"
TITLE = {"L0": "4時間足の組", "L1": "1時間足の組", "L3": "15分足の組"}
N_DRAW = 20
BLACK, BLUE, RED, GREEN, ORANGE = P14.BLACK, P14.BLUE, P14.RED, P14.GREEN, "#e07000"


def tag(ax, x, y, text, color, dx, dy, fs=14):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=fs, color=color, ha="center", va="center",
                zorder=11, bbox=dict(fc="white", ec=color, lw=2, pad=3), arrowprops=dict(arrowstyle="->", color=color, lw=2, shrinkA=0, shrinkB=7))


def inside(ax, x, dx):
    """字が左右の端からはみ出さない向きにする。"""
    lo, hi = ax.get_xlim()
    f = (x - lo) / (hi - lo)
    return abs(dx) if f < 0.2 else -abs(dx) if f > 0.8 else dx


def middle_picture(head, ladder, r, path):
    _, entry, _, mid = F.LADDERS[ladder]
    d = P14.upto(r, entry, mid)[0]
    full = BARS[mid]

    def where(i):
        w = np.nonzero(d.t.values == full.t.values[int(i)])[0]
        assert len(w) == 1 and full.end.values[int(i)] <= np.datetime64(r.time), head
        return int(w[0])

    hh, hl, k1 = where(r.turn_high_mid), where(r.turn_hl_mid), where(r.turn_close_mid)
    long = r.side == "long"
    sg = 1 if long else -1
    low_t = BARS[entry].t.values[int(r.low_i)]
    ex = int(np.searchsorted(d.t.values, low_t, side="right")) - 1
    first = max(0, min(len(d) - 90, hh - 12, ex - 30))
    d = d.iloc[first:].reset_index(drop=True)
    hh, hl, k1, ex = hh - first, hl - first, k1 - first, ex - first
    last = len(d) - 1
    base, other = (d.l, d.h) if long else (d.h, d.l)
    assert 0 <= hh < ex < hl < k1 <= last, (head, hh, ex, hl, k1, last)
    assert abs(other.iloc[hh] - r.turn_level) < 0.002 and abs(base.iloc[hl] - r.turn_hl) < 0.002 and abs(base.iloc[ex] - r.low) < 0.002, head
    fig, ax = P14.frame(f"{head}　② 向きが変わる({P14.NAME[mid]})")
    P14.candles(ax, d)
    blo, bhi = P14.band(ax, r)
    ylo, yhi = min(d.l.min(), r.entry), max(d.h.max(), r.entry)
    pad = (yhi - ylo) * 0.16
    ylim = (ylo - pad, yhi + pad)
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, last + max(26, len(d) * 0.22))
    P14.marks(ax, r, last, ylim, blo, bhi)
    ax.hlines(r.turn_level, hh, last + 1, color=BLACK, lw=2.5, zorder=5)
    tag(ax, hh, r.turn_level, "この高値" if long else "この安値", BLACK, inside(ax, hh, -20), sg * 34)
    ax.plot([ex], [base.iloc[ex]], "o", ms=11, color=BLUE, mec="white", mew=2, zorder=9)
    tag(ax, ex, base.iloc[ex], "一番安い所" if long else "一番高い所", BLUE, inside(ax, ex, -48), -sg * 30)
    ax.plot([hl], [r.turn_hl], "o", ms=12, color="#ff8c00", mec="black", mew=1.5, zorder=10)
    tag(ax, hl, r.turn_hl, "安値が上がった" if long else "高値が下がった", ORANGE, inside(ax, hl, 125 if hl - ex < 0.2 * len(d) else 55), -sg * 58)
    close = d.c.iloc[k1]
    ax.plot([k1], [close], "D", ms=10, color="#7a1fa2", mec="white", mew=1.5, zorder=10)
    tag(ax, k1, close, "向きが変わった" if long else "向きが変わった", "#7a1fa2", inside(ax, k1, -40), sg * 70)
    P14.dates(ax, d, P14.FMT[mid])
    P14.save(fig, path)


def free_spot(d, last, right, ylim, ppp, r, sg, ys):
    """「ここで買い」の字(約110x46ポイント)が、ろうそくと利確・損切りの字に一番重ならない場所を選ぶ。"""
    ppx = 6 * 0.96 * 72 / (right + 2)
    cx = (np.arange(len(d)) + 2) * ppx
    lo, hi = (d.l.values - ylim[0]) * ppp, (d.h.values - ylim[0]) * ppp
    ex, ey = (last + 2) * ppx, (r.entry - ylim[0]) * ppp
    best = None
    for dx in (-85, -130, -185, -245, 55):
        for dy in (48, 80, 120, 170, -48, -80, -120, -170):
            x, y = ex + dx, ey + sg * dy
            if not (60 < x < 355 and 28 < y < P14.AXH - 28):
                continue
            bad = int(((np.abs(cx - x) < 62) & (hi > y - 30) & (lo < y + 30)).sum()) * 10
            bad += 500 * sum(x + 60 > 270 and abs(y - (v - ylim[0]) * ppp) < 40 for v in ys)     # 右の利確・損切りの字
            bad += 200 * (x + 60 > ex and abs(y - (r.neck - ylim[0]) * ppp) < 34)                # 「小さい線」の字
            bad += 500 * (abs(x - (int(r.dip_at) + 2) * ppx) < 115 and abs(y - ((r.dip - ylim[0]) * ppp - sg * 15)) < 48)   # 「小さな戻り」の字
            score = bad + (abs(dx) + abs(dy)) * 0.05
            if best is None or score < best[0]:
                best = (score, dx, sg * dy)
    return (best[1], best[2]) if best else (-105, sg * 48)


def entry_picture(head, ladder, r, path):
    entry = F.LADDERS[ladder][1]
    base = BARS[entry]
    t = int(r.i)
    assert str(pd.Timestamp(base.end.iloc[t])) == r.time and abs(base.c.iloc[t] - r.entry) < 0.002
    lo_i, hb, di, nb = int(r.low_i), int(r.high_i), int(r.dip_i), int(r.neck_i)
    assert lo_i <= hb < di <= t - 3 and hb < nb <= t - 3, head
    first = max(0, min(t - 60, hb - 24, di - 36))          # 小さな戻りが大きく見える幅。端が外なら②で見る
    d = base.iloc[first:t + 1].reset_index(drop=True)          # 判断の足まで
    last = len(d) - 1
    long = r.side == "long"
    sg = 1 if long else -1
    ext, oth = (base.l, base.h) if long else (base.h, base.l)
    assert abs(ext.iloc[lo_i] - r.low) < 0.002 and abs(ext.iloc[di] - r.dip) < 0.002 and abs(oth.iloc[nb] - r.neck) < 0.002, head
    fig, ax = P14.frame(f"{head}　③ 入る所({P14.NAME[entry]})")
    P14.candles(ax, d)
    blo, bhi = P14.band(ax, r)
    ylo, yhi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = yhi - ylo
    near = ylo - span * 0.6 <= r.target <= yhi + span * 0.6
    if near:
        ylo, yhi = min(ylo, r.target), max(yhi, r.target)
    span = yhi - ylo
    ylim = (ylo - span * (0.20 if long else 0.26), yhi + span * (0.26 if long else 0.20))
    ax.set_ylim(*ylim)
    step = ylim[1] - ylim[0]
    ppp = P14.AXH / step
    right = last + max(len(d), 80) * 0.55
    ax.set_xlim(-2, right)
    y0, y1 = max(blo, ylim[0]), min(bhi, ylim[1])
    if y1 > y0:
        P14.box(ax, len(d) * (0.01 if lo_i - first < 0 or lo_i - first > len(d) * 0.3 else 0.42), y1 - 13 / ppp if y1 - y0 > 30 / ppp else (y0 + y1) / 2, "帯", "#8a6500", 17)
    ax.hlines(r.neck, nb - first, last + 2, color=BLACK, lw=3.5, zorder=5)
    ax.plot([nb - first], [r.neck], "o", color=BLACK, ms=9, mec="white", mew=1.5, zorder=8)
    ax.text(last + len(d) * 0.03, r.neck, "小さい線", fontsize=16, zorder=8, ha="left", va="center", bbox=dict(fc="white", ec="none", pad=1, alpha=0.85))
    for i, y, color, text in ((lo_i, r.low, BLUE, "一番安い所" if long else "一番高い所"), (di, r.dip, ORANGE, "小さな戻り")):
        x = i - first
        if x < 0:
            continue
        ax.plot([x], [y], "o", ms=12, color=color, mec="white", mew=2, zorder=9)
        ax.text(min(max(x, len(d) * 0.16), last * 0.9), y - 15 / ppp * sg, text, color=color, fontsize=16, ha="center",
                va="top" if long else "bottom", zorder=9, bbox=dict(fc="white", ec=color, lw=1.5, pad=2))
    x_from = di - first
    ax.hlines(r.stop, x_from, right, color=RED, lw=3, zorder=6)
    if near:
        ax.hlines(r.target, x_from, right, color=GREEN, lw=3.5, zorder=6)
    tshow = r.target if near else (ylim[1] if r.target > r.entry else ylim[0])
    edge = step * 0.045
    ys = P14.spread(np.clip([r.stop, tshow], ylim[0] + edge, ylim[1] - edge), step * 0.09, ylim[0] + edge, ylim[1] - edge)
    xr = right - len(d) * 0.015
    P14.box(ax, xr, ys[0], f"損切り {r.stop:.3f}", RED, ha="right", fs=17)
    arrow = "" if near else (" ↑上" if r.target > r.entry else " ↓下")
    P14.box(ax, xr, ys[1], f"利確 {r.target:.3f}{arrow}", GREEN, ha="right", fill=not near, fs=17)
    dx, dy = free_spot(d, last, right, ylim, ppp, r._replace(dip_at=di - first), sg, ys)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=10)
    ax.annotate(f"ここで{'買い' if long else '売り'}\n{r.entry:.3f}", (last, r.entry), xytext=(dx, dy), textcoords="offset points",
                fontsize=17, color="white", ha="center", va="center", zorder=11, bbox=dict(fc=BLACK, ec=BLACK, pad=4),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=2.2, shrinkA=0, shrinkB=5))
    P14.dates(ax, d, P14.FMT[entry])
    P14.save(fig, path)


def main():
    PNG.mkdir(parents=True, exist_ok=True)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.webp"):
        old.unlink()
    c = pd.read_csv(B.OUT / "B_counts.csv", encoding="utf-8-sig")
    img = lambda p: "data:image/webp;base64," + base64.b64encode(p.read_bytes()).decode()
    rows, secs = [], []
    for ladder, label in TITLE.items():
        s = pd.read_csv(B.OUT / f"B_scenes_{ladder}.csv", encoding="utf-8-sig")
        total = len(s)
        picked = list(range(total)) if ladder == "L0" or total <= N_DRAW else [int((j + .5) * total / N_DRAW) for j in range(N_DRAW)]
        cards = []
        for idx in picked:
            r = next(s.iloc[[idx]].assign(dip_at=0).itertuples())
            n = idx + 1
            word = "買い" if r.side == "long" else "売り"
            head = f"{n}番 {word}"
            files = [PNG / f"{ladder}_{n:03d}_{x}.webp" for x in ("big", "mid", "entry")]
            P14.CHECKS.append(dict(ladder=ladder, number=n, decision_utc=r.time))
            P14.big_picture(head, ladder, r, files[0])
            middle_picture(head, ladder, r, files[1])
            entry_picture(head, ladder, r, files[2])
            when = P14.jst(r.time)
            rows.append(dict(**P14.CHECKS[-1], time_japan=when.strftime("%Y-%m-%d %H:%M"), side=word, entry=r.entry, stop=r.stop,
                             stop_alt=r.stop_alt, target=r.target, stop_pips=r.stop_pips, target_over_stop=r.target_over_stop,
                             hours=r.hours, big_picture="B_pictures/" + files[0].name, middle_picture="B_pictures/" + files[1].name,
                             entry_picture="B_pictures/" + files[2].name))
            alts = ["大きく見た図", "向きが変わる図", "入る所"]
            cards.append(
                f'<section><h3><b>{label} {n}番</b> {when:%Y年%-m月%-d日 %H:%M} <span>{word}</span></h3>'
                f'<p>損切りまで {r.stop_pips:.0f}pips、利確はその {r.target_over_stop:.1f}倍。'
                f'(損切りを一番{"安い" if word == "買い" else "高い"}所の外にすると {r.stop_alt_pips:.0f}pips、{r.target_over_stop_alt:.1f}倍)</p>'
                + "".join(f'<img loading="lazy" alt="{label} {n}番 {a}" src="{img(p)}">' for a, p in zip(alts, files))
                + "<p class=ask>この入りは　○　／　×</p></section>")
        wave, entry, _, mid = F.LADDERS[ladder]
        how = (f"全部の{total}場面です。" if len(picked) == total else
               f"全部で{total}場面。時刻の順に並べて、同じ間隔で取った{len(picked)}場面です(良い物を選んでいません)。")
        secs.append(f'<h2 id="{ladder}">{label}({P14.NAME[wave]}の波 → {P14.NAME[mid]}で向き → {P14.NAME[entry]}で入る)</h2><p>{how}</p>' + "".join(cards))
    pd.DataFrame(rows).to_csv(B.OUT / "B_pictures.csv", index=False, encoding="utf-8-sig")
    g = lambda k, col, v="25-75": c[(c.ladder == k) & (c.variant == v)][col].iloc[0]

    def table(items, v="25-75"):
        out = "<table><tr><th></th>" + "".join(f"<th>{x}</th>" for x in TITLE.values()) + "</tr>"
        for col, label, fmt in items:
            out += f"<tr><th>{label}</th>" + "".join(f"<td>{fmt.format(g(k, col, v))}</td>" for k in TITLE) + "</tr>"
        return out + "</table>"

    funnel = [("waves", "大きい波", "{}"), ("zone", "黄色の帯まで戻った", "{}"), ("turned", "向きが変わった", "{}"),
              ("dipped", "そのあと小さく戻った", "{}"), ("broke", "小さい線を抜けた", "{}"), ("entry", "入る場面(残った物)", "{}")]
    more = [("per_month", "1か月に何回", "{}"), ("y2022", "2022年", "{}"), ("y2023", "2023年", "{}"), ("y2024", "2024年", "{}"),
            ("y2025", "2025年(6月まで)", "{}"), ("buy", "買い", "{}"), ("sell", "売り", "{}"),
            ("median_stop_pips", "損切りの幅(まん中)", "{:.0f}pips"), ("median_target_over_stop", "利確は損切りの何倍(まん中)", "{:.1f}倍"),
            ("median_hours", "一番安い(高い)所から入るまで", "{:.0f}時間")]
    html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>入る所 15回目 案B</title><style>
body{{margin:0 auto;max-width:720px;padding:10px;font-family:sans-serif;font-size:17px;line-height:1.6;background:#f2f2f2;color:#111}}
.tag{{background:#111;color:#fff;padding:8px 10px;font-weight:bold;text-align:center}}
section{{background:#fff;margin:16px 0;padding:8px;border-radius:8px}}
img{{width:100%;height:auto;aspect-ratio:1/1;display:block;margin:8px 0;border:1px solid #ddd}}
h1{{font-size:23px}}h2{{font-size:20px}}h3{{font-size:18px;margin:12px 4px 4px}}h3 span{{background:#111;color:#fff;padding:0 10px}}
p{{margin:6px 4px}}.ask{{font-size:21px;font-weight:bold;text-align:center}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:14px;margin:6px 0}}td,th{{border:1px solid #999;padding:3px;text-align:center}}
th{{background:#eee;font-weight:normal}}
</style></head><body>
<div class="tag">観測専用 / READY通知不可 / 売買未使用 / 勝ち負けは計算していません</div>
<h1>入る所 15回目(案B)</h1>
<p><b>3年半の場面は、4時間足の組 {g('L0','entry')}、1時間足の組 {g('L1','entry')}、15分足の組 {g('L3','entry')}。</b></p>
<p>形は「止まる → 向きが変わる → 小さく戻る → 進む」です(買いの場合。売りは上下が逆)。<br>
1. 大きい波が黄色の帯まで戻る。<br>2. 安値が上がってから、直前の高値を超える(向きが変わる)。<br>
3. そのあと小さく戻る。<br>4. 戻りの中の小さい線を抜けた足で入る。<br>
損切りは小さな戻りの少し下。利確は大きい波の端。利確が損切りの2倍より小さい時は入りません。</p>
{table(funnel)}
{table(more)}
<p>小さな戻りを「上げの4割〜6割」に狭くすると、{g('L0','entry','38-62')}・{g('L1','entry','38-62')}・{g('L3','entry','38-62')} 場面です。<br>
「最初の小さな戻りだけ」にすると、{g('L0','entry','first')}・{g('L1','entry','first')}・{g('L3','entry','first')} 場面です。(4時間・1時間・15分の組の順)</p>
<p><b>気をつける所:</b> 形や数字の多くは AI が決めた仮の物です。上の足の「線」の所かどうかは、調べていないし描いていません。<br>「小さな戻り」が何時間も前の点になる場面や、「小さい線」がごく小さい場面があります。おかしいと思う絵は × にしてください。</p>
<p><b>お願い:番号ごとに ○ か × を教えてください。</b><br><a href="#L0">4時間足の組</a>　／　<a href="#L1">1時間足の組</a>　／　<a href="#L3">15分足の組</a></p>
<h2>絵の見方</h2>
<p>1枚目: 大きい波(青い線)と、黄色の帯。<br>2枚目: 黒い線=超えた高値、青い点=一番安い所、橙の点=上がった安値、紫のひし形=向きが変わった足。<br>
3枚目(小さな戻りの周りを大きく): 青い点=一番安い所(入る範囲の中にある時だけ)、橙の点=小さな戻り、黒い線=小さい線、赤=損切り、緑=利確。<br>
どの絵も、入ると決めた時までしか描いていません。時刻は日本時間です。</p>
{''.join(secs)}
</body></html>
"""
    PAGE.write_text(html, encoding="utf-8")
    print("pictures", len(rows) * 3, "all candles match 1-minute data before decision: OK", "page MB", PAGE.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
