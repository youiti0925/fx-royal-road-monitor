"""round31 の絵(大きく見た図・中くらいの図・入る所)。code_round28/draw28.py の写しを作り直した。どの絵も判断の足まで。
python draw31.py        描いて、足を1分足と突き合わせ、round31/pictures.csv と check_pictures.csv"""
import io

import lib31 as B
from lib31 import F, np, pd
import build31 as Bd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
import shapes31 as S

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False

PNG = B.OUT / "pictures"
BLUE, RED, GREEN, BAND, BLACK, PURPLE, ORANGE = "#1457c8", "#d40000", "#0a8a2a", "#ffcc33", "#111111", "#7b1fa2", "#e66a00"
NAME = {"M15": "15分足", "H1": "1時間足", "H4": "4時間足"}
P, BARS = B.load()
N_KTH = 24


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


def upto(i, tf):
    base = BARS["M15"]
    close = base.end.values[i]
    d = BARS[tf].iloc[:int(np.searchsorted(BARS[tf].end.values, close, side="right"))]
    s = int(np.searchsorted(base.t.values, d.end.values[-1]))
    part = base.iloc[s:i + 1]
    d = d[["t", "o", "h", "l", "c"]].iloc[-2400:]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(), l=part.l.min(), c=part.c.iloc[-1])])])
    return d.astype({k: float for k in "ohlc"}).reset_index(drop=True)


def frame(title, d):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=100)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.87, bottom=0.07)
    fig.suptitle(title, fontsize=17, y=0.975, linespacing=1.3)
    for s in ax.spines.values():
        s.set_color("#cccccc")
    ax.set_yticks([])
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values, width=0.72,
           color=np.where(up, "#ffffff", "#b4b4b4"), edgecolor="#999999", lw=0.5, zorder=2)
    pos = [int((len(d) - 1) * f) for f in (0.08, 0.5, 0.92)]
    ax.set_xticks(pos, [jst(d.t.iloc[i]).strftime("%-m/%-d %H時") for i in pos], fontsize=12, color="#777777")
    ax.tick_params(length=0)
    return fig, ax


def box(ax, x, y, text, color, fs=16, ha="center", fill=False):
    ax.text(x, y, text, color="white" if fill else color, fontsize=fs, ha=ha, va="center", zorder=12,
            bbox=dict(fc=color if fill else "white", ec=color, lw=2, pad=3))


def band(ax, r):
    lvl = lambda f: r.wave_end - f * (r.wave_end - r.wave_start)
    for a, b, al in ((.382, .50, .16), (.50, .618, .40), (.618, .786, .16)):
        y0, y1 = sorted([lvl(a), lvl(b)])
        ax.axhspan(y0, y1, color=BAND, alpha=al, lw=0, zorder=1)
    return sorted([lvl(.382), lvl(.786)])


def finish(fig, ax, d, path, when, log):
    """読み戻し: 描いた足が判断の時より前の1分足だけから作れるか。線や点が最後の足より右に無いか。"""
    M1 = BARS["M1"]
    T = M1.t.values
    seg = ax.collections[0].get_segments()
    body = list(ax.containers[0])
    assert len(seg) == len(body) == len(d)
    stop = int(np.searchsorted(T, np.datetime64(pd.Timestamp(when))))
    a = np.searchsorted(T[:stop], d.t.values)
    assert (np.diff(a) > 0).all() and a[-1] < stop, path
    assert np.allclose(np.maximum.reduceat(M1.h.values[:stop], a), [s[1][1] for s in seg]), path
    assert np.allclose(np.minimum.reduceat(M1.l.values[:stop], a), [s[0][1] for s in seg]), path
    o, c = M1.o.values[a], M1.c.values[np.r_[a[1:], stop] - 1]
    bot = np.array([p.get_y() for p in body])
    top = bot + np.array([p.get_height() for p in body])
    assert np.allclose(bot, np.minimum(o, c)) and np.allclose(top, np.maximum(np.maximum(o, c), np.minimum(o, c) + 0.001)), path
    right_most = max([float(np.max(ln.get_xdata())) for ln in ax.lines], default=0)    # 線と点(値段の横線 hlines は別)
    assert right_most <= len(d) - 1 + 1e-9, path
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(96, dither=Image.Dither.NONE).convert("RGB").save(path, "WEBP", lossless=True, method=6)
    log.append(dict(file=path.name, decision_utc=str(when), candles=len(d), last_minute_utc=str(pd.Timestamp(T[stop - 1])),
                    bar_after_decision=bool(T[stop - 1] >= np.datetime64(pd.Timestamp(when)))))


def pictures(tag, head, r, log):
    base = BARS["M15"]
    t = int(r.i)
    when = pd.Timestamp(base.end.iloc[t])
    assert str(when) == r.time and abs(float(base.c.iloc[t]) - r.entry) < 0.002, (head, r.time)
    long = r.side == "long"
    sg = 1 if long else -1
    word = "買い" if long else "売り"
    files = [PNG / f"{tag}_{k}.webp" for k in ("entry", "big", "mid")]
    # ① 大きく見た図
    e5 = int(r.end_i)
    d = upto(t, "H4")
    x0 = int(np.searchsorted(d.t.values, BARS["H4"].t.values[int(r.wave_start_h4)], side="right")) - 1
    x1 = int(np.searchsorted(d.t.values, base.t.values[e5], side="right")) - 1
    first = max(0, min(len(d) - 110, x0 - 10))
    d, x0, x1 = d.iloc[first:].reset_index(drop=True), x0 - first, x1 - first
    last = len(d) - 1
    assert 0 <= x0 <= x1 <= last, head
    fig, ax = frame(f"{head} {word}　① 大きく見た図(4時間足)", d)
    blo, bhi = band(ax, r)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "-o", color=BLUE, lw=4.5, ms=9, zorder=4)
    ylo, yhi = min(d.l.min(), blo), max(d.h.max(), bhi)
    pad = (yhi - ylo) * 0.1
    ax.set_ylim(ylo - pad, yhi + pad)
    ax.set_xlim(-2, last + len(d) * 0.22)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=9)
    box(ax, last + len(d) * 0.11, r.entry, "いま", BLACK, 15)
    box(ax, x0 + (x1 - x0) * 0.35, r.wave_start + (r.wave_end - r.wave_start) * 0.35, f"大きい{'上げ' if long else '下げ'}", BLUE, 14)
    finish(fig, ax, d, files[1], when, log)
    # ② 中くらいの図
    d = upto(t, "H1")
    d = d.iloc[max(0, len(d) - 120):].reset_index(drop=True)
    last = len(d) - 1
    fig, ax = frame(f"{head} {word}　② 中くらいの図(1時間足)", d)
    band(ax, r)
    ylo, yhi = min(d.l.min(), r.entry), max(d.h.max(), r.entry)
    pad = (yhi - ylo) * 0.12
    ax.set_ylim(ylo - pad, yhi + pad)
    ax.set_xlim(-2, last + len(d) * 0.22)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=9)
    box(ax, last + len(d) * 0.11, r.entry, "いま", BLACK, 15)
    finish(fig, ax, d, files[2], when, log)
    # ③ 入る所
    shape = r.kind == "S"
    brk = int(r.brk_i)
    if shape:
        s, b, c1, c2 = int(r.s), int(r.b), int(r.c1), int(r.c2)
        assert max(s, b, c1, c2) + S.K <= brk <= t and e5 <= s
        first = max(0, min(t - 60, s - max(8, (t - s) // 3)))
        nm = "下が平らな三角" if r.shape_ == "tri_flat" and not long else S.NAMES[r.shape_]
        sub = nm + "の線を抜けた"
    else:
        pts = [int(p) for p in (r.test1_i, r.low_i if r.form == "hs" else r.low_i, r.low2_i) if p >= 0]
        nk = int(r.neck_i)
        first = max(0, min(t - 90, int(r.low_i) - 30, nk - 12, int(r.test1_i) - 15))
        sub = ("三尊" if r.form == "hs" else "二番底" if long else "二番天井") + ("" if r.form != "hs" or not long else "(逆)")
        sub += "・" + ("ネックを抜けた" if r.kind == "A" else "戻ってから")
    d = base.iloc[first:t + 1][["t", "o", "h", "l", "c"]].astype({k: float for k in "ohlc"}).reset_index(drop=True)
    last = len(d) - 1
    fig, ax = frame(f"{head} {word}　③ 入る所(15分足)\n{sub}", d)
    ylo, yhi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = yhi - ylo
    near = ylo - span * 0.7 <= r.g1 <= yhi + span * 0.7
    if near:
        ylo, yhi = min(ylo, r.g1), max(yhi, r.g1)
    span = yhi - ylo
    ax.set_ylim(ylo - span * 0.16, yhi + span * 0.16)
    right = last + len(d) * 0.5
    ax.set_xlim(-2, right)
    ext = lambda i: float(base["l" if long else "h"].iloc[i])
    if shape:
        ax.plot([s - first, brk - first], [r.up0, r.up1], color=PURPLE, lw=2.8, zorder=7)
        lo_end = r.lo0 + (r.lo1 - r.lo0) * (brk - c1) / (t - c1) if t > c1 else r.lo1
        if brk < t:                                    # 次の足で入る版: 上の線は抜けた足まで
            lo_end = r.lo1
        ax.plot([c1 - first, brk - first], [r.lo0, lo_end], color=ORANGE, lw=2.8, zorder=7)
        for i, col, k in ((s, PURPLE, "h" if long else "l"), (b, PURPLE, "h" if long else "l"), (c1, ORANGE, "l" if long else "h"), (c2, ORANGE, "l" if long else "h")):
            ax.plot([i - first], [float(base[k].iloc[i])], "o", color=col, ms=8, mec="white", mew=1.2, zorder=8)
        dirb = base if long else F.mirror(base)          # 3点: 線に当たった山と谷を全部打つ(shapes31.detect と同じ数え方)
        h_, l_, a_ = dirb.h.values, dirb.l.values, base.atr.values
        sh, sl = S.pivots(h_, l_)
        sg_ = 1 if long else -1
        for piv, i0_, i1_, y0, y1, arr, col in ((sh, s, b, sg_ * r.up0, sg_ * h_[b] * sg_, h_, PURPLE), (sl, c1, c2, sg_ * r.lo0, None, l_, ORANGE)):
            start_, end_ = (s, b) if col == PURPLE else (c1, c2)
            slope = (arr[end_] - arr[start_]) / (end_ - start_)
            cand = piv[(piv >= (s if col == PURPLE else s + 1)) & (piv <= brk - S.K)]
            touch = [int(i) for i in cand if abs(arr[i] - (arr[start_] + slope * (i - start_))) <= S.TOL * a_[i] + 1e-9]
            assert len(touch) >= 3, (head, col, touch)
            for i in touch:
                ax.plot([i - first], [float(sg_ * arr[i])], "o", color=col, ms=8, mec="white", mew=1.2, zorder=8)
        level = r.up1
    else:
        ax.plot([nk - first, last], [r.neck, r.neck], color=PURPLE, lw=2.8, zorder=7)
        box(ax, max(nk - first - 2, len(d) * 0.12), r.neck, "ネック", PURPLE, 13, ha="right" if nk - first - 2 > len(d) * 0.12 else "center")
        for i in pts:
            ax.plot([i - first], [ext(i)], "o", color=ORANGE, ms=10, mec="white", mew=1.2, zorder=8)
        level = r.neck
    if brk < t:
        ax.plot([brk - first], [float(base.c.iloc[brk])], "s", mfc="none", mec=BLACK, ms=12, mew=1.8, zorder=9)
    x_from = last - len(d) * 0.08
    ax.hlines(r.stop, x_from, right, color=RED, lw=3, zorder=6)
    if near:
        ax.hlines(r.g1, x_from, right, color=GREEN, lw=3.5, zorder=6)
    lim = ax.get_ylim()
    edge = (lim[1] - lim[0]) * 0.05
    ty = r.g1 if near else (lim[1] - edge if long else lim[0] + edge)
    xr = right - len(d) * 0.015
    box(ax, xr, r.stop, f"損切り {r.stop:.3f}", RED, 15, ha="right")
    box(ax, xr, ty, f"利確 {r.g1:.3f}" + ("" if near else (" ↑上" if long else " ↓下")), GREEN, 15, ha="right", fill=not near)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=8, zorder=10)
    ppp = 6 * 0.80 * 72 / (lim[1] - lim[0])
    gap = lambda v: min(abs((r.entry - y) * ppp + v) for y in (r.stop, ty))
    dy = next((v for v in (sg * 30, -sg * 30, sg * 65, -sg * 65, sg * 100, -sg * 100) if gap(v) >= 52), sg * 100)
    ax.annotate(f"ここで{word}\n{r.entry:.3f}", (last, r.entry), xytext=(72, dy), textcoords="offset points", fontsize=15,
                color="white", ha="center", va="center", zorder=11, bbox=dict(fc=BLACK, ec=BLACK, pad=4),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=2, shrinkA=0, shrinkB=5))
    finish(fig, ax, d, files[0], when, log)


def plan():
    """A = 形+必須の全場面の1回目の入り。C = 形(必須なし)から k 場面おきに最大24。同じ入りは絵を使い回す。"""
    rd = lambda n: pd.read_csv(B.OUT / f"scenes_{n}.csv", encoding="utf-8-sig").rename(columns={"shape": "shape_"})
    out = []
    for tag, name, take in (("A", "req", None), ("C", "shapes", N_KTH)):
        d = rd(name).sort_values(["i", "side"]).drop_duplicates("scene").sort_values("i").reset_index(drop=True)
        idx = list(range(len(d))) if take is None or len(d) <= take else [int(k * len(d) / take) for k in range(take)]
        out += [(f"{tag}{n + 1}", name, d.iloc[n]) for n in idx]
    return out


if __name__ == "__main__":
    PNG.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.webp"):
        old.unlink()
    log, meta, done = [], [], {}
    for label, name, r in plan():
        key = (r.side, r.kind, int(r.i))
        if key not in done:
            pictures(label, f"{label}番", r, log)
            done[key] = label
        meta.append(dict(number=label, version=name, file_of=done[key], side=r.side, kind=r.kind, time_utc=r.time,
                         japan=jst(r.time).strftime("%Y-%m-%d %H:%M"), stop_pips=r.stop_pips, target_pips=r.target_pips, rr=r.rr,
                         form=r.form if r.kind != "S" else r.shape_, in_present=r.in_present, score=f"{r.score}/{r.score_of}",
                         hole=bool(isinstance(r.hole_wave, str) or isinstance(r.hole_shape, str))))
    pd.DataFrame(meta).to_csv(B.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    o = pd.DataFrame(log)
    o.to_csv(B.OUT / "check_pictures.csv", index=False, encoding="utf-8-sig")
    print("scenes", len(meta), "unique", len(done), "pictures", len(o), "after", int(o.bar_after_decision.sum()),
          "MB", round(sum(f.stat().st_size for f in PNG.glob("*.webp")) / 1e6, 2))
    print(pd.DataFrame(meta)[["number", "file_of", "kind", "form", "japan", "side", "in_present", "score", "hole"]].to_string(index=False))
