"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 75 回の絵:+1R に届いた後に負けた回のうち r72_key に無いもの。形は r72_pics.py と同じ(上=細かい足、下=60 分足)で、
出た後 60 分(早く出た時は入った後 120 分)まで描き、+1R・+2R の線、いちばん伸びた所、出た所を足す。日付は出さない。
  python -B research_pdca/bb_playbook/code/r75_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r69_pics as P                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image, D, K, TAB, H1, MI = P.plt, P.Image, P.D, P.K, P.TAB, P.H1, P.MI
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r75"


def keys():
    """損の回は r75_giveback の orig_out_pips <= 0。entry_utc 順に D01..。"""
    d = pd.read_csv(TAB / "r75_giveback.csv", comment="#")
    seen = pd.read_csv(TAB / "r72_key.csv", comment="#")[K.KEYS]
    d = d[d.orig_out_pips <= 0].merge(seen, on=K.KEYS, how="left", indicator=True, validate="one_to_one")
    d = d[d._merge == "left_only"].copy()
    d["t"] = pd.to_datetime(d.entry_utc)
    d = d.sort_values(["t", "row"], kind="stable")
    key = d[K.KEYS].copy()
    key.insert(0, "name", [f"D{i:02d}" for i in range(1, len(key) + 1)])
    with open(TAB / "r75_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Rows of r75_giveback.csv whose original exit is a loss "
                 "and which are not in r72_key.csv, entry_utc order.\n")
        key.to_csv(fh, index=False)


def bars(m1, rule):
    return m1.resample(rule).agg(dict(o="first", h="max", l="min", c="last")).dropna()


def panel(ax, f, q, sg, ticks, title, place, keep):
    n = len(f)
    D.candles(ax, np.arange(n), f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    r1 = q.entry_price + sg * q.stop_pips / 100
    r2 = q.entry_price + sg * 2 * q.stop_pips / 100
    top = q.entry_price + sg * q.peak_r * q.stop_pips / 100
    lo = min(f.l.min(), q.entry_price, q.stop_price, r2)
    hi = max(f.h.max(), q.entry_price, q.stop_price, r2)
    base = hi - lo
    wide = max(hi, q.target) - min(lo, q.target)
    show = not keep or wide <= base * 2.5
    if show:
        lo, hi = min(lo, q.target), max(hi, q.target)
    pad = (hi - lo) * .09
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n / .78)
    if "sma" in f:
        ax.plot(np.arange(n), f.sma.values, color="#3060c0", lw=1.2)
    lines = [(q.entry_price, "#0050d0", "-", picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target),
              "bottom" if sg > 0 else "top", 1.02),
             (q.stop_price, "#d00000", "--", "損切り", "top" if sg > 0 else "bottom", 1.02),
             (r1, "#e07000", ":", "+1R", "center", 1.16),
             (r2, "#8000c0", ":", "+2R", "center", 1.16)]
    if show:
        lines.append((q.target, "#008000", "--", "利確", "center", 1.02))
    else:
        gain = (q.target - q.entry_price) * sg * 100
        ax.text(.995, .985 if sg > 0 else .015, f"利確は{'この上' if sg > 0 else 'この下'}(+{gain:.1f} pips)",
                transform=ax.transAxes, ha="right", va="top" if sg > 0 else "bottom", color="#008000", fontsize=12)
    for val, color, style, text, va, x in lines:
        ax.axhline(val, color=color, ls=style, lw=1.2, zorder=2)
        ax.text(n * x, val, text, color=color, fontsize=11, va=va, zorder=7)
    x_in, x_top, x_out = place(q.t), place(q.t + int(q.peak_min) * MI), place(q.t + int(q.min_to_exit) * MI)
    ax.axvline(x_in - .5, color="#0050d0", ls=":", lw=1.1, zorder=2)
    ax.plot(x_in, q.entry_price, marker="^" if sg > 0 else "v", ms=12, color="#0050d0", mec="black", ls="", zorder=8)
    ax.plot(x_top, top, marker="*", ms=17, color="#ff40ff", mec="black", ls="", zorder=9)
    ax.annotate("いちばん伸びた所", (x_top, top), xytext=(0, 11 if sg > 0 else -20), textcoords="offset points",
                ha="center", fontsize=10, color="#a000a0", zorder=9)
    ax.plot(x_out, q.out_price, marker="X", ms=13, color="#ffcc00", mec="black", ls="", zorder=9)
    ax.annotate("出た所(損切り)", (x_out, q.out_price), xytext=(0, -20 if sg > 0 else 12),
                textcoords="offset points", ha="center", fontsize=10, color="#d00000", zorder=9)
    ax.set_xticks([i for i, _ in ticks], [s for _, s in ticks], fontsize=10)
    ax.yaxis.set_major_formatter(P.FuncFormatter(lambda v, _: f"{round((v - q.entry_price) * 100):+d}"))
    ax.set_ylabel("入る値段からの pips", fontsize=10)
    ax.set_title(title, fontsize=11)


def placer(f):
    return lambda t: int(f.index.searchsorted(t, side="right")) - 1


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = K.R.Ctx()
    keys()
    g = pd.read_csv(TAB / "r75_giveback.csv", comment="#")
    g = g[K.KEYS + ["peak_r", "peak_min", "min_to_exit", "out_price"]]
    s = pd.read_csv(TAB / "r75_key.csv", comment="#").merge(K.table(), on=K.KEYS, validate="one_to_one")
    s = s.merge(g, on=K.KEYS, validate="one_to_one")
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    for num, q in enumerate(s.itertuples(index=False), 1):
        if not a <= num <= b:
            continue
        sg = 1 if q.side.lower() == "buy" else -1
        cut = q.t + max(120, int(q.min_to_exit) + 61) * MI
        m1 = c.px[sg].iloc[c.at(q.t - pd.Timedelta(days=10)):c.at(cut)]      # 描く所より先は切ってから足を作る
        assert m1.index[-1] < cut
        for rule, label in (("5min", "5分足"), ("15min", "15分足"), ("30min", "30分足"), ("60min", "60分足")):
            fu = bars(m1, rule)
            fu = fu[fu.index >= q.t - 6 * H1]
            if len(fu) <= 360:
                break
        f60 = bars(m1, "60min")
        f60["sma"] = f60.c.rolling(20).mean()
        f60 = f60[f60.index >= q.t - pd.Timedelta(days=3)]
        # 上の足の目盛り:入った時からの時間(足の本数の上で。土日は詰まる)
        hours = (cut - q.t) / H1 + 6
        step = next(h for h in (1, 2, 4, 6, 12, 24, 48) if hours / h <= 14)
        tu = {}
        for k in range(-(6 // step), int(hours / step) + 1):
            t = q.t + k * step * H1
            if fu.index[0] <= t <= fu.index[-1]:
                tu[int(fu.index.searchsorted(t))] = "入り" if k == 0 else f"{k * step:+d}h"
        days = {}
        for k in range(-3, 12):
            t = q.t + pd.Timedelta(days=k)
            if k >= -3 and t <= f60.index[-1]:
                days[int(f60.index.searchsorted(t))] = "入り" if k == 0 else f"{k:+d}日"
        rr = (q.target - q.entry_price) * sg * 100 / q.stop_pips
        fig = plt.figure(figsize=(16, 13), dpi=100)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.06, .975, f"{q.name}  {'買い' if sg > 0 else '売り'}  損切り {q.stop_pips:.1f} pips  利確 "
                            f"{(q.target - q.entry_price) * sg * 100:.1f} pips  倍率 {rr:.2f}    いちばん伸びた所 "
                            f"+{q.peak_r:.2f}R({int(q.peak_min)} 分後)  出た所 {int(q.min_to_exit)} 分後",
                 fontsize=15, va="center")
        fig.text(.06, .95, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
                 + "   点線(縦)=入った時。R=損切りの幅", fontsize=11, va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
        panel(axes[0], fu, q, sg, sorted(tu.items()), label, placer(fu), True)
        panel(axes[1], f60, q, sg, sorted(days.items()), "60分足 + SMA20(青い線)", placer(f60), False)
        path = DOC / f"{q.name}.png"
        fig.savefig(path, metadata={"Software": None})
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
        print(q.name, label, len(fu), path.stat().st_size)
    pngs = list(DOC.glob("D*.png"))
    print("set", len(s), "drawn", a, b, "pngs", len(pngs), "max_bytes", max(p.stat().st_size for p in pngs))


if __name__ == "__main__":
    main()
