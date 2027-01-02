"""1場面 = 3段(大きい波 / 形 / 入る所)の絵。判断の足より後の足は描かない。成績は計算しない。
python draw34.py draw | verify"""
import io
import sys
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from matplotlib.transforms import Bbox

import s34 as Q
import draw32 as D32          # 足の切り出しと「先の足が無いか」の確認、日本語の字

Z = Q.Z
BLUE, RED, GREEN, BLACK, BAND = "#1457c8", "#d40000", "#0a8a2a", "#111111", "#ffcc33"
PNG = Q.OUT / "pictures"
SETS = (("a", "scenes_main_4hsame_wave"), ("b", "scenes_return_sample15"))


def candles(ax, d):
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.8, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values, width=0.72,
           color=np.where(up, "#ffffff", "#b0b0b0"), edgecolor="#999999", lw=0.5, zorder=2)


class Panel:
    """点(x, y)に付ける札を集めて、重ならない場所に置く。"""

    def __init__(self, ax, d, title, extra_right):
        self.ax, self.d, self.labels, self.dots, self.lines = ax, d, [], [], []
        ax.set_title(title, fontsize=19, pad=8)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#bbbbbb")
        n = len(d)
        self.right = n - 1 + n * extra_right
        ax.set_xlim(-2, self.right)
        candles(ax, d)

    def ylim(self, lo, hi, pad=0.12):
        self.ax.set_ylim(lo - (hi - lo) * pad, hi + (hi - lo) * pad)

    def line(self, x0, y0, x1, y1):
        """札で隠したくない線(なるべく避ける)。"""
        self.lines.append((x0, y0, x1, y1))

    def dot(self, x, y, color):
        self.ax.plot([x], [y], "o", color=color, ms=10, mec="white", mew=1.5, zorder=8)
        self.dots.append((x, y))

    def label(self, x, y, text, color, fill=False, side="right", arrow=True):
        self.labels.append(dict(x=x, y=y, text=text, color=color, fill=fill, side=side, arrow=arrow))

    def place(self, fig):
        ax = self.ax
        fig.canvas.draw()
        ren = fig.canvas.get_renderer()
        axbox = ax.get_window_extent(ren)
        dots = [ax.transData.transform(p) for p in self.dots]
        dotbox = [Bbox.from_bounds(px - 8, py - 8, 16, 16) for px, py in dots]
        lastx = ax.transData.transform((len(self.d) - 1, 0))[0]
        done = []
        soft = []
        for x0, y0, x1, y1 in self.lines:
            a, b = ax.transData.transform((x0, y0)), ax.transData.transform((x1, y1))
            for f in np.linspace(0, 1, 60):
                q = a + (b - a) * f
                soft.append(Bbox.from_bounds(q[0] - 4, q[1] - 4, 8, 8))
        for x, (hi, lo) in enumerate(zip(self.d.h.values, self.d.l.values)):
            a, b = ax.transData.transform((x, lo)), ax.transData.transform((x, hi))
            soft.append(Bbox.from_bounds(a[0] - 2, a[1], 4, max(b[1] - a[1], 1)))
        for lb in sorted(self.labels, key=lambda v: v["side"] != "right"):
            px, py = ax.transData.transform((lb["x"], lb["y"]))
            fc, tc = (lb["color"], "white") if lb["fill"] else ("white", lb["color"])
            t = ax.text(0, 0, lb["text"], fontsize=16, color=tc, ha="center", va="center", transform=matplotlib.transforms.IdentityTransform(),
                        zorder=12, bbox=dict(fc=fc, ec=lb["color"], lw=1.8, pad=0.3, boxstyle="square"))
            ext = t.get_window_extent(ren)
            patch = t.get_bbox_patch()
            patch.update_positions = None
            t.draw(ren)
            bb = patch.get_window_extent(ren)
            w, h = bb.width, bb.height
            cands = []
            if lb["side"] == "right":
                xr = axbox.x1 - w / 2 - 5
                for k in range(0, 400, 6):
                    cands += [(xr, py + k), (xr, py - k)]
            else:                       # 点の近く。上下左右の順に離していく
                for rr in (38, 56, 76, 100, 130, 165, 200):
                    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                        cands.append((px + dx * (rr + w / 2 - 20), py + dy * rr))
            found = None
            for avoid_soft in (True, False):
                for cx, cy in cands:
                    box = Bbox.from_bounds(cx - w / 2, cy - h / 2, w, h)
                    grown = Bbox.from_bounds(box.x0 - 3, box.y0 - 3, w + 6, h + 6)
                    if box.x0 < axbox.x0 + 2 or box.x1 > axbox.x1 - 2 or box.y0 < axbox.y0 + 2 or box.y1 > axbox.y1 - 2:
                        continue
                    if any(grown.overlaps(o) for o in done) or any(grown.overlaps(o) for o in dotbox):
                        continue
                    if avoid_soft and lb["side"] != "right" and any(grown.overlaps(o) for o in soft):
                        continue
                    found = (cx, cy, box)
                    break
                if found:
                    break
            if not found:
                raise RuntimeError("no room for label " + lb["text"])
            cx, cy, box = found
            t.set_position((cx, cy))
            done.append(box)
            if lb["arrow"] and not (box.x0 - 4 <= px <= box.x1 + 4 and box.y0 - 4 <= py <= box.y1 + 4):
                # 札の端から点へ線を引く
                ex = min(max(px, box.x0), box.x1)
                ey = min(max(py, box.y0), box.y1)
                ax.annotate("", (px, py), xytext=(ex, ey), xycoords="figure pixels", textcoords="figure pixels",
                            arrowprops=dict(arrowstyle="-", color=lb["color"], lw=1.4, shrinkA=0, shrinkB=6), zorder=11,
                            annotation_clip=False)
            lb["artist"] = t
        fig.canvas.draw()
        boxes = [l["artist"].get_bbox_patch().get_window_extent(ren) for l in self.labels]
        over = sum(a.overlaps(b) for i, a in enumerate(boxes) for b in boxes[i + 1:])
        over += sum(a.overlaps(o) for a in boxes for o in dotbox)
        over += sum(not (axbox.x0 <= a.x0 and a.x1 <= axbox.x1 and axbox.y0 <= a.y0 and a.y1 <= axbox.y1) for a in boxes)
        return int(over), len(boxes)


def val(r, k, default=-1):
    v = getattr(r, k, default)
    return default if pd.isna(v) else int(v)


def draw_one(bars, r, path):
    wave, entry = Z.B.LADDERS[r.ladder][0], Z.B.LADDERS[r.ladder][1]
    t, T, long = int(r.i), pd.Timestamp(r.time), r.side == "long"
    base = bars[entry]
    assert str(pd.Timestamp(base.end.iloc[t])) == r.time and abs(base.c.iloc[t] - r.entry) < 0.002
    ret = r.etype == "戻り"
    ext, opp = (base.l, base.h) if long else (base.h, base.l)
    fig, axes = plt.subplots(3, 1, figsize=(6, 18), dpi=100)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.97, bottom=0.008, hspace=0.09)
    info, panels = {}, []
    band = sorted(r.wave_end - f * (r.wave_end - r.wave_start) for f in (0.382, 0.618))

    # ① 大きい波
    d, _ = D32.view(bars, entry, wave, t)
    x0 = int(np.searchsorted(d.t.values, base.t.values[int(r.start_i)], side="right")) - 1
    x1 = int(np.searchsorted(d.t.values, base.t.values[int(r.end_i)], side="right")) - 1
    cut = max(0, min(x0 - 25, len(d) - 90))
    d = d.iloc[cut:].reset_index(drop=True)
    x0, x1, last = x0 - cut, x1 - cut, len(d) - 1
    info["big"] = D32.no_future(bars, d, T)
    p = Panel(axes[0], d, "① 大きい波", 0.3)
    p.ax.axhspan(*band, color=BAND, alpha=.3, lw=0, zorder=1)
    p.ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=4, zorder=4)
    p.line(x0, r.wave_start, x1, r.wave_end)
    p.ylim(min(d.l.min(), band[0], r.wave_start), max(d.h.max(), band[1], r.wave_end))
    p.dot(x0, r.wave_start, BLUE)
    p.dot(x1, r.wave_end, BLUE)
    p.dot(last, r.entry, BLACK)
    p.label(x0, r.wave_start, "始まり", BLUE, side="near")
    p.label(x1, r.wave_end, "端", BLUE, side="near")
    p.label(last, r.entry, "ここ", BLACK)
    panels.append(p)

    # ② 形
    lo_i, e5 = int(r.low_i), int(r.end_i)
    a1 = val(r, "a1")
    first = [lo_i]
    if r.form == "SH":
        first.append(val(r, "s_i"))
    elif a1 >= 0:
        first.append(a1)
    begin = max(0, t - 400, min(min(first) - 15, t - 45))
    d = base.iloc[begin:t + 1][["t", "o", "h", "l", "c"]].reset_index(drop=True)
    last = len(d) - 1
    info["shape"] = D32.no_future(bars, d, T)
    title = "② 形(抜けて戻った)" if ret else "② 形(線を抜けた)"
    p = Panel(axes[1], d, title, 0.3)
    ys = [d.l.min(), d.h.max()]
    brk_i = val(r, "break_i") if ret else (t - 1 if val(r, "waited", 0) else t)
    if r.form == "SH":
        s_i, b_i = val(r, "s_i"), val(r, "b_i")
        c1, c2 = val(r, "c1_i"), val(r, "c2_i")
        for i0, i1, col in ((s_i, b_i, opp), (c1, c2, ext)):
            y0, y1 = col.iloc[i0], col.iloc[i1]
            ye = y0 + (y1 - y0) / (i1 - i0) * (t - i0)
            p.ax.plot([i0 - begin, t - begin], [y0, ye], color=BLUE, lw=3, zorder=6)
            p.line(i0 - begin, y0, t - begin, ye)
            p.dot(i0 - begin, y0, BLUE)
            p.dot(i1 - begin, y1, BLUE)
        line_at = lambda i: opp.iloc[s_i] + (opp.iloc[b_i] - opp.iloc[s_i]) / (b_i - s_i) * (i - s_i)
        p.label(s_i - begin, opp.iloc[s_i], "抜ける線", BLUE, side="near")
    else:
        line_at = lambda i: r.level
        p.ax.hlines(r.level, max(a1, begin) - begin, last + 1, color=BLACK, lw=3, zorder=6)
        p.line(max(a1, begin) - begin, r.level, last + 1, r.level)
        pts = [(lo_i, ext.iloc[lo_i]), (a1, opp.iloc[a1])]
        if r.form == "C3":
            a2 = val(r, "low3_i")
            pts.append((a2, ext.iloc[a2]))
        for i, y in pts:
            if i >= begin:
                p.dot(i - begin, y, BLUE)
        p.label(max(a1, begin) - begin + (last - (max(a1, begin) - begin)) * 0.25, r.level, "抜ける線", BLACK, side="near", arrow=True)
    p.ylim(min(ys), max(ys))
    if ret:
        ti = val(r, "touch_i")
        seg = ext.iloc[ti:t + 1]
        bi = int(seg.values.argmin() if long else seg.values.argmax()) + ti
        p.dot(brk_i - begin, base.c.iloc[brk_i], "#e07000")
        p.label(brk_i - begin, base.c.iloc[brk_i], "抜けた", "#e07000", side="near")
        p.dot(bi - begin, ext.iloc[bi], "#7b1fa2")
        p.label(bi - begin, ext.iloc[bi], "戻った", "#7b1fa2", side="near")
    p.dot(last, r.entry, BLACK)
    p.label(last, r.entry, "ここ", BLACK)
    panels.append(p)

    # ③ 入る所
    begin = max(0, t - 45)
    if ret:
        begin = max(0, t - 300, min(begin, val(r, "break_i") - 8))
    d = base.iloc[begin:t + 1][["t", "o", "h", "l", "c"]].reset_index(drop=True)
    last = len(d) - 1
    info["entry"] = D32.no_future(bars, d, T)
    p = Panel(axes[2], d, "③ 入る所", 0.42)
    lo, hi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = hi - lo
    near = lo - span * 0.7 <= r.target <= hi + span * 0.7
    if near:
        lo, hi = min(lo, r.target), max(hi, r.target)
    elif long:
        hi = hi + span * 0.35
    else:
        lo = lo - span * 0.35
    p.ylim(lo, hi, 0.1)
    n = len(d)
    p.ax.hlines(r.stop, last - n * 0.15, last + n * 0.12, color=RED, lw=4, zorder=6)
    p.ax.hlines(r.entry, last - n * 0.05, last + n * 0.12, color=BLACK, lw=3, zorder=6)
    ylo, yhi = p.ax.get_ylim()
    if near:
        p.ax.hlines(r.target, last - n * 0.15, last + n * 0.12, color=GREEN, lw=4, zorder=6)
        yt = r.target
    else:
        yt = yhi - (yhi - ylo) * 0.07 if long else ylo + (yhi - ylo) * 0.07
        p.ax.annotate("", (last + n * 0.06, yt), xytext=(last + n * 0.06, r.entry + (yt - r.entry) * 0.45),
                      arrowprops=dict(arrowstyle="-|>,head_width=0.5,head_length=0.9", color=GREEN, lw=6, mutation_scale=18), zorder=7)
    p.dot(last, r.entry, BLACK)
    p.label(last + n * 0.12, r.entry, "入る", BLACK, fill=True)
    p.label(last + n * 0.12, yt, f"利確\n{r.target_pips:.0f}pips", GREEN, fill=True, arrow=near)
    p.label(last + n * 0.12, r.stop, f"損切り\n{r.stop_pips:.0f}pips", RED, fill=True)
    panels.append(p)

    over = [p.place(fig) for p in panels]
    info["overlaps"], info["labels"] = sum(o[0] for o in over), sum(o[1] for o in over)
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").save(path, "WEBP", quality=68, method=6)
    return info


def scene_rows(name):
    d = pd.read_csv(Q.OUT / f"{name}.csv", encoding="utf-8-sig")
    if "shape" in d:
        d = d.rename(columns={"shape": "shape_kind"})
    return d


def waited(d):
    """次の足を待った抜けの入り(抜けた足は1本前)。a の組の抜けは全部これ。"""
    d = d.copy()
    d["waited"] = (d.etype == "抜け").astype(int)
    return d


def plan():
    for prefix, name in SETS:
        d = scene_rows(name)
        if prefix == "a":
            d = waited(d)
        for k, r in enumerate(d.itertuples(index=False), 1):
            yield prefix, k, r


def main(mode):
    P, bars = Z.load()
    out = PNG if mode == "draw" else Q.SCR / "verify"
    out.mkdir(parents=True, exist_ok=True)
    if mode == "draw":
        for f in out.glob("*.webp"):
            f.unlink()
    rows = []
    for prefix, k, r in plan():
        f = out / f"{prefix}{k:02d}.webp"
        info = draw_one(bars, r, f)
        o = dict(picture=f.name, set=prefix, n=k, decision_utc=r.time, side=r.side, etype=r.etype, form=r.form, ladder=r.ladder,
                 big_last_minute=str(info["big"]), shape_last_minute=str(info["shape"]), entry_last_minute=str(info["entry"]),
                 bar_after_decision=any(info[x] >= pd.Timestamp(r.time) for x in ("big", "shape", "entry")),
                 labels=info["labels"], label_overlaps=info["overlaps"])
        if mode == "verify":
            o["redraw_same"] = f.read_bytes() == (PNG / f.name).read_bytes()
        rows.append(o)
    d = pd.DataFrame(rows)
    d.to_csv(Q.OUT / ("pictures.csv" if mode == "draw" else "check_pictures.csv"), index=False, encoding="utf-8-sig")
    print(len(d), "after", int(d.bar_after_decision.sum()), "overlaps", int(d.label_overlaps.sum()),
          "MB", round(sum(f.stat().st_size for f in out.glob("*.webp")) / 1e6, 2),
          "same" if mode == "draw" else int(d.redraw_same.sum()))


if __name__ == "__main__":
    main(sys.argv[1])
