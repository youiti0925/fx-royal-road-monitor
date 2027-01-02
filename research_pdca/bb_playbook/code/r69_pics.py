"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 69 回の伏せた絵:入る時刻より後は何も描かない。日付・値段は出さない(縦は入る値段からの pips)。
上:5 分足(入る前 6 時間)、下:60 分足と SMA20(入る前 3 日)。
  python -B research_pdca/bb_playbook/code/r69_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
import r69_cols as K                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402
from matplotlib.ticker import FuncFormatter                                  # noqa: E402

plt, Image, TAB = D.plt, D.Image, K.TAB
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r69"
H1, MI = K.H1, K.MI


def closed(f, t, span, width):
    """入る前 span の間に始まり、t までに終わった足だけ。"""
    f = f[(f.index >= t - span) & (f.index + width <= t)]
    assert len(f) and f.index[-1] + width <= t
    return f


def panel(ax, f, q, sg, ticks, title):
    n = len(f)
    D.candles(ax, np.arange(n), f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    lo = min(f.l.min(), q.entry_price, q.stop_price)
    hi = max(f.h.max(), q.entry_price, q.stop_price)
    pad = (hi - lo) * .09
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n / .75)
    if "sma" in f:
        ax.plot(np.arange(n), f.sma.values, color="#3060c0", lw=1.2)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    for val, color, style, text, va in (
            (q.entry_price, "#0050d0", "-", enter, "bottom" if sg > 0 else "top"),
            (q.stop_price, "#d00000", "--", "損切り", "top" if sg > 0 else "bottom")):
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.04, val, text, color=color, fontsize=11, va=va, zorder=7)
    ax.plot(n, q.entry_price, marker="^" if sg > 0 else "v", ms=12, color="#0050d0", mec="black", ls="", zorder=8)
    ax.set_xticks([i for i, _ in ticks], [s for _, s in ticks], fontsize=10)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{round((v - q.entry_price) * 100):+d}"))
    ax.set_ylabel("入る値段からの pips", fontsize=10)
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = K.R.Ctx()
    d = K.table()
    key = pd.read_csv(TAB / "r69_key.csv", comment="#")
    s = key.merge(d, on=K.KEYS, validate="one_to_one")
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    for num, q in enumerate(s.itertuples(index=False), 1):
        if not a <= num <= b:
            continue
        sg = 1 if q.side.lower() == "buy" else -1
        f5 = closed(c.m5[sg], q.t, 6 * H1, 5 * MI)
        f60 = closed(c.h1[sg], q.t, pd.Timedelta(days=3), H1)
        t5 = [(i, f"{t:%H:%M}") for i, t in enumerate(f5.index) if t.minute == 0]
        pos = {}
        for k in (3, 2, 1):                       # 土日で重なる時は近い方の名前を残す
            pos[int(f60.index.searchsorted(q.t - pd.Timedelta(days=k)))] = f"-{k}日"
        t60 = sorted((i, v) for i, v in pos.items() if i < len(f60))
        rr = (q.target - q.entry_price) * sg * 100 / q.stop_pips
        fig = plt.figure(figsize=(16, 13), dpi=100)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.06, .975, f"{q.name}  {'買い' if sg > 0 else '売り'}  損切り {q.stop_pips:.1f} pips  利確 "
                            f"{(q.target - q.entry_price) * sg * 100:.1f} pips  倍率 {rr:.2f}", fontsize=16, va="center")
        fig.text(.06, .95, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target), fontsize=11,
                 va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
        panel(axes[0], f5, q, sg, t5, "5分足")
        panel(axes[1], f60, q, sg, t60, "60分足 + SMA20(青い線)")
        path = DOC / f"{q.name}.png"
        fig.savefig(path, metadata={"Software": None})
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
    print("set", len(s), "drawn", a, b, "pngs", len(list(DOC.glob("X*.png"))))


if __name__ == "__main__":
    main()
