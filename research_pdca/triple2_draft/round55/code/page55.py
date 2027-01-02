"""55回目の ○× ページ docs/research/round55/index.html。round45/owner_page45.py と round43 の owner_page.py の作りを使う。
絵は判断の足まで。勝ち負け、利確や損切りに届いたかは計算しない。下の絵(小さい波)・上の絵(大きい波)に、理由に数えた線だけを足した。
    SW_CACHE=… TRIPLE2_CACHE=… python page55.py <pickle のフォルダ>"""
import base64
import json
import pickle
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[2]
REPO = RESEARCH.parent
sys.path.insert(0, str(RESEARCH / "small_wave/code"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

OUT = HERE.parent
PICS = OUT / "pics"
PAGE = REPO / "docs/research/round55/index.html"
SEED = 20261227
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
ORANGE = "#e07b00"
END = pd.Timestamp("2025-07-01")
BLUE, RED, GREEN, BLACK, PURPLE = "#1457c8", "#d40000", "#0a7a26", "#111111", "#8e24aa"
SIZE, DPI = 27, 100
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


def shape_panel(ax, m, r, checks, counted=()):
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
    span, shown, outside = hi - lo, [], []
    for c in counted:                                    # 理由に数えた線(判断の足まで)
        xs_, ys_ = c["xy"](d)
        if ys_.min() >= lo - 0.8 * span and ys_.max() <= hi + 0.8 * span:
            ax.plot(xs_, ys_, color=ORANGE, lw=3, ls=(0, (2, 1.2)), zorder=4)
            shown.append(c)
            ys_all += [float(ys_.min()), float(ys_.max())]
            lines.append((xs_, ys_))
        else:
            outside.append(c)
    lo, hi = min(d.l.min(), *ys_all), max(d.h.max(), *ys_all)
    checks["_数えた線"], checks["_絵の外"] = shown, outside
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


# ---------------------------------------------------------------- 小さい波
INV = {"H4": "4h", "H1": "1h", "M30": "30m", "M15": "15m", "M5": "5m", "M1": "1m"}


def pick_small(pool):
    """波の端の版の一覧を、押し(向きと底を付けた1分足)ごとに最初の1件にして、種 20261227 で12件。"""
    d = pool.sort_values(["time", "side", "ladder"], kind="stable").drop_duplicates(["side", "bottom"]).reset_index(drop=True)
    got = random.Random(SEED).sample(range(len(d)), 12)
    return d, [d.iloc[i].to_dict() for i in got]


def small_record(no, x, P, bars, ctx):
    """一覧の行 → 絵の描き方(owner_page45)が読む形と、理由に数えた線。"""
    import candidates as C
    import rules
    import values as V
    r = {k: (int(v) if k in ("s", "i", "low_i", "ref_i", "start_i", "end_i", "a1", "low3_i", "s_i", "b_i", "c1_i", "c2_i", "hs_p1", "hs_n1", "hs_n2", "hs_p2", "break_i")
                     and pd.notna(v) else v) for k, v in x.items()}
    D, s, t = P.D[r["s"]], r["s"], r["i"]
    e = bars[P.entry]
    ts = lambda i: str(pd.Timestamp(e.t.iat[i]))
    real = lambda i: float(e.l.iat[i] if s > 0 else e.h.iat[i])
    top = lambda i: float(e.h.iat[i] if s > 0 else e.l.iat[i])
    f = r["form"]
    neck = None
    if f == "HS":
        pts = [(r["hs_p1"], real), (r["hs_n1"], top), (r["low_i"], real), (r["hs_n2"], top), (r["hs_p2"], real)]
    elif f == "SH":
        pts = [(r["s_i"], top), (r["b_i"], top), (r["c1_i"], real), (r["c2_i"], real)]
    else:
        neck = r["a1"]
        if f == "C3":
            pts = [(r["low_i"], real), (neck, top), (r["low3_i"], real)]
        else:
            first = rules.second_bottom(D, r)
            pts = [(neck, top)] + ([(first, real)] if first is not None else []) + [(r["low_i"], real)]
    broke = r["break_i"] if r["etype"] == "戻り" else t - 1
    row = dict(no=no, side=r["side"], form=f, etype=r["etype"], ladder=f"{INV[P.wave]}->{INV[P.entry]}", decision_utc=r["time"],
               wave_start_time=ts(r["start_i"]), wave_end_time=ts(r["end_i"]), wave_start=r["wave_start"], wave_end=r["wave_end"], target=r["goal"],
               pattern_points=json.dumps([[ts(i), g(i)] for i, g in pts]), break_bar_time=str(pd.Timestamp(e.end.iat[broke])),
               stop_point_time=ts(r["ref_i"]), neck1=None if neck is None else top(neck), neck1_time=None if neck is None else ts(neck),
               entry=r["entry"], stop=r["stop"], stop_pips=round(abs(r["entry"] - r["stop"]) * 100, 1), target_pips=round(abs(r["goal"] - r["entry"]) * 100, 1),
               bottom=r["bottom"])
    # 理由に数えた線(rules.counted_lines。絵のためだけで、判断と同じ物)
    T = np.datetime64(pd.Timestamp(r["time"]))
    raw = []
    for tf, kind, z in rules.counted_lines(ctx, D, r, T):
        n = ctx.closed(tf, T)
        m = min(n, V.whole("A54"))
        tt = bars[tf].t.values[n - m:n].astype("datetime64[s]").astype(float)
        if kind == "slant":
            dur = dict(M15=900.0, M30=1800.0, H1=3600.0, H4=14400.0)[tf]        # 最後に閉じた足より後も、同じ傾きでまっすぐ伸ばす
            y = lambda when, z=z, tt=tt, dur=dur: s * (z["ya"] + z["slope"] * (np.where(when > tt[-1], len(tt) - 1 + (when - tt[-1]) / dur,
                                                                                   np.interp(when, tt, np.arange(len(tt)))) - z["a"]))
        else:
            price = s * (z["lo"] if kind == "flip" else z["level"])     # 帯は、入る値段の側を判定する端(rules と同じ)を描く
            y = lambda when, price=price: np.full(len(when), price)
        raw.append(dict(tf=tf, kind=kind, y=y))
    near = 0.3 * D.a[t]
    now = np.array([pd.Timestamp(r["time"]).to_datetime64()]).astype("datetime64[s]").astype(float)
    merged = []
    for c in sorted(raw, key=lambda c: float(c["y"](now)[0])):
        v = float(c["y"](now)[0])
        if merged and c["kind"] != "slant" and merged[-1]["kind"] != "slant" and v - merged[-1]["at"] <= near:
            continue
        merged.append(dict(c, at=v))

    def xy(c):
        def f_(d, c=c):
            if c["kind"] != "slant":
                return np.array([0.0, len(d) - 1]), c["y"](np.zeros(2))
            when = d.t.values.astype("datetime64[s]").astype(float)
            return np.arange(len(d), dtype=float), c["y"](when)
        return f_
    for c in merged:
        c["xy"] = xy(c)
    facts = dict(counted=[f"{c['tf']} {c['kind']}" for c in raw], drawn=[round(c["at"], 3) for c in merged])
    return pd.Series(row), merged, facts


def small_picture(m1, r, counted, path):
    m = m1.iloc[:int(np.searchsorted(m1.t.values, np.datetime64(r.decision_utc)))]     # 判断より前の1分足だけ
    m = m.iloc[-200000:].reset_index(drop=True)
    checks = {}
    fig = plt.figure(figsize=(7.2, 10.0), dpi=DPI)
    top, low = fig.add_axes([0.015, 0.565, 0.97, 0.425]), fig.add_axes([0.015, 0.008, 0.97, 0.54])
    d1, keep1, lv1, wave_tf, used = wave_panel(top, m, r, checks)
    d2, keep2, lv2, et, nlow = shape_panel(low, m, r, checks, counted)
    shown, outside = checks.pop("_数えた線"), checks.pop("_絵の外")
    lv2 = lv2 + [float(c["at"]) for c in shown if c["kind"] != "slant"]
    log = finish(fig, [(top, d1, keep1, lv1), (low, d2, keep2, lv2)], path, pd.Timestamp(r.decision_utc), m1)
    log.update(no=r.no, 波の足=JA[wave_tf], 上の絵の足=JA[used], 下の絵の足=JA[et], 下の絵の本数=nlow, 上の絵の本数=len(d1),
               線を描いた=len(shown), 線が絵の外=len(outside), **{k: bool(v) for k, v in checks.items()})
    return log


# ---------------------------------------------------------------- 大きい波
OWNER_WRONG = 160.209                                # 所有者が M169 で「違う」とした波


def big_lines(judge, r):
    """理由に数えた線(record.one の結果。斜めの線・役目が逆の線・3回以上止まった値段)。(値段, 傾き線なら(始点の時刻, 始点の値段))。"""
    import record as Rc
    x = judge.record(r)
    s = 1 if r.side == "long" else -1
    T = np.datetime64(pd.Timestamp(r.time))
    h4 = judge.book.view(s, "H4", T)
    out = []
    if x["slant_ok"]:
        ln = x["lines"]["support"]["final"]
        out.append(dict(kind="slant", now=s * float(ln["ya"] + ln["slope"] * (len(h4) - 1 - ln["a"])), t0=h4.t.values[ln["a"]], p0=s * float(ln["ya"])))
    for z in x["flips"]:
        out.append(dict(kind="flip", now=s * float(z["lo"])))
    study = h4
    first = max(0, len(h4) - Rc.L.PERIOD)
    hs, ls = Rc.L.swings(study)
    pr = np.r_[study.h.values[hs[hs >= first]], study.l.values[ls[ls >= first]]]
    for nm in x["level_ok"]:
        p = s * (r.neck if nm == "ネック" else r.stop3)
        near = pr[np.abs(pr - p) <= Rc.L.SAME * study.atr.values[-1]]
        out.append(dict(kind="level", now=s * float(np.median(near))))
    return out, float(study.atr.values[-1])


def big_picture(judge, view, r, path, log):
    import charts as BC
    import owner_page as OP
    fig = plt.figure(figsize=(7.2, 10.0), dpi=BC.DPI)
    top, low = fig.add_axes([0.015, 0.565, 0.97, 0.425]), fig.add_axes([0.015, 0.008, 0.97, 0.54])
    d1, keep1, levels1, tf = OP.wave_panel(top, view, judge.book, r)
    d2, keep2, levels2 = OP.shape_panel(low, view, r)
    got, atr = big_lines(judge, r)
    last, drawn, levels1 = len(d1) - 1, [], list(levels1)
    lo, hi = top.get_ylim()
    for c in sorted(got, key=lambda c: c["now"]):
        if c["kind"] != "slant" and any(k != "slant" and abs(c["now"] - v) <= 0.3 * atr for k, v in drawn):
            continue
        if c["kind"] == "slant":
            x0 = max(0, int(np.searchsorted(d1.t.values, c["t0"], side="right")) - 1)
            p0 = c["p0"]
            if np.searchsorted(d1.t.values, c["t0"], side="right") == 0:      # 始点が絵より左
                p0 = float(np.interp(0, [-1, last], [p0, c["now"]]))
            top.plot([x0, last], [p0, c["now"]], color=ORANGE, lw=3.5, ls=(0, (2, 1.2)), zorder=4)
            lo, hi = min(lo, p0, c["now"]), max(hi, p0, c["now"])
        else:
            top.plot([0, last], [c["now"]] * 2, color=ORANGE, lw=3.5, ls=(0, (2, 1.2)), zorder=4)
            lo, hi = min(lo, c["now"]), max(hi, c["now"])
            levels1.append(c["now"])
        drawn.append((c["kind"], c["now"]))
    top.set_ylim(lo, hi)
    # 上の絵の字と点の位置は軸の範囲で変わるので、keep を取り直す
    keep1 = BC.points_on(top, [top.lines[0].get_xdata()[0], top.lines[0].get_xdata()[1]], [r.wave_start, r.wave_end])
    BC.finish(fig, [(top, d1, keep1, levels1), (low, d2, keep2, levels2)], path, pd.Timestamp(r.time), judge.book.bars["M1"], log)
    facts = dict(counted=[c["kind"] for c in got], drawn=[(k, round(v, 3)) for k, v in drawn])
    log[-1].update(上の足=tf, 形="旗など" if r.kind in ("S", "T") else r.form)
    return facts


# ---------------------------------------------------------------- ページ
def card(prefix, no, title, info, png, note, dist):
    src = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
    return (f'<section class="card"><h2>{title}</h2><p>{info}</p><img src="{src}" width="720" height="1000" alt="{title}の絵">{note}'
            f'<p class="dist">{dist}</p><div class="btns">'
            f'<button type="button" class="yes" data-k="{prefix}{no}" data-v="o"><span>○</span>ここで入ってよい</button>'
            f'<button type="button" class="no" data-k="{prefix}{no}" data-v="x"><span>×</span>ここは違う</button></div></section>\n')


CSS = """<!DOCTYPE html>
__CSS__"""

SCRIPT = """<script>
(function(){
var NS=__NS__,NB=__NB__,a={};
function row(p,n){var t=[];for(var i=1;i<=n;i++)t.push(i+(a[p+i]==='o'?'\\u25cb':a[p+i]==='x'?'\\u00d7':'-'));return t.join(' ');}
function text(){return '\\u5c0f\\u3055\\u3044\\u6ce2: '+row('s',NS)+' / \\u5927\\u304d\\u3044\\u6ce2: '+row('b',NB);}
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


def jp(t):
    j = pd.Timestamp(t) + pd.Timedelta(hours=9)
    return f"{j.year}年{j.month}月{j.day}日 {j.hour}時{j.minute:02d}分(日本時間)"


def main():
    res = Path(sys.argv[1])
    import candidates as C
    import data, rules
    PICS.mkdir(parents=True, exist_ok=True)
    pool = pickle.loads((res / "s_all.pkl").read_bytes())["pool"]["far"]
    pushes, picks = pick_small(pool)
    bars = data.load_bars()
    ctx, pairs = rules.Ctx(bars), {}
    m1 = load_m1()
    assert m1.t.max() < END
    logs, rows, body = [], [], []
    for no, x in enumerate(picks, 1):
        if x["ladder"] not in pairs:
            pairs[x["ladder"]] = C.Pair(bars, x["ladder"])
        r, counted, facts = small_record(no, x, pairs[x["ladder"]], bars, ctx)
        path = PICS / f"s{no:02d}.png"
        try:
            log = small_picture(m1, r, counted, path)
        except AssertionError as e:                    # 描けないものは差し替えず、そう出す
            plt.close("all")
            print("描けない", no, e)
            logs.append(dict(no=no, error=str(e)))
            body.append(f'<section class="card"><h2>{no}番</h2><p>この絵は描けませんでした。</p></section>\n')
            continue
        logs.append(dict(log, counted=";".join(facts["counted"]), drawn=str(facts["drawn"])))
        rows.append(dict(r))
        wave, entry = (JA[TF[v]] for v in r.ladder.split("->"))
        note = f'<p class="note">上の絵は、波が長いので{log["上の絵の足"]}で描いています。</p>' if log["上の絵の足"] != log["波の足"] else ""
        if log["線が絵の外"]:
            note += '<p class="note">数えた線は、絵の外(遠く)にもあります。</p>'
        if not log["線を描いた"] and not log["線が絵の外"] and r.form == "SH":
            note += '<p class="note">数えた線は、紫と黒の形の線だけです。</p>'
        body.append(card("s", no, f'小さい波 {no}番　{"買い" if r.side == "long" else "売り"}', f'{jp(r.decision_utc)}<br>{wave}で波を見て、{entry}で入る', path, note,
                         f'損切りまで {r.stop_pips:.1f}pips ／ 利確まで {r.target_pips:.1f}pips'))
    pd.DataFrame(logs).to_csv(OUT / "check_pictures_small.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(rows).to_csv(OUT / "picks_small.csv", index=False, encoding="utf-8-sig")

    sys.path.insert(0, str(RESEARCH / "big_wave/code"))
    for name in ("data", "values", "rules", "shapes", "candidates"):          # 大きい波の同じ名前のモジュールに入れ替える
        sys.modules.pop(name, None)
    sys.path.remove(str(RESEARCH / "small_wave/code"))
    import charts as BC
    import rules as Q
    judge = Q.load()
    d = judge.choose(False).sort_values(["i", "side"]).reset_index(drop=True)
    old = pd.read_csv(RESEARCH / "triple2_draft/round43/check_pictures.csv", encoding="utf-8-sig")
    was = set(zip(old.decision_utc, old.side))
    now = set(zip(d.time, d.side))
    new = d[[(t, s) not in was for t, s in zip(d.time, d.side)]]
    gone = [(int(n), t, s) for n, t, s in zip(old["番号"], old.decision_utc, old.side) if (t, s) not in now]
    print("大: 今", len(d), "round43", len(old), "round43に無い", len(new), "round43の中で今の一覧に無い", gone)
    view, blog, bbody, bfacts = BC.Bars(judge.book), [], [], []
    for no, r in enumerate(new.itertuples(), 1):
        path = PICS / f"b{no:02d}.png"
        try:
            facts = big_picture(judge, view, r, path, blog)
        except AssertionError as e:
            plt.close("all")
            print("描けない", no, e)
            bbody.append(f'<section class="card"><h2>大きい波 {no}番</h2><p>この絵は描けませんでした。</p></section>\n')
            continue
        blog[-1].update(番号=no, side=r.side, kind=r.kind)
        bfacts.append(dict(no=no, time=r.time, side=r.side, kind=r.kind, form=r.form or r.shape, entry=r.entry, stop=r.stop, goal=r.g1,
                           wave_start=r.wave_start, wave_end=r.wave_end, **{k: str(v) for k, v in facts.items()}))
        note = '<p class="note">利確は大きい波の端に引いています。近い波の端は別の値段です。</p>' if abs(r.fig_wave_end - r.g1) > 0.005 else ""
        same = [(int(n), t) for n, t, sd in zip(old["番号"], old.decision_utc, old.side)
                if sd == r.side and abs(pd.Timestamp(t) - pd.Timestamp(r.time)) < pd.Timedelta(days=1)]
        for n, t in same:
            note += (f'<p class="note">前のページの{n}番と同じ押しで、入る時が変わりました。</p>' if (t, r.side) not in now
                     else f'<p class="note">前のページの{n}番と同じ押しの、もう1つの入り(戻り)です。</p>')
        if abs(r.wave_start - OWNER_WRONG) < 0.01:
            note += '<p class="note">前にあなたが「この波は違う」と答えた波です。</p>'
        bbody.append(card("b", no, f'大きい波 {no}番　{"買い" if r.side == "long" else "売り"}', jp(r.time), path, note,
                          f'損切りまで {abs(r.entry - r.stop) * 100:.1f}pips ／ 利確まで {abs(r.g1 - r.entry) * 100:.1f}pips'))
    pd.DataFrame(blog).to_csv(OUT / "check_pictures_big.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(bfacts).to_csv(OUT / "picks_big.csv", index=False, encoding="utf-8-sig")
    gone_text = ""
    if gone:
        gone_text = ('<p class="note">前のページ(大きい波)の ' + "・".join(f"{n}番" for n, _, _ in gone) + " は、決まりを直したので今の一覧にありません。</p>\n")
    css = CSS.replace("__CSS__", (Path(__file__).resolve().parent / "page_head.html").read_text(encoding="utf-8").replace("<!DOCTYPE html>\n", ""))
    top = (f'<p class="top">観測専用 / READY通知不可 / 売買未使用</p>\n'
           '<p><strong>絵を見て、ここで入ってよければ ○、違えば × を押し、一番下のボタンでコピーして、チャットに貼ってください。</strong></p>\n'
           '<ul class="key">\n<li>ドル円。入ると決めた時までの絵です。</li>\n'
           '<li><b style="background:#1457c8"></b>青 = 波</li>\n<li><b style="background:#8e24aa"></b>紫 = 入る前の形</li>\n'
           '<li><b style="background:#111"></b>黒 = 首の線</li>\n<li><b style="background:#e07b00"></b>オレンジの点線 = 支え(売りは抑え)の線。理由に数えた物だけ</li>\n'
           '<li>下の絵は、上の絵の黒い丸の所を大きくしたものです。</li>\n</ul>\n'
           f'<h2>小さい波</h2>\n<p>別々の押し {len(pushes)}回から、くじ引きで12枚。</p>\n')
    mid = f'<h2>大きい波</h2>\n<p>前のページに無い{len(bfacts)}枚を、全部。</p>\n{gone_text}'
    tail = ('<button type="button" id="copy">答えをコピー</button>\n<p id="msg" role="status"></p>\n<textarea id="out" readonly aria-label="答え"></textarea>\n</main>\n'
            + SCRIPT.replace("__NS__", "12").replace("__NB__", str(len(new))))
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    PAGE.write_text(css + top + "".join(body) + mid + "".join(bbody) + tail, encoding="utf-8")
    print("ページ", round(PAGE.stat().st_size / 1e6, 2), "MB")
    print(pd.DataFrame(logs).drop(columns=["last_minute_utc"], errors="ignore").T.to_string())
    print(pd.DataFrame(blog).to_string())
    print(pd.DataFrame(bfacts).to_string())


if __name__ == "__main__":
    main()
