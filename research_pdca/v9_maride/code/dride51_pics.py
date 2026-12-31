"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride51_timeexit.csv の X=0.3・T=30・reason=time_exit を entry_utc 順に k 個おき(約 36 枚)に描く。
後から見る絵(入った後と結果が見える): 5 分足は入る 6 時間前から 8 時間後、1 分足は 30 分前から 90 分後。
  python -B research_pdca/v9_maride/code/dride51_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import picture_gate  # noqa: E402
import dride41_pics as base  # noqa: E402  (matplotlib の設定と load)

plt, Image, AGG = base.plt, base.Image, base.AGG
DOC = ROOT / "docs/research/v9_maride/dride51"
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
X, T = 0.3, 30
M = pd.Timedelta("1min")


def select():
    d = pd.read_csv(base.TAB / "dride51_timeexit.csv", comment="#", parse_dates=["entry_utc", "out_utc"])
    d = d[(d.X == X) & (d["T"] == T) & (d.reason == "time_exit")].sort_values(["entry_utc", "row", "N"])
    k = max(round(len(d) / 36), 1)
    p = d.iloc[::k]
    t = pd.read_csv(base.TAB / "dride41_entries.csv", comment="#", parse_dates=["entry_utc"],
                    usecols=KEY + ["entry_price", "stop_price", "stop_pips", "target_price", "target_pips", "rr"])
    p = p.merge(t, on=KEY, how="left", validate="one_to_one")
    assert p.stop_price.notna().all()
    p.insert(0, "name", [f"Z{i + 1:02d}" for i in range(len(p))])
    print("pool", len(d), "every", k, "->", len(p))
    return p


def panel(ax, f, q, title, step):
    """step = 足の長さ。f の index は足の始め。"""
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    sg = 1 if q.side == "BUY" else -1
    need = sg * q.entry_price + X * q.stop_pips * .01
    level = sg * need
    lo = min(l.min(), q.entry_price, q.stop_price, q.target_price)
    hi = max(h.max(), q.entry_price, q.stop_price, q.target_price)
    span = hi - lo
    lo, hi = lo - span * .08, hi + span * .08
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 1.2)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target_price)
    levels = [(q.entry_price, "black", "-", 1.3, f"{enter} {q.entry_price:.3f}"),
              (level, "#c06000", ":", 1.0, f"確かめの値段 {level:.3f}"),
              (q.stop_price, "#d00000", "--", 1.3, f"損切り {q.stop_price:.3f}"),
              (q.target_price, "#008a2e", "--", 1.3, f"利確 {q.target_price:.3f}")]
    last = -1
    for val, color, ls, lw, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
        last = max((val - lo) / (hi - lo), last + .065)
        ax.text(1.005, last, text, color=color, fontsize=10, va="center", transform=ax.transAxes)

    def at(start):
        return f.index.searchsorted(start, side="right") - 1

    i = at(q.entry_utc - M)
    ax.plot(i, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=8)
    ax.axvline(i + .5, color="black", lw=.8, ls=":", zorder=1)
    j = at(q.out_utc)
    if q.out_utc < f.index[-1] + step:
        ax.plot(j, q.out_price, marker="X", ms=12, color="#8030a0", mec="white", ls="", zorder=9)
        ax.annotate(f"時間で降りる {q.real_pips:+.1f} pips", (j, q.out_price), xytext=(8, -18 * sg),
                    textcoords="offset points", color="#8030a0", fontsize=11, zorder=9,
                    bbox=dict(fc="white", ec="#8030a0", alpha=.85, pad=2))
    ticks = [k for k, t in enumerate(f.index) if (t.minute == 0 if step > M else t.minute % 10 == 0)]
    if step > M:
        ticks = ticks[::2]
    ax.set_xticks(ticks, [f"{f.index[k]:%H:%M}" for k in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")


def draw(q, m1):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    h = pd.Timedelta("1h")
    one = m1.iloc[m1.index.searchsorted(q.entry_utc - 6 * h):m1.index.searchsorted(q.entry_utc + 8 * h)]
    one = one[[s + k for k in AGG]].set_axis(list(AGG), axis=1)
    five = one.resample("5min").agg(AGG).dropna()
    near = one[(one.index >= q.entry_utc - 30 * M) & (one.index < q.entry_utc + 90 * M)]
    fig = plt.figure(figsize=(15, 11), dpi=90)
    panel(fig.add_axes([.06, .50, .81, .39]), five, q, f"5分足 {s} 入る6時間前から8時間後(時刻 UTC)", 5 * M)
    panel(fig.add_axes([.06, .055, .81, .39]), near, q, f"1分足 {s} 入る30分前から90分後(時刻 UTC)", M)
    ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target_price)[0]
    fig.text(.06, .968, f"{q.name_}  {'買い' if sg > 0 else '売り'}   損切り {q.stop_pips:.1f} pips   "
                        f"利確 {q.target_pips:.1f} pips   倍率 {q.rr:.2f}   "
                        f"{T}分で時間切れ {q.real_pips:+.1f} pips", fontsize=16)
    fig.text(.06, .938, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target_price)
             + f"  [実験・AIの仮定・売買未使用]  後から見る絵(入った後が見える)。確かめ = 終値が損切り幅の {X} 倍",
             fontsize=12, color="black" if ok else "#d00000")
    path = DOC / f"{q.name_}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000, (q.name_, path.stat().st_size)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = base.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        draw(q, m1)
    with open(base.TAB / "dride51_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. AFTER-THE-FACT pictures (result visible). X=0.3, T=30, "
                 "reason=time_exit rows of dride51_timeexit.csv in entry_utc order, every k-th (about 36). "
                 "Join on row,N,rng_rule,side,entry_utc,X,T.\n")
        p[["name"] + KEY + ["X", "T"]].to_csv(fh, index=False)
    files = list(DOC.glob("Z*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
