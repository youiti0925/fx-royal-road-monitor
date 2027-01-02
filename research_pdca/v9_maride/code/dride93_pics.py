"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
k36_v5=○ の場面(昔の天井・床の帯に戻って来た所)を波ごとに 1 つ取り、後の動きまで描く。売買の線は描かない。勝ち負けは計算しない。
波 = 同じ向き・同じ帯・同じ「離れた時刻」。波の最初の行の時刻を場面の時刻にする。時刻順の奇数番目=作る組、偶数番目=確かめる組。値段は Bid。
  python -B research_pdca/v9_maride/code/dride93_pics.py 最初 最後   (作る組の中の番号。0 6 で Z001〜Z006)"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride74_pics as p74  # noqa: E402,F401  (font setup)

SRC = sc.ROOT / "research_pdca/v7_scenes/tables"
DOC = sc.ROOT / "docs/research/v9_maride/dride93"


def scenes():
    d = pd.concat([pd.read_csv(SRC / f, comment="#", low_memory=False).assign(source=f) for f in ("step_ar_halfyear.csv.gz", "step_ar_2y_extra.csv.gz")])
    d = d[d.k36_v5 == "○"].assign(t=lambda x: pd.to_datetime(x.time_utc))
    d = d[(d.t >= pd.Timestamp("2022-02-11")) & (d.t < sc.END)].sort_values(["t", "side", "k36v5_lo", "id"])
    rows = len(d)
    d = d.drop_duplicates(["side", "k36v5_lo", "k36v5_hi", "k36v5_gone_t"]).reset_index(drop=True)
    d["group"] = np.where(np.arange(len(d)) % 2 == 0, "作る組", "確かめる組")
    d["name"] = ""
    make = d.group == "作る組"
    d.loc[make, "name"] = [f"Z{i + 1:03d}" for i in range(make.sum())]
    out = d[["group", "name", "time_utc", "side", "k36v5_lo", "k36v5_hi", "k36v5_gone_t", "k36v5_stop_t", "k36v5_tf", "id", "source"]]
    out.columns = ["group", "name", "time_utc", "side", "band_lo", "band_hi", "gone_utc", "stop_utc", "band_tf", "id", "source"]
    with open(sc.TAB / "dride93_scenes.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. k36_v5=○ rows, one per wave (same side, band, gone time). Odd = 作る組, even = 確かめる組. No outcome columns.\n")
        out.to_csv(fh, index=False)
    return out, rows


def candles(ax, f, T, lo, hi, step, fmt):
    x = np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in sc.AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.axhspan(lo, hi, color="#ffd54a", alpha=.35, zorder=1)
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .7, np.minimum(o, c), color=col, zorder=3)
    if T is not None:
        ax.axvline(f.index.searchsorted(T) - .5, color="black", ls=":", lw=1.3, zorder=4)
    y0, y1 = min(l.min(), lo), max(h.max(), hi)
    ax.set_ylim(y0 - (y1 - y0) * .06, y1 + (y1 - y0) * .06)
    ax.set_xlim(-1.5, len(f) + .5)
    ticks = x[::step]
    ax.set_xticks(ticks, [(f.index[i] + pd.Timedelta(hours=9)).strftime(fmt) for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.yaxis.tick_right()


def draw(q, one):
    T, lo, hi, H, M = pd.Timestamp(q.time_utc), float(q.band_lo), float(q.band_hi), sc.H, sc.M
    h1 = one[(one.index >= T - 40 * 24 * H) & (one.index < T)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= T].iloc[-96:]
    f5 = one[(one.index >= T - 4 * H) & (one.index < T + 4 * H)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < T + 120 * M)]
    fig, axes = plt.subplots(3, 1, figsize=(15, 14), dpi=90)
    fig.subplots_adjust(left=.03, right=.94, top=.91, bottom=.04, hspace=.22)
    candles(axes[0], h1, None, lo, hi, 12, "%m/%d %H:%M")
    candles(axes[1], f5, T, lo, hi, 12, "%H:%M")
    candles(axes[2], f1, T, lo, hi, 15, "%H:%M")
    for ax, title in zip(axes, (f"1時間足 {len(h1)}本(右端が場面の時刻まで)", "5分足 前4時間〜後4時間(点線 = 場面の時刻)", "1分足 前60分〜後120分(点線 = 場面の時刻)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    jst = T + 9 * H
    fig.text(.03, .968, f"{q['name']}  {q.side}   場面の時刻 {jst:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)", fontsize=15)
    fig.text(.03, .945, "後の動きまで描いた絵(作る組)", fontsize=14, color="#a00000")
    buf = io.BytesIO()
    fig.savefig(buf)
    plt.close(fig)
    path = DOC / f"{q['name']}.png"
    for n in (256, 128, 64, 32):
        buf.seek(0)
        Image.open(buf).convert("RGB").quantize(n).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    print(q["name"], q.time_utc, q.side, lo, hi, "bars", len(h1), len(f5), len(f1), "KB", path.stat().st_size // 1000)


def main():
    out, rows = scenes()
    print("○ rows", rows, "| waves", len(out), "|", out.group.value_counts().to_dict())
    m1, _ = sc.load()  # 2022-02-11 より前は使わない
    assert m1.index.max() < sc.END
    one = sc.side_px(m1, "Bid")
    DOC.mkdir(parents=True, exist_ok=True)
    make = out[out.group == "作る組"].reset_index(drop=True)
    for i in range(int(sys.argv[1]), min(int(sys.argv[2]), len(make))):
        draw(make.iloc[i], one)


if __name__ == "__main__":
    main()
