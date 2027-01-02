"""小さい波の ○× ページ docs/research/round45/index.html。round43 の owner_page.py の作りを写した(読み込まない)。
絵は判断の足までの1分足だけで作る。勝ち負け、利確や損切りに届いたかは計算しない。  python owner_page45.py"""
import base64
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

from pick45 import pick

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parents[1]
OUT = ROOT / "round45"
PICS = OUT / "pics"
PAGE = REPO / "docs/research/round45/index.html"
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, BLACK, PURPLE = "#1457c8", "#d40000", "#0a7a26", "#111111", "#8e24aa"
SIZE, DPI = 27, 100
END = pd.Timestamp("2025-07-01")
TFS = ["M1", "M5", "M15", "M30", "H1", "H4"]
FREQ = {"M1": "1min", "M5": "5min", "M15": "15min", "M30": "30min", "H1": "1h", "H4": "4h"}
JA = {"M1": "1分足", "M5": "5分足", "M15": "15分足", "M30": "30分足", "H1": "1時間足", "H4": "4時間足"}
TF = {"1h": "H1", "30m": "M30", "15m": "M15", "5m": "M5", "1m": "M1"}
MOST = 210                                             # 上の絵の波の始まりからの足がこれより多ければ、1つ長い足で描く


def load_m1():
    parts = []
    for y in (2022, 2023, 2024, 2025):
        d = pd.read_csv(REPO / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d = d[["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"]]
        d.columns = ["t", "o", "h", "l", "c"]
        d["t"] = pd.to_datetime(d.t, format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[(d.t >= "2022-01-01") & (d.t < END)])
    return pd.concat(parts).sort_values("t").drop_duplicates("t").reset_index(drop=True)


def bars(m, tf):
    """m(判断より前の1分足だけ)から足を作る。右端はできかけの足。"""
    if tf == "H4":                                     # 研究の4時間足と同じ: ニューヨーク17時で区切る
        key = (m.t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)).dt.floor("4h")
    else:
        key = m.t.dt.floor(FREQ[tf])
    g = m.groupby(key.values, sort=True)
    return pd.DataFrame(dict(t=g.t.first().values if tf == "H4" else g.t.first().index.values, o=g.o.first().values, h=g.h.max().values,
                             l=g.l.min().values, c=g.c.last().values, first=g.t.first().values))


def bar_at(d, when):
    """when(1分足の時刻、または足の始まり)を含む足の番号。"""
    i = int(np.searchsorted(d["first"].values, np.datetime64(when), side="right")) - 1
    return max(i, 0)


def candles(ax, d):
    for s in ax.spines.values():
        s.set_color("#cccccc")
    ax.set_xticks([])
    ax.set_yticks([])
    x = np.arange(len(d))
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values, width=0.72,
           color=np.where(d.c.values >= d.o.values, "#ffffff", "#b4b4b4"), edgecolor="#999999", lw=0.5, zorder=2)


def points_on(ax, xs, ys, n=300):
    pts = ax.transData.transform(np.c_[xs, ys])
    return np.vstack([a + (b - a) * np.linspace(0, 1, n)[:, None] for a, b in zip(pts[:-1], pts[1:])])


def spread(want, gap, lo, hi):
    order = np.argsort(want)
    ys = np.clip(np.array(want, float)[order], lo, hi)
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    ys -= max(0, ys[-1] - hi)
    out = np.empty(len(ys))
    out[order] = ys
    return out


def label(ax, x, y, word, col):
    ax.text(x, y, word, fontsize=SIZE, color="white", ha="left", va="center", zorder=12, bbox=dict(fc=col, ec=col, pad=0.18, boxstyle="square"))


def wave_panel(ax, m, r, checks):
    up = r.side == "long"
    wave_tf = TF[r.ladder.split("->")[0]]
    et = TF[r.ladder.split("->")[1]]
    ts, te = pd.Timestamp(r.wave_start_time), pd.Timestamp(r.wave_end_time)
    E = bars(m, et)
    a, b = E.t.values.searchsorted(np.datetime64(ts)), E.t.values.searchsorted(np.datetime64(te))
    assert E.t.iat[a] == ts and E.t.iat[b] == te, "波の時刻の足が無い"
    checks["波の始まりが1分足と合う"] = abs((E.l if up else E.h).iat[a] - r.wave_start) < 0.0011
    checks["波の端が1分足と合う"] = abs((E.h if up else E.l).iat[b] - r.wave_end) < 0.0011
    checks["利確=波の端"] = abs(r.target - r.wave_end) < 0.0011
    checks["端が始まりより後の一番端"] = abs((E.h.iloc[a:].max() if up else E.l.iloc[a:].min()) - r.wave_end) < 0.0011
    for tf in TFS[TFS.index(wave_tf):]:
        d = bars(m, tf)
        x0, x1 = bar_at(d, ts), bar_at(d, te)
        if len(d) - x0 <= MOST:
            break
    first = max(0, x0 - max(6, (len(d) - x0) // 10))
    d = d.iloc[first:].reset_index(drop=True)
    x0, x1, last = x0 - first, x1 - first, len(d) - 1
    assert abs((d.l if up else d.h).iat[x0] - r.wave_start) < 0.0011 and abs((d.h if up else d.l).iat[x1] - r.wave_end) < 0.0011, "上の絵の波の点が足と合わない"
    candles(ax, d)
    lo, hi = min(d.l.min(), r.wave_start, r.target), max(d.h.max(), r.wave_start, r.target)
    ax.set_ylim(lo - (hi - lo) * 0.09, hi + (hi - lo) * 0.09)
    ax.set_xlim(-len(d) * 0.04, last + len(d) * 0.34)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=7, zorder=5, solid_capstyle="round", alpha=0.9)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=BLUE, ms=14, mec="white", mew=2, zorder=6)
    x_text = last + len(d) * 0.09
    ax.plot([x1, x_text], [r.target, r.target], color=GREEN, lw=4, zorder=4, solid_capstyle="butt")
    ax.plot([last], [r.entry], "o", ms=30, mfc="none", mec=BLACK, mew=2.5, zorder=8)
    label(ax, x_text, r.target, "利確", GREEN)
    return d, points_on(ax, [x0, x1], [r.wave_start, r.wave_end]), [r.target], wave_tf, tf


def shape_panel(ax, m, r, checks):
    up = r.side == "long"
    et = TF[r.ladder.split("->")[1]]
    E = bars(m, et)
    n_all = len(E)

    def idx(t):
        i = int(E.t.values.searchsorted(np.datetime64(pd.Timestamp(t))))
        assert i < n_all and E.t.iat[i] == pd.Timestamp(t), ("形の点の足が無い", t)
        return i

    pts = [(idx(t), float(p)) for t, p in json.loads(r.pattern_points)]
    low = lambda i, p: abs(E.l.iat[i] - p) < 0.0011
    high = lambda i, p: abs(E.h.iat[i] - p) < 0.0011
    near = low if up else high                       # 買いの形の「谷」
    far = high if up else low                        # 買いの形の「山」
    s = 1 if up else -1
    brk_t = pd.Timestamp(r.break_bar_time) - pd.Timedelta(FREQ[et])     # break_bar_time は足が閉じた時刻
    brk = idx(brk_t)
    stop_at = idx(r.stop_point_time)
    last_all = n_all - 1
    checks["入る値段=判断の足の終値"] = abs(E.c.iat[last_all] - r.entry) < 0.0011
    checks["判断の足が終わっている"] = E.t.iat[last_all] + pd.Timedelta(FREQ[et]) == pd.Timestamp(r.decision_utc)
    checks["損切りは基準の足の外"] = bool((r.stop < E.l.iat[stop_at]) if up else (r.stop > E.h.iat[stop_at]))
    checks["損切りと利確の距離"] = abs(abs(r.entry - r.stop) * 100 - r.stop_pips) < 0.06 and abs(abs(r.target - r.entry) * 100 - r.target_pips) < 0.06
    first = max(0, min(min(i for i, _ in pts) - 8, stop_at - 8, brk - 8, last_all - 45))
    d = E.iloc[first:].reset_index(drop=True)
    last, b = len(d) - 1, brk - first
    P = [(i - first, p) for i, p in pts]
    if r.form == "HS":
        kinds = [near, far, near, far, near]
        checks["形の点が1分足と合う"] = len(pts) == 5 and all(f(i, p) for f, (i, p) in zip(kinds, pts))
        checks["頭が両肩より外"] = bool(s * pts[2][1] < min(s * pts[0][1], s * pts[4][1]))
        checks["首の点が肩より内"] = bool(min(s * pts[1][1], s * pts[3][1]) > max(s * pts[0][1], s * pts[4][1]))
        n1, n2 = P[1], P[3]
        neck = lambda x: n1[1] + (n2[1] - n1[1]) * (x - n1[0]) / (n2[0] - n1[0])
        line = P
        dots = [P[0], P[2], P[4]]
        neck_from = max(0, P[0][0] - 3)
    elif r.form == "SH":
        checks["形の点が1分足と合う"] = len(pts) == 4 and all(far(i, p) for i, p in pts[:2]) and all(near(i, p) for i, p in pts[2:])
        u0, u1, c1, c2 = P
        neck = lambda x: u0[1] + (u1[1] - u0[1]) * (x - u0[0]) / (u1[0] - u0[0])
        other = lambda x: c1[1] + (c2[1] - c1[1]) * (x - c1[0]) / (c2[0] - c1[0])
        line = None
        dots = P
        neck_from = u0[0]
    else:
        level = float(r.neck1)
        peak = [p for p in P if abs(p[0] - idx(r.neck1_time) + first) == 0 and abs(p[1] - level) < 0.0011]
        assert len(peak) == 1, "首の点が形の点に無い"
        lows = [p for p in P if p != peak[0]]
        checks["形の点が1分足と合う"] = far(peak[0][0] + first, level) and all(near(i + first, p) for i, p in lows)
        if r.form == "C3":
            A, low3 = min(P, key=lambda p: p[0]), max(P, key=lambda p: p[0])
            checks["後の谷が前の谷より内"] = bool(s * low3[1] > s * A[1])
        neck = lambda x: level
        seq = sorted(P)
        line = [seq[0]]
        for u, v in zip(seq[:-1], seq[1:]):                       # 谷が続く所は、間の山も角にする(線が足から離れないように)
            if u != peak[0] and v != peak[0] and v[0] - u[0] > 1:
                seg = d.h.iloc[u[0] + 1:v[0]] if up else d.l.iloc[u[0] + 1:v[0]]
                j = int(seg.idxmax() if up else seg.idxmin())
                line.append((j, float(d.h.iat[j] if up else d.l.iat[j])))
            line.append(v)
        dots = lows
        neck_from = max(0, peak[0][0] - 3)
    checks["抜けの足の終値が首の線の外"] = bool(s * (d.c.iat[b] - neck(b)) > 0)
    candles(ax, d)
    black = ([neck_from, last], [neck(neck_from), neck(last)])
    lines = [black]
    if line is None:
        end2 = max(b, c1[0], c2[0])
        x0 = min(c1[0], c2[0])
        purple = ([x0, end2], [other(x0), other(end2)])
        ax.plot(*purple, color=PURPLE, lw=4.5, zorder=5)
        ax.plot(*black, color=BLACK, lw=4, zorder=6)
    else:
        xs, ys = [x for x, _ in line], [y for _, y in line]
        tail = max(x for x, _ in line)
        if tail < b < last:
            xs, ys = xs + [b], ys + [float(d.c.iat[b])]
        purple = (xs, ys)
        ax.plot(xs, ys, color=PURPLE, lw=4.5, zorder=5, solid_capstyle="round", solid_joinstyle="round")
        ax.plot(*black, color=BLACK, lw=3.5, zorder=7)
    lines.append(purple)
    ax.plot([x for x, _ in dots], [y for _, y in dots], "o", color=PURPLE, ms=13, mec="white", mew=2, zorder=8)
    ys_all = [v for _, yy in lines for v in yy] + [r.stop, r.entry]
    lo, hi = min(d.l.min(), *ys_all), max(d.h.max(), *ys_all)
    ax.set_ylim(lo - (hi - lo) * 0.12, hi + (hi - lo) * 0.12)
    n = len(d)
    ax.set_xlim(-n * 0.03, last + n * 0.44)
    x_line, x_text, unit = last + n * 0.07, last + n * 0.14, np.ptp(ax.get_ylim())
    ax.plot([stop_at - first, x_line], [r.stop, r.stop], color=RED, lw=3.5, zorder=5, solid_capstyle="butt")
    ax.plot([last - n * 0.04, x_line], [r.entry, r.entry], color=BLACK, lw=3.5, zorder=6, solid_capstyle="butt")
    ax.plot([last], [r.entry], "o", color=BLACK, ms=15, mec="white", mew=2, zorder=9)
    ylim = ax.get_ylim()
    ys = spread([r.entry, r.stop], unit * 0.15, ylim[0] + unit * 0.08, ylim[1] - unit * 0.08)
    for v, y, word, col in zip((r.entry, r.stop), ys, ("入る", "損切り"), (BLACK, RED)):
        ax.plot([x_line, x_text], [v, y], color=col, lw=2.5, zorder=6, gid="label")
        label(ax, x_text, y, word, col)
    keep = np.vstack([points_on(ax, *ln) for ln in lines])
    return d, keep, [r.entry, r.stop], et, len(d)


def extent(fig, t):
    rr = fig.canvas.get_renderer()
    t.draw(rr)
    return (t.get_bbox_patch() or t).get_window_extent(rr)


def finish(fig, axes, path, when, m1):
    """round43 の charts.finish の写し: 字の重なり・はみ出し、判断より後の足、足が1分足と合うか。"""
    fig.canvas.draw()
    texts = [t for ax, *_ in axes for t in ax.texts]
    boxes = [extent(fig, t) for t in texts]
    for i, a in enumerate(boxes):
        assert a.x0 >= 0 and a.y0 >= 0 and a.x1 <= fig.bbox.x1 and a.y1 <= fig.bbox.y1, ("はみ出し", path.name)
        for j in range(i + 1, len(boxes)):
            assert not a.overlaps(boxes[j]), ("字の重なり", path.name, texts[i].get_text(), texts[j].get_text())
    T = m1.t.values
    cut = int(np.searchsorted(T, np.datetime64(when)))
    drawn = 0
    for ax, d, keep, levels in axes:
        for t, a in zip(texts, boxes):
            if t.axes is ax:
                assert not ((keep[:, 0] > a.x0) & (keep[:, 0] < a.x1) & (keep[:, 1] > a.y0) & (keep[:, 1] < a.y1)).any(), ("字が線にかかる", path.name, t.get_text())
        last = len(d) - 1
        for ln in ax.lines:
            x, y = np.asarray(ln.get_xdata(), float), np.asarray(ln.get_ydata(), float)
            if ln.get_gid() != "label" and len(x) and x.max() > last + 1e-9:
                assert np.ptp(y) < 1e-9 and any(abs(y[0] - v) < 1e-9 for v in levels), ("判断の足より右に線", path.name)
        seg, body = ax.collections[0].get_segments(), list(ax.containers[0])
        a = np.searchsorted(T[:cut], d["first"].values)
        assert len(seg) == len(body) == len(d) and (np.diff(a) > 0).all() and a[-1] < cut, path
        assert np.allclose(np.maximum.reduceat(m1.h.values[:cut], a), [s[1][1] for s in seg]), path
        assert np.allclose(np.minimum.reduceat(m1.l.values[:cut], a), [s[0][1] for s in seg]), path
        o, c = m1.o.values[a], m1.c.values[np.r_[a[1:], cut] - 1]
        assert np.allclose([p.get_y() for p in body], np.minimum(o, c)), path
        drawn += len(d)
    fig.savefig(path, format="png")
    plt.close(fig)
    return dict(candles=drawn, last_minute_utc=str(pd.Timestamp(T[cut - 1])), later_bar=bool(T[cut - 1] >= np.datetime64(when)), labels=len(texts), label_overlaps=0)


def picture(m1, r, path):
    m = m1.iloc[:int(np.searchsorted(m1.t.values, np.datetime64(r.decision_utc)))]     # 判断より前の1分足だけ
    m = m.iloc[-200000:].reset_index(drop=True)
    checks = {}
    fig = plt.figure(figsize=(7.2, 10.0), dpi=DPI)
    top, low = fig.add_axes([0.015, 0.565, 0.97, 0.425]), fig.add_axes([0.015, 0.008, 0.97, 0.54])
    d1, keep1, lv1, wave_tf, used = wave_panel(top, m, r, checks)
    d2, keep2, lv2, et, nlow = shape_panel(low, m, r, checks)
    log = finish(fig, [(top, d1, keep1, lv1), (low, d2, keep2, lv2)], path, pd.Timestamp(r.decision_utc), m1)
    log.update(no=r.no, 波の足=JA[wave_tf], 上の絵の足=JA[used], 下の絵の足=JA[et], 下の絵の本数=nlow, 上の絵の本数=len(d1), **{k: bool(v) for k, v in checks.items()})
    return log


HEAD = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小さい波 ○×で確かめる</title><link rel="icon" href="data:,"><style>
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;font-size:18px;line-height:1.6;color:#1c1c1c;background:#f4f2ee}
main{max-width:620px;margin:0 auto;padding:10px}
.top{background:#1c1c1c;color:#fff;font-weight:700;font-size:15px;padding:10px 6px;border-radius:8px;margin:0 0 12px;text-align:center}
p{margin:0 0 10px}
.key{list-style:none;margin:0 0 16px;padding:10px 12px;background:#fff;border-radius:10px;font-size:16px}
.key b{display:inline-block;width:26px;height:8px;margin-right:8px;vertical-align:middle;border-radius:4px}
.card{background:#fff;border-radius:10px;padding:8px;margin:0 0 22px;box-shadow:0 1px 3px rgba(0,0,0,.15)}
h2{font-size:21px;margin:0}
.card p{margin:0 0 4px;font-size:17px}
.card img{display:block;width:100%;height:auto;border:1px solid #ddd}
.card p.note{font-size:15px;margin:6px 0 0}
.card p.dist{font-weight:700;margin:6px 0 0;font-size:16px}
.btns{display:flex;gap:10px;margin-top:8px}
.btns button{flex:1 1 0;min-width:0;min-height:76px;font:inherit;font-size:16px;font-weight:700;border-radius:10px;border:3px solid #8a8a8a;background:#fff;color:#1c1c1c;padding:4px;cursor:pointer;line-height:1.3}
.btns span{display:block;font-size:30px}
.btns button.yes[aria-pressed=true]{background:#17663a;border-color:#17663a;color:#fff}
.btns button.no[aria-pressed=true]{background:#b3261e;border-color:#b3261e;color:#fff}
#copy{width:100%;min-height:68px;font:inherit;font-size:22px;font-weight:700;border:0;border-radius:10px;background:#1b5ec0;color:#fff;cursor:pointer}
#out{display:block;width:100%;min-height:110px;font:inherit;font-size:16px;padding:10px;border:1px solid #9a9a9a;border-radius:8px;margin-top:10px}
#msg{font-weight:700;color:#17663a;min-height:1.6em}
</style></head><body><main>
<p class="top">観測専用 / READY通知不可 / 売買未使用</p>
<p>成績(勝ったか負けたか)は、まだ計算していません。</p>
<p><strong>絵を見て、ここで入ってよければ ○、違えば × を押し、一番下のボタンでコピーして、チャットに貼ってください。</strong></p>
<p>小さい波の入り方は、全部で333件あります。足の組み合わせ5つから4枚ずつ、くじ引きで20枚を引きました。良いものを選んだのではありません。順番もばらばらです。</p>
<ul class="key">
<li>ドル円。絵は、入ると決めた時までしか描いていません。</li>
<li><b style="background:#1457c8"></b>青い太い線 = 波(丸が始まりと終わり)</li>
<li><b style="background:#8e24aa"></b>紫の線 = 入る前にできた形</li>
<li><b style="background:#111"></b>黒い線 = その形の首の線(ここを抜けたら形ができた)</li>
<li>下の絵は、上の絵の黒い丸の所を大きくしたものです。</li>
</ul>
"""

TAIL = """<button type="button" id="copy">答えをコピー</button>
<p id="msg" role="status"></p>
<textarea id="out" readonly aria-label="答え"></textarea>
</main>
<script>
(function(){
var N=%d,a={};
function text(){var t=[];for(var i=1;i<=N;i++)t.push(i+(a[i]==='o'?'\\u25cb':a[i]==='x'?'\\u00d7':'-'));return '\\u5c0f\\u3055\\u3044\\u6ce2: '+t.join(' ');}
var out=document.getElementById('out'),msg=document.getElementById('msg');
function paint(){
  document.querySelectorAll('button[data-k]').forEach(function(b){b.setAttribute('aria-pressed',a[b.dataset.k]===b.dataset.v?'true':'false');});
  out.value=text();
}
document.querySelectorAll('button[data-k]').forEach(function(b){b.addEventListener('click',function(){
  var k=b.dataset.k;if(a[k]===b.dataset.v)delete a[k];else a[k]=b.dataset.v;msg.textContent='';paint();});});
document.getElementById('copy').addEventListener('click',function(){
  var t=text();
  function ok(){msg.textContent='\\u30b3\\u30d4\\u30fc\\u3057\\u307e\\u3057\\u305f\\u3002\\u30c1\\u30e3\\u30c3\\u30c8\\u306b\\u8cbc\\u3063\\u3066\\u304f\\u3060\\u3055\\u3044\\u3002';}
  function manual(){out.focus();out.select();var done=false;try{done=document.execCommand('copy');}catch(e){}
    if(done)ok();else msg.textContent='\\u4e0b\\u306e\\u6587\\u5b57\\u3092\\u9577\\u62bc\\u3057\\u3057\\u3066\\u30b3\\u30d4\\u30fc\\u3057\\u3066\\u304f\\u3060\\u3055\\u3044\\u3002';}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(ok,manual);}else manual();
});
paint();
})();
</script></body></html>
"""


def card(r, png, log):
    jst = pd.Timestamp(r.decision_utc) + pd.Timedelta(hours=9)
    side = "買い" if r.side == "long" else "売り"
    wave, entry = (JA[TF[x]] for x in r.ladder.split("->"))
    note = f'<p class="note">上の絵は、波が長いので{log["上の絵の足"]}で描いています。</p>' if log["上の絵の足"] != log["波の足"] else ""
    src = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
    return (f'<section class="card"><h2>{r.no}番　{side}</h2><p>{jst.year}年{jst.month}月{jst.day}日 {jst.hour}時{jst.minute:02d}分(日本時間)</p>'
            f'<p>{wave}で波を見て、{entry}で入る</p><img src="{src}" width="720" height="1000" alt="{r.no}番の絵">{note}'
            f'<p class="dist">損切りまで {r.stop_pips:.1f}pips ／ 利確まで {r.target_pips:.1f}pips</p><div class="btns">'
            f'<button type="button" class="yes" data-k="{r.no}" data-v="o"><span>○</span>ここで入ってよい</button>'
            f'<button type="button" class="no" data-k="{r.no}" data-v="x"><span>×</span>ここは違う</button></div></section>\n')


def main():
    _, d = pick()
    m1 = load_m1()
    assert m1.t.max() < END
    PICS.mkdir(parents=True, exist_ok=True)
    logs, body = [], []
    for r in d.itertuples():
        path = PICS / f"{r.no:02d}.png"
        try:
            log = picture(m1, r, path)
        except AssertionError as e:                    # 描けないものは差し替えず、そう出す
            plt.close("all")
            print("描けない", r.no, e)
            logs.append(dict(no=r.no, error=str(e)))
            body.append(f'<section class="card"><h2>{r.no}番</h2><p>この絵は描けませんでした。</p></section>\n')
            continue
        logs.append(log)
        body.append(card(r, path, log))
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    PAGE.write_text(HEAD + "".join(body) + TAIL % len(d), encoding="utf-8")
    out = pd.DataFrame(logs)
    out.to_csv(OUT / "check_pictures.csv", index=False, encoding="utf-8-sig")
    d.to_csv(OUT / "picks.csv", index=False, encoding="utf-8-sig")
    print(out.drop(columns=["last_minute_utc"]).T.to_string())
    print("ページ", round(PAGE.stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
