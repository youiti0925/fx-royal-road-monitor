"""round28 の絵(大きく見た図・中くらいの図・入る所)。どの絵も判断の足まで。描いた足を読み戻し、判断の時より前の1分足と合うかを見る。
python draw28.py draw     絵と round28/pictures.csv
python draw28.py verify   描き直して同じ絵か -> check_pictures.csv"""
import io
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCR = "/tmp/claude-0/s/297670254253/scratchpad/r28"
os.environ.setdefault("TRIPLE2_CACHE", SCR + "/cache_big")
sys.path.insert(0, str(HERE.parent / "code_round16"))
import finder as F

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

import shapes28 as S

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False

OUT = HERE.parent / "round28"
PNG = OUT / "pictures"
N_MAX = 30
KINDS = ("big", "mid", "entry")
# 段: (大きい足, 入る足, 中くらいの足)
TF = {"L0": ("H4", "M15", "H1"), "S1": ("H1", "M5", "M15"), "S6": ("H1", "M15", "M30")}
NAME = {"M5": "5分足", "M15": "15分足", "M30": "30分足", "H1": "1時間足", "H4": "4時間足"}
BLUE, RED, GREEN, BAND, BLACK, PURPLE, ORANGE = "#1457c8", "#d40000", "#0a8a2a", "#ffcc33", "#111111", "#7b1fa2", "#e66a00"
BARS = None


def bars():
    global BARS
    if BARS is None:
        BARS = F.all_bars(F.params())
    return BARS


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


def upto(entry, i, tf):
    """判断の時までに閉じた足 + できかけの足(入る足の判断の足まで)。"""
    B = bars()
    base = B[entry]
    close = base.end.values[i]
    d = B[tf].iloc[:int(np.searchsorted(B[tf].end.values, close, side="right"))]
    s = int(np.searchsorted(base.t.values, d.end.values[-1]))
    part = base.iloc[s:i + 1]
    d = d[["t", "o", "h", "l", "c"]].iloc[-2400:]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(), l=part.l.min(), c=part.c.iloc[-1])])])
    return d.astype({k: float for k in "ohlc"}).reset_index(drop=True)


def shape_name(kind, side):
    return "下が平らな三角" if kind == "tri_flat" and side == "short" else S.NAMES[kind]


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


def box(ax, x, y, text, color, fs=16, ha="center", va="center", fill=False):
    ax.text(x, y, text, color="white" if fill else color, fontsize=fs, ha=ha, va=va, zorder=12,
            bbox=dict(fc=color if fill else "white", ec=color, lw=2, pad=3))


def band(ax, r):
    lvl = lambda f: r.wave_end - f * (r.wave_end - r.wave_start)
    for a, b, al in ((.382, .50, .16), (.50, .618, .40), (.618, .786 if r.ladder == "L0" else .618, .16)):
        if a != b:
            y0, y1 = sorted([lvl(a), lvl(b)])
            ax.axhspan(y0, y1, color=BAND, alpha=al, lw=0, zorder=1)
    return sorted([lvl(.382), lvl(.786 if r.ladder == "L0" else .618)])


def finish(fig, ax, d, path, when, log):
    """読み戻し: 描いた足が判断の時より前の1分足だけから作れるか。線や印が最後の足より右に無いか。"""
    M1 = bars()["M1"]
    T = M1.t.values
    seg = ax.collections[0].get_segments()
    body = list(ax.containers[0])
    assert len(seg) == len(body) == len(d)
    stop = int(np.searchsorted(T, np.datetime64(pd.Timestamp(when))))
    a = np.searchsorted(T[:stop], d.t.values)
    assert (np.diff(a) > 0).all() and a[-1] < stop, path
    lo, hi = np.array([s[0][1] for s in seg]), np.array([s[1][1] for s in seg])
    assert np.allclose(np.maximum.reduceat(M1.h.values[:stop].astype(float), a), hi), path
    assert np.allclose(np.minimum.reduceat(M1.l.values[:stop].astype(float), a), lo), path
    o = M1.o.values[a].astype(float)
    c = M1.c.values[np.r_[a[1:], stop] - 1].astype(float)
    bot = np.array([p.get_y() for p in body])
    top = bot + np.array([p.get_height() for p in body])
    assert np.allclose(bot, np.minimum(o, c)) and np.allclose(top, np.maximum(np.maximum(o, c), np.minimum(o, c) + 0.001)), path
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(96, dither=Image.Dither.NONE).convert("RGB").save(path, "WEBP", lossless=True, method=6)
    log.append(dict(file=path.name, decision_utc=str(when), candles=len(d), last_minute_utc=str(pd.Timestamp(T[stop - 1]))))


def pictures(version, number, r, folder, log):
    big, entry, mid = TF[r.ladder]
    B = bars()
    base = B[entry]
    t = int(r.i)
    when = pd.Timestamp(base.end.iloc[t])
    assert str(when) == r.time and abs(float(base.c.iloc[t]) - r.entry) < 0.002, (number, r.time)
    long = r.side == "long"
    sg = 1 if long else -1
    word = "買い" if long else "売り"
    head = f"{number}番 {word}"
    files = [folder / f"{version}_{number:03d}_{k}.webp" for k in KINDS]
    # ① 大きく見た図
    e5 = int(r.end_i)
    start_t = B["H4"].t.iloc[int(r.wave_start_i)] if version == "big" else base.t.iloc[int(r.start_i)]
    d = upto(entry, t, big)
    x0 = int(np.searchsorted(d.t.values, np.datetime64(pd.Timestamp(start_t)), side="right")) - 1
    x1 = int(np.searchsorted(d.t.values, base.t.values[e5], side="right")) - 1
    first = max(0, min(len(d) - 110, x0 - 10))
    d, x0, x1 = d.iloc[first:].reset_index(drop=True), x0 - first, x1 - first
    last = len(d) - 1
    assert 0 <= x0 <= x1 <= last, number
    fig, ax = frame(f"{head}　① 大きく見た図({NAME[big]})", d)
    blo, bhi = band(ax, r)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "-o", color=BLUE, lw=4.5, ms=9, zorder=4)
    ylo, yhi = min(d.l.min(), blo), max(d.h.max(), bhi)
    pad = (yhi - ylo) * 0.1
    ax.set_ylim(ylo - pad, yhi + pad)
    ax.set_xlim(-2, last + len(d) * 0.22)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=9)
    box(ax, last + len(d) * 0.11, r.entry, "いま", BLACK, 15)
    box(ax, x0 + (x1 - x0) * 0.35, r.wave_start + (r.wave_end - r.wave_start) * 0.35, f"大きい{'上げ' if long else '下げ'}", BLUE, 14)
    finish(fig, ax, d, files[0], when, log)
    # ② 中くらいの図
    d = upto(entry, t, mid)
    d = d.iloc[max(0, len(d) - 120):].reset_index(drop=True)
    last = len(d) - 1
    fig, ax = frame(f"{head}　② 中くらいの図({NAME[mid]})", d)
    blo, bhi = band(ax, r)
    ylo, yhi = min(d.l.min(), r.entry), max(d.h.max(), r.entry)
    pad = (yhi - ylo) * 0.12
    ax.set_ylim(ylo - pad, yhi + pad)
    ax.set_xlim(-2, last + len(d) * 0.22)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=9)
    box(ax, last + len(d) * 0.11, r.entry, "いま", BLACK, 15)
    finish(fig, ax, d, files[1], when, log)
    # ③ 入る所: 2本の線
    s, b, c1, c2 = int(r.s), int(r.b), int(r.c1), int(r.c2)
    assert max(s, b, c1, c2) + S.K <= t and e5 <= s
    first = max(0, min(t - 60, s - max(8, (t - s) // 3)))
    d = base.iloc[first:t + 1][["t", "o", "h", "l", "c"]].astype({k: float for k in "ohlc"}).reset_index(drop=True)
    last = len(d) - 1
    fig, ax = frame(f"{head}　③ 入る所({NAME[entry]})\n{shape_name(r.shape_, r.side)}", d)
    ylo, yhi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = yhi - ylo
    near = ylo - span * 0.7 <= r.target <= yhi + span * 0.7
    if near:
        ylo, yhi = min(ylo, r.target), max(yhi, r.target)
    span = yhi - ylo
    ax.set_ylim(ylo - span * 0.16, yhi + span * 0.16)
    right = last + len(d) * 0.5
    ax.set_xlim(-2, right)
    # 上の線(買い)= 抜ける線。up は抜ける側、lo は反対側
    ax.plot([s - first, last], [r.up0, r.up1], color=PURPLE, lw=2.8, zorder=7, solid_capstyle="round")
    ax.plot([c1 - first, last], [r.lo0, r.lo1], color=ORANGE, lw=2.8, zorder=7, solid_capstyle="round")
    upv = lambda i: r.up0 + (r.up1 - r.up0) / (t - s) * (i - s)
    lov = lambda i: r.lo0 + (r.lo1 - r.lo0) / (t - c1) * (i - c1)
    ext, opp = ("h", "l") if long else ("l", "h")
    for i, col in ((s, PURPLE), (b, PURPLE), (c1, ORANGE), (c2, ORANGE)):
        v = float(base[ext if col == PURPLE else opp].iloc[i])
        assert abs(v - (upv(i) if col == PURPLE else lov(i))) < 0.01, (number, i)
        ax.plot([i - first], [v], "o", color=col, ms=8, mec="white", mew=1.2, zorder=8)
    bk = getattr(r, "break_bar", np.nan)
    if bk == bk and int(bk) < t:                             # 抜けた後で待った入り: 抜けた所を点線と印で出す
        ax.hlines(r.level, int(bk) - first, last, color=BLACK, lw=1.4, linestyles=(0, (2, 2)), zorder=6)
        ax.plot([int(bk) - first], [float(base.c.iloc[int(bk)])], "s", mfc="none", mec=BLACK, ms=12, mew=1.8, zorder=9)
    x_from = last - len(d) * 0.08
    ax.hlines(r.stop, x_from, right, color=RED, lw=3, zorder=6)
    if near:
        ax.hlines(r.target, x_from, right, color=GREEN, lw=3.5, zorder=6)
    lim = ax.get_ylim()
    edge = (lim[1] - lim[0]) * 0.05
    ty = r.target if near else (lim[1] - edge if long else lim[0] + edge)
    xr = right - len(d) * 0.015
    box(ax, xr, r.stop, f"損切り {r.stop:.3f}", RED, 15, ha="right")
    box(ax, xr, ty, f"利確 {r.target:.3f}" + ("" if near else (" ↑上" if long else " ↓下")), GREEN, 15, ha="right", fill=not near)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=8, zorder=10)
    ppp = 6 * 0.80 * 72 / (lim[1] - lim[0])                 # 値幅 → 絵の中のポイント
    gap = lambda v: min(abs((r.entry - y) * ppp + v) for y in (r.stop, ty))
    dy = next((v for v in (sg * 30, -sg * 30, sg * 65, -sg * 65, sg * 100, -sg * 100) if gap(v) >= 52), sg * 100)
    ax.annotate(f"ここで{word}\n{r.entry:.3f}", (last, r.entry), xytext=(72, dy), textcoords="offset points", fontsize=15,
                color="white", ha="center", va="center", zorder=11, bbox=dict(fc=BLACK, ec=BLACK, pad=4),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=2, shrinkA=0, shrinkB=5))
    assert max(float(np.max(ln.get_xdata())) for ln in ax.lines) <= last + 1e-9          # 線と点は判断の足まで
    finish(fig, ax, d, files[2], when, log)
    return files


def every_kth(n, k):
    if n <= k:
        return list(range(n))
    return [int(i * n / k) for i in range(k)]


def plan():
    number = 0
    for version in ("big", "small"):
        d = pd.read_csv(OUT / f"{version}_shape_scenes.csv", encoding="utf-8-sig")
        d = d[d.added].sort_values("time").reset_index(drop=True).rename(columns={"shape": "shape_"})
        if version == "big":
            d = d.rename(columns={"wave_start_i": "wave_start_i"})
        take = set(every_kth(len(d), N_MAX))
        for idx, r in enumerate(d.itertuples()):
            number += 1
            if idx in take:
                yield version, number, r


def main(mode):
    folder = PNG if mode == "draw" else Path(SCR) / "verify"
    folder.mkdir(parents=True, exist_ok=True)
    if mode == "draw":
        for old in PNG.glob("*.webp"):
            old.unlink()
    log, meta = [], []
    for version, number, r in plan():
        files = pictures(version, number, r, folder, log)
        meta.append(dict(number=number, version=version, ladder=r.ladder, shape=r.shape_, side=r.side, decision_utc=r.time,
                         japan=jst(r.time).strftime("%Y-%m-%d %H:%M"), entry=r.entry, stop=r.stop, target=r.target,
                         stop_pips=r.stop_pips, target_pips=r.target_pips, rr=r.rr, order=getattr(r, "order"),
                         **{k + "_picture": f.name for k, f in zip(KINDS, files)}))
    o = pd.DataFrame(log)
    assert (pd.to_datetime(o.last_minute_utc) < pd.to_datetime(o.decision_utc)).all()
    if mode == "draw":
        pd.DataFrame(meta).to_csv(OUT / "pictures.csv", index=False, encoding="utf-8-sig")
        print("scenes", len(meta), "pictures", len(o), "MB", round(sum(f.stat().st_size for f in PNG.glob("*.webp")) / 1e6, 2))
    else:
        o["bar_after_decision"] = pd.to_datetime(o.last_minute_utc) >= pd.to_datetime(o.decision_utc)
        o["redraw_same"] = [(folder / f).read_bytes() == (PNG / f).read_bytes() for f in o.file]
        o.to_csv(OUT / "check_pictures.csv", index=False, encoding="utf-8-sig")
        print(len(o), "after", int(o.bar_after_decision.sum()), "same", int(o.redraw_same.sum()))


if __name__ == "__main__":
    main(sys.argv[1])
