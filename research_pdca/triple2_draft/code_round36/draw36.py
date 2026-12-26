"""1場面 = 3段(大きい波 / 形 / 入る所)の絵。判断の足より後の足は描かない。抜けた足は絵の中に入れる。
python draw36.py draw | verify"""
import io
import sys
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
from PIL import Image

import lib36 as L
import draw34 as D34          # 札を重ねずに置く部品と足の描き方
import draw32 as D32          # 足の切り出しと「先の足が無いか」の確認
import matplotlib
import matplotlib.pyplot as plt

BLUE, RED, GREEN, BLACK, BAND = D34.BLUE, D34.RED, D34.GREEN, D34.BLACK, D34.BAND
ORANGE, PURPLE = "#e07000", "#7b1fa2"
PNG = L.OUT / "pictures"
Panel, val = D34.Panel, D34.val


def draw_one(bars, r, path, quality=78):
    wave, entry = L.B.LADDERS[r.ladder][0], L.B.LADDERS[r.ladder][1]
    t, T, long = int(r.i), pd.Timestamp(r.time), r.side == "long"
    base = bars[entry]
    assert str(pd.Timestamp(base.end.iloc[t])) == r.time and abs(base.c.iloc[t] - r.entry) < 0.002
    ret = r.etype == "戻り"
    brk_i = val(r, "break_i") if ret else (t - 1 if val(r, "waited", 0) else t)
    ext, opp = (base.l, base.h) if long else (base.h, base.l)
    fig, axes = plt.subplots(3, 1, figsize=(6, 18), dpi=100)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.97, bottom=0.008, hspace=0.09)
    info, panels = {}, []
    band = sorted(r.wave_end - f * (r.wave_end - r.wave_start) for f in (0.382, 0.618))

    # ① 大きい波
    d, _ = D32.view(bars, entry, wave, t)
    x0 = int(np.searchsorted(d.t.values, base.t.values[int(r.start_i)], side="right")) - 1
    x1 = int(np.searchsorted(d.t.values, base.t.values[int(r.end_i)], side="right")) - 1
    assert x0 >= 0 and x1 >= x0
    cut = max(0, min(x0 - 20, len(d) - 90))
    d = d.iloc[cut:].reset_index(drop=True)
    x0, x1, last = x0 - cut, x1 - cut, len(d) - 1
    info["big"] = D32.no_future(bars, d, T)
    p = Panel(axes[0], d, "① 大きい波(1時間足)", 0.3)
    p.ax.axhspan(*band, color=BAND, alpha=.3, lw=0, zorder=1)
    p.ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=4, zorder=4)
    p.line(x0, r.wave_start, x1, r.wave_end)
    p.ylim(min(d.l.min(), band[0], r.wave_start), max(d.h.max(), band[1], r.wave_end))
    p.dot(x0, r.wave_start, BLUE)
    p.dot(x1, r.wave_end, BLUE)
    p.dot(last, r.entry, BLACK)
    p.label(x0, r.wave_start, "波の始まり", BLUE, side="near")
    p.label(x1, r.wave_end, "波の端", BLUE, side="near")
    p.label(last, r.entry, "ここ", BLACK)
    panels.append(p)

    # ② 形
    lo_i, a1 = int(r.low_i), val(r, "a1")
    first = [lo_i]
    if r.form == "SH":
        first = [val(r, "s_i"), val(r, "c1_i")]          # 旗・三角は形の所を大きく見せる
    elif a1 >= 0:
        first.append(a1)
    begin = max(0, t - 400, min(min(first) - 25, t - 60))
    begin = max(0, min(begin, brk_i - 10))
    d = base.iloc[begin:t + 1][["t", "o", "h", "l", "c"]].reset_index(drop=True)
    last = len(d) - 1
    info["shape"] = D32.no_future(bars, d, T)
    p = Panel(axes[1], d, "② 形(抜けて戻った)" if ret else "② 形(線を抜けた)", 0.3)
    ys = [d.l.min(), d.h.max()]
    if r.form == "SH":
        s_i, b_i = val(r, "s_i"), val(r, "b_i")
        c1, c2 = val(r, "c1_i"), val(r, "c2_i")
        for i0, i1, col in ((s_i, b_i, opp), (c1, c2, ext)):
            y0, y1 = col.iloc[i0], col.iloc[i1]
            sl = (y1 - y0) / (i1 - i0)
            a = max(i0, begin)
            ya, ye = y0 + sl * (a - i0), y0 + sl * (t - i0)
            p.ax.plot([a - begin, t - begin], [ya, ye], color=BLUE, lw=3, zorder=6)
            p.line(a - begin, ya, t - begin, ye)
            ys += [ya, ye]
            for i, y in ((i0, y0), (i1, y1)):
                if i >= begin:
                    p.dot(i - begin, y, BLUE)
        a = max(s_i, begin)
        ya = opp.iloc[s_i] + (opp.iloc[b_i] - opp.iloc[s_i]) / (b_i - s_i) * (a - s_i)
        p.label(a - begin, ya, "抜ける線", BLUE, side="near")
    else:
        x = max(a1, begin) - begin
        p.ax.hlines(r.level, x, last + 1, color=BLACK, lw=3, zorder=6)
        p.line(x, r.level, last + 1, r.level)
        pts = [(lo_i, ext.iloc[lo_i]), (a1, opp.iloc[a1])]
        if r.form == "C3":
            a2 = val(r, "low3_i")
            pts.append((a2, ext.iloc[a2]))
        for i, y in pts:
            if i >= begin:
                p.dot(i - begin, y, BLUE)
        p.label(x + (last - x) * 0.25, r.level, "抜ける線", BLACK, side="near", arrow=True)
    p.ylim(min(ys), max(ys))
    assert 0 <= brk_i - begin <= last
    info["break_inside"] = True
    p.dot(brk_i - begin, base.c.iloc[brk_i], ORANGE)
    p.label(brk_i - begin, base.c.iloc[brk_i], "抜けた", ORANGE, side="near")
    if ret:
        ti = val(r, "touch_i")
        seg = ext.iloc[ti:t + 1]
        bi = int(seg.values.argmin() if long else seg.values.argmax()) + ti
        p.dot(bi - begin, ext.iloc[bi], PURPLE)
        p.label(bi - begin, ext.iloc[bi], "戻った", PURPLE, side="near")
    p.dot(last, r.entry, BLACK)
    p.label(last, r.entry, "ここ", BLACK)
    panels.append(p)

    # ③ 入る所
    begin = max(0, t - 45)
    if ret:
        begin = max(0, min(begin, brk_i - 8))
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
    Image.open(buf).convert("RGB").save(path, "WEBP", quality=quality, method=6)
    return info


def rows_of(d):
    if "shape" in d:
        d = d.rename(columns={"shape": "shape_kind"})
    d = d.copy()
    d["waited"] = (d.etype == "抜け").astype(int)
    return d


def plan():
    """(組, 番号, 行)。a = 5分・15分足の主の版の全部(40まで)、b = 1分足の主の版からくじで30。"""
    for prefix, name, cap, seed in (("a", "scenes_main_m5_4hsame", 40, 36), ("b", "scenes_main_m1_4hsame", 30, 361)):
        d = pd.read_csv(L.OUT / f"{name}.csv", encoding="utf-8-sig")
        if len(d) > cap:
            d = d.iloc[np.sort(np.random.default_rng(seed).choice(len(d), cap, replace=False))]
        for r in rows_of(d).itertuples(index=False):
            yield prefix, int(r.number), r


def main(mode):
    P, bars = L.Z.load()
    out = PNG if mode == "draw" else L.SCR / "verify"
    out.mkdir(parents=True, exist_ok=True)
    if mode == "draw":
        for f in out.glob("*.webp"):
            f.unlink()
    rows = []
    for prefix, k, r in plan():
        f = out / f"{prefix}{k:03d}.webp"
        info = draw_one(bars, r, f)
        o = dict(picture=f.name, set=prefix, n=k, decision_utc=r.time, side=r.side, etype=r.etype, form=r.form, ladder=r.ladder,
                 big_last_minute=str(info["big"]), shape_last_minute=str(info["shape"]), entry_last_minute=str(info["entry"]),
                 bar_after_decision=any(info[x] >= pd.Timestamp(r.time) for x in ("big", "shape", "entry")),
                 break_bar_inside=info["break_inside"], labels=info["labels"], label_overlaps=info["overlaps"])
        if mode == "verify":
            o["redraw_same"] = f.read_bytes() == (PNG / f.name).read_bytes()
        rows.append(o)
    d = pd.DataFrame(rows)
    d.to_csv(L.OUT / ("pictures.csv" if mode == "draw" else "check_pictures.csv"), index=False, encoding="utf-8-sig")
    print(len(d), "after", int(d.bar_after_decision.sum()), "overlaps", int(d.label_overlaps.sum()),
          "break inside", int(d.break_bar_inside.sum()), "MB", round(sum(f.stat().st_size for f in out.glob("*.webp")) / 1e6, 2),
          "same" if mode == "draw" else int(d.redraw_same.sum()))


if __name__ == "__main__":
    main(sys.argv[1])
