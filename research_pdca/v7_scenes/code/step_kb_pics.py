"""実験。観測専用 / READY通知不可 / 売買未使用。手順KB の絵: 形ごと無作為 24 場面(種 41)、1 枚 4 場面。入る時刻までに閉じた足だけ。勝ち負けは読まない。
python3 -B step_kb_pics.py F1 [秒]      -> docs/research/v7_scenes/step_kb/KB_F1_01.png …(同じ名前は上書きしない)"""
import importlib.util
import os
import re
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
T0 = time.time()
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; TAB = HERE / "tables"; CODE = HERE / "code"
sys.path.insert(0, str(ROOT / "scripts"))
import picture_gate
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

OUT = ROOT / "docs/research/v7_scenes/step_kb"
JST = pd.Timedelta("9h")
WORD = dict(F1="だまし返し(抜けた後に内側へ戻ったので反対へ)", F2="はね返り(抜けずに触れて離れた)", F3="抜けた次の足", F4="手前のもみ合いから抜けた")


def _load(n, f):
    sp = importlib.util.spec_from_file_location(n, CODE / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def reserved_times():
    line = next(v for v in (HERE / "FINAL20B.md").read_text(encoding="utf-8").split("\n") if v.startswith("- 20 場面:"))
    ids = {v.replace("_cf", "") for v in re.findall(r"(?:BL|R|X)\d{4}(?:_cf)?", line)}; assert len(ids) == 20
    z = pd.concat([pd.read_csv(TAB / f"items45_{p}.csv.gz", comment="#", dtype=str, usecols=["id", "time_utc"]) for p in ("halfyear", "2y_extra")])
    z = z[z.id.isin(ids)]; assert z.id.nunique() == 20, z.id.nunique()
    return [pd.Timestamp(t) for t in z.time_utc]


def picks(f):
    X = pd.read_csv(TAB / "step_kb_scenes.csv.gz", comment="#", dtype=str, keep_default_na=False)
    g = X[X.形 == f]; T = pd.to_datetime(g.入る時刻_utc); bad = np.zeros(len(g), bool)
    for r in reserved_times():      # 同じ時刻の前後。絵の過去の足に 20 場面の先が出ないように、後 5 日も外す
        bad |= ((T >= r - pd.Timedelta("1h")) & (T <= r + pd.Timedelta("5D"))).values
    g = g[~bad].sort_values("id")
    return g.iloc[np.random.RandomState(41).choice(len(g), 24, replace=False)]


def candles(ax, o, h, l, c):
    x = np.arange(len(c)); up = c >= o; col = np.where(up, "#d04040", "#3060c0")
    ax.vlines(x, l, h, color=col, linewidth=.8)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .66, bottom=np.minimum(o, c), color=col, linewidth=0)


def draw(axes, KB, d, m1, r):
    sg = 1 if r.向き == "買い" else -1; T = np.datetime64(r.入る時刻_utc, "ns")
    E, stop, tp = float(r.入る値段), float(r.損切り), float(r.利確)
    fn = KB.line_fn(d, dict(type=r.線の種類, tf=r.線の足, a_t=r.点1_時刻, a_px=r.点1_値段, b_t=r.点2_時刻, b_px=r.点2_値段, line_px=r.線の値段))
    e5 = d.end["M5"]; ns = lambda s: np.datetime64(s, "ns")
    marks = []                                      # (始まりより後の時刻=その 5 分足の終わり, 文, 色)
    if r.抜けた時刻_utc: marks.append((ns(r.抜けた時刻_utc), "抜けた足", "#8020c0"))
    if r.触れた足_utc: marks.append((ns(r.触れた足_utc), "戻った足" if r.形 == "F1" else "触れた足", "#905020"))
    first = min([t for t, _w, _c in marks] + [ns(r.合図の時刻_utc)])
    if r.もみ合いの始め_utc: first = min(first, ns(r.もみ合いの始め_utc))
    t1 = m1.t.values
    for ax, tf, want in zip(axes, ("H1", "M15", "M5", "M1"), (80, 96, 72, 60)):
        if tf == "M1":
            z = int(np.searchsorted(t1, T, "left")); back = int(z - np.searchsorted(t1, ns(r.合図の時刻_utc) - np.timedelta64(25, "m")))
            a = z - min(max(want, back), 150)
            o, h, l, c = (m1[k].values[a:z] for k in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
            end = t1[a:z] + np.timedelta64(1, "m")
        else:
            n = int(np.searchsorted(d.end[tf], T, "right"))
            if tf == "M5": want = max(want, n - int(np.searchsorted(d.end[tf], first)) + 14)
            a = n - want; o, h, l, c = (v[a:n] for v in d.arr[tf]); end = d.end[tf][a:n]
        assert end[-1] <= T, (r.id, tf, end[-1], T)
        candles(ax, o, h, l, c); N = len(c)
        # 線(点1 より後)
        j = np.searchsorted(e5, end, "left") if tf != "M1" else np.searchsorted(e5, end, "left")
        ys = np.array([fn(int(k)) if k < len(e5) and end[i] >= ns(r.点1_時刻) else np.nan for i, k in enumerate(j)])
        ax.plot(np.arange(N), ys, color="#ff8800", linewidth=1.8)
        lo, hi = float(min(l.min(), stop, E)), float(max(h.max(), stop, E)); rng = hi - lo
        inside = lo - (rng if tf in ("M5", "M1") else 1e9) * .8 <= tp <= hi + (rng if tf in ("M5", "M1") else 1e9) * .8
        if inside: lo, hi = min(lo, tp), max(hi, tp)
        pad = (hi - lo) * .09; ax.set_ylim(lo - pad, hi + pad); ax.set_xlim(-1, N + N * .2)
        for px, word, col in ((E, picture_gate.entry_label(sg, E, stop, tp), "black"), (stop, "損切り", "#d00000"), (tp, "利確", "#008000")):
            text = picture_gate.IF_WORDS.get(word, word) if tf == "H1" else word.replace("入る", "入る所")
            if px == tp and not inside:
                ax.text(.99, .98 if tp > E else .02, f"{'↑' if tp > E else '↓'}利確 {tp:.3f}(枠の外)", transform=ax.transAxes, ha="right", va="top" if tp > E else "bottom", color=col, fontsize=8)
                continue
            ax.hlines(px, N * .45, N + N * .2, color=col, linewidth=1.1)
            ax.text(N + N * .19, px, f"{text} {px:.3f}", color=col, fontsize=7.5, ha="right", va="bottom")
        ax.plot([N], [E], marker=">" , color="black", markersize=7)
        for t, word, col in marks:
            k = int(np.searchsorted(end, t, "left"))
            if tf == "M1":
                k0 = int(np.searchsorted(end, t - np.timedelta64(4, "m"), "left")); k1 = int(np.searchsorted(end, t, "right"))
                if k1 > k0: ax.axvspan(k0 - .5, k1 - .5, color=col, alpha=.15, linewidth=0); ax.text(k0, hi + pad * .1, word, color=col, fontsize=7.5)
            elif 0 <= k < N and t >= end[0]:
                y = (l[k] - pad * .25) if sg * (1 if word != "抜けた足" or r.形 != "F1" else -1) > 0 else (h[k] + pad * .25)
                mk = "^" if y < l[k] else "v"; ax.plot([k], [y], marker=mk, color=col, markersize=7)
                if tf == "M5": ax.text(k, y, word, color=col, fontsize=7.5, ha="center", va="top" if mk == "^" else "bottom")
        if r.もみ合いの始め_utc and tf in ("M5", "M1"):
            k0 = int(np.searchsorted(end, ns(r.もみ合いの始め_utc), "left")); k1 = int(np.searchsorted(end, ns(r.抜けた時刻_utc) - np.timedelta64(5, "m"), "right"))
            if k1 > k0:
                ax.axvspan(k0 - .5, k1 - .5, color="#808080", alpha=.18, linewidth=0)
                if tf == "M5": ax.text(k0, lo - pad * .8, "もみ合い", color="#404040", fontsize=7.5)
        step = max(N // 4, 1); ticks = np.arange(0, N, step)
        ax.set_xticks(ticks); ax.set_xticklabels([pd.Timestamp(end[k] + np.timedelta64(9, "h")).strftime("%d日%H:%M") for k in ticks], fontsize=7)
        ax.tick_params(axis="y", labelsize=7); ax.grid(alpha=.2)
        ax.text(.01, .98, dict(H1="1時間足", M15="15分足", M5="5分足", M1="1分足")[tf], transform=ax.transAxes, va="top", fontsize=9, bbox=dict(fc="white", ec="none", alpha=.8))


def main(f, sec):
    plt.rcParams["font.family"] = "IPAGothic"
    for k in ("text.antialiased", "lines.antialiased", "patch.antialiased"): plt.rcParams[k] = False
    g = picks(f); OUT.mkdir(parents=True, exist_ok=True)
    KB = _load("kbp_build", "step_kb_build.py"); m1, _c, d = KB.A.load(); assert str(m1.t.max()) < "2024-02-01"
    for s in range(6):
        path = OUT / f"KB_{f}_{s + 1:02d}.png"
        if path.exists(): continue
        if time.time() - T0 > sec: break
        fig = plt.figure(figsize=(24, 15), dpi=80)
        outer = fig.add_gridspec(2, 2, left=.022, right=.996, top=.925, bottom=.025, wspace=.07, hspace=.2)
        for slot, r in enumerate(g.iloc[s * 4:s * 4 + 4].itertuples()):
            inner = outer[slot].subgridspec(2, 2, wspace=.12, hspace=.17)
            axes = [fig.add_subplot(inner[k // 2, k % 2]) for k in range(4)]
            draw(axes, KB, d, m1, r)
            sg = 1 if r.向き == "買い" else -1
            when = (pd.Timestamp(r.入る時刻_utc) + JST).strftime("%Y/%m/%d %H:%M")
            axes[0].set_title(f"{s * 4 + slot + 1}) {r.id}  {r.向き}  日本 {when}  {WORD[f]}\n線: {r.線}({r.線の足})  "
                              f"{picture_gate.headline(sg, float(r.入る値段), float(r.損切り), float(r.利確))}", fontsize=10.5, loc="left")
        fig.suptitle(f"実験・観測専用。{picture_gate.NOTICE}  KB {f} {s + 1}/6   橙=線  黒=入るならここ  赤=損切り  緑=利確  紫=抜けた足  茶=戻った/触れた足  灰=もみ合い  "
                     f"日本時間・入る時刻までに閉じた足だけ・足は売値(買いの入る値段は買値)", fontsize=12, y=.988)
        fig.canvas.draw()
        img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)
        tmp = OUT / f".tmp_{os.getpid()}.png"
        try:
            for colors in (64, 32, 16):
                img.quantize(colors=colors, dither=Image.Dither.NONE).save(tmp, optimize=True)
                if tmp.stat().st_size <= 300_000: break
            if tmp.stat().st_size > 300_000:
                img.resize((1600, 1000), Image.Resampling.LANCZOS).quantize(colors=16, dither=Image.Dither.NONE).save(tmp, optimize=True)
            os.link(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
        print(path.name, path.stat().st_size, f"{time.time() - T0:.0f}秒", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 60)
