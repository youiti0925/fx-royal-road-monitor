"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride35_entries.csv の入り(attempt>=1)のうち dride35_key.csv に無い物を entry_utc 順に並べ、3 行に 1 行を描く。
未来を隠した絵: どの段も、entry_utc までに終わった足だけ。出口・結果の列は読まない。
上から 4 時間足(Bid)・60 分足(Bid)・5 分足・1 分足(5 分足と 1 分足は BUY=Bid / SELL=Ask)。
  python3 -B research_pdca/v9_maride/code/dride36_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import picture_gate  # noqa: E402
from dride33_horizon import load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

plt.rcParams["font.family"] = "IPAGothic"
TAB = ROOT / "research_pdca/v9_maride/tables"
DOC = ROOT / "docs/research/v9_maride/dride36"
M = pd.Timedelta("1min")
# 出口・結果の列はここに入れない
COLS = ["row", "N", "side", "late_utc", "target", "attempt", "entry_utc", "entry_price", "wait_min",
        "stop_price", "stop_pips", "target_pips", "rr"]
SAME = ["side", "entry_utc", "stop_price"]


def select():
    t = pd.read_csv(TAB / "dride35_entries.csv", comment="#", usecols=COLS, parse_dates=["late_utc", "entry_utc"])
    t = t[t.attempt >= 1].copy()
    t["attempt"] = t.attempt.astype(int)
    k = pd.read_csv(TAB / "dride35_key.csv", usecols=["row", "N", "attempt"])
    keyed = pd.MultiIndex.from_frame(t[["row", "N", "attempt"]]).isin(pd.MultiIndex.from_frame(k.astype(int)))
    assert keyed.sum() == len(k)
    seen = pd.MultiIndex.from_frame(t[keyed][SAME])
    p = t[~keyed & ~pd.MultiIndex.from_frame(t[SAME]).isin(seen)]
    p = p.sort_values(["entry_utc", "row", "N", "attempt"]).drop_duplicates(SAME).iloc[::3].copy()
    p.insert(0, "name", [f"B{i + 1:02d}" for i in range(len(p))])
    return p


def panel(ax, f, width, q, sg, title, lines=(), band=None, box=None, fit=None):
    assert len(f) and (f.index + width <= q.entry_utc).all(), (q.name, title, f.index[-1], q.entry_utc)
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    for key, color, lw, label in lines:
        ax.plot(x, f[key].to_numpy(), color=color, lw=lw, zorder=4, label=label)
    entry = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    levels = [(q.entry_price, "black", "-", f"{entry} {q.entry_price:.3f}"),
              (q.target, "#008a2e", "--", f"利確 {q.target:.3f}"),
              (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}")]
    lo = min(l.min(), *(v[0] for v in levels))
    hi = max(h.max(), *(v[0] for v in levels))
    if band is not None:
        up, dn = f[band[0]].to_numpy(), f[band[1]].to_numpy()
        lo, hi = min(lo, np.nanmin(dn)), max(hi, np.nanmax(up))
    # fit: 利確の線で縦を引き伸ばさない(True=常に / "far"=遠い時だけ)。足+入る+損切りに合わせる
    if fit:
        base = [l.min(), h.max(), q.entry_price, q.stop_price]
        if band is not None:
            base += [np.nanmin(f[band[1]].to_numpy()), np.nanmax(f[band[0]].to_numpy())]
        nlo, nhi = min(base), max(base)
        if fit is True or hi - lo > 1.3 * (nhi - nlo):
            lo, hi = nlo, nhi
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    if not lo <= q.target <= hi:
        up_side = q.target > hi
        # 注記の箱が足に重ならないように、その側を少し空ける
        lo, hi = (lo, hi + (hi - lo) * .12) if up_side else (lo - (hi - lo) * .12, hi)
        ax.set_ylim(lo, hi)
        ax.text(.008 if up_side else .992, .95 if up_side else .05,
                f"利確まで {q.target_pips:.1f} pips {'↑' if up_side else '↓'}(利確 {q.target:.3f} は図の外)",
                color="#008a2e", fontsize=10, ha="left" if up_side else "right", va="top" if up_side else "bottom",
                transform=ax.transAxes, zorder=10, bbox=dict(fc="white", ec="#008a2e", alpha=.9))
        levels = [v for v in levels if v[0] != q.target]
    ax.set_ylim(lo, hi)
    ax.set_xlim(-n * .01 - 1, n + 1)
    for val, color, ls, text in levels:
        ax.axhline(val, color=color, ls=ls, lw=1.2, zorder=2)
        ax.text(1.005, (val - lo) / (hi - lo), text, color=color, fontsize=9, va="center", transform=ax.transAxes)
    if box is not None:  # 抜いた直前 12 本の高値(安値)
        level, first, sig = box
        a, b = f.index.get_loc(first), f.index.get_loc(sig)
        ax.axvspan(a - .5, b - .5, color="#f0e0a0", alpha=.45, zorder=0)
        ax.hlines(level, a - .5, b + .5, colors="#8030a0", lw=2, zorder=5,
                  label=f"直前12本の{'高値' if sg > 0 else '安値'} {level:.3f}")
    # 右端の足(入る時刻までに終わった最後の足)の上に印を置く
    ax.plot(n - 1, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=8, label=entry)
    ax.legend(loc="best", fontsize=8, framealpha=.8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(f"{title}  右端の足の終わり {f.index[-1] + width:%m-%d %H:%M}", fontsize=10, loc="left")


def draw(q, bars):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    h4, h1, five, one = bars["Bid", "4h"], bars["Bid", "60min"], bars[s, "5min"], bars[s, "1min"]
    done = lambda f, w: f[f.index + w <= q.entry_utc]
    sig = q.entry_utc - 5 * M
    i = five.index.get_loc(sig)
    prev = five.iloc[i - 12:i]
    box = (prev.High.max() if sg > 0 else prev.Low.min(), prev.index[0], sig)
    fig = plt.figure(figsize=(16, 18), dpi=100)

    panel(fig.add_axes([.05, .755, .83, .18]), done(h4, 240 * M).iloc[-60:], 240 * M, q, sg,
          "4時間足(Bid)60本(時刻は UTC)", lines=[("sma", "#e09000", 1.3, "SMA20")])
    panel(fig.add_axes([.05, .525, .83, .195]), done(h1, 60 * M).iloc[-96:], 60 * M, q, sg,
          "60分足(Bid)約4日(96本)ボリンジャー20・2σ",
          lines=[("sma", "#e09000", 1.2, "中心(20本)"), ("up", "#808080", 1, "±2σ"), ("dn", "#808080", 1, None)],
          band=("up", "dn"), fit="far")
    f = done(five, 5 * M)
    f = f[f.index >= min(q.entry_utc - pd.Timedelta("4h"), prev.index[0])]
    panel(fig.add_axes([.05, .28, .83, .21]), f, 5 * M, q, sg, f"5分足({s})直近4時間。黄色=直前12本", box=box, fit=True)
    f = done(one, M)
    f = f[f.index >= q.entry_utc - 90 * M]
    panel(fig.add_axes([.05, .035, .83, .21]), f, M, q, sg, f"1分足({s})直近90分", fit=True)

    ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
    fig.text(.05, .979, f"{q.name}  {q.side}  損切り {q.stop_pips:.1f} pips / 利確 {q.target_pips:.1f} pips / "
                        f"{q.rr:.2f} 倍  待ち {int(q.wait_min)} 分", fontsize=14)
    fig.text(.05, .960, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target) + "  [実験・AIの仮定・売買未使用]",
             fontsize=11 if ok else 15, color="black" if ok else "#d00000")
    path = DOC / f"{q.name}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = load()
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
    bars = {}
    for s in ("Bid", "Ask"):
        one = m1[[s + k for k in agg]].set_axis(list(agg), axis=1)
        bars[s, "1min"] = one
        for r in ("5min", "60min", "4h"):
            bars[s, r] = one.resample(r).agg(agg).dropna()
    for r in ("60min", "4h"):
        f = bars["Bid", r]
        f["sma"] = f.Close.rolling(20).mean()
        sd = f.Close.rolling(20).std(ddof=0)
        f["up"], f["dn"] = f.sma + 2 * sd, f.sma - 2 * sd
    for q in p.iloc[a:b].itertuples(index=False):
        draw(q, bars)
    p[["name", "row", "N", "attempt", "side", "entry_utc"]].to_csv(TAB / "dride36_key.csv", index=False)
    files = list(DOC.glob("B*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
