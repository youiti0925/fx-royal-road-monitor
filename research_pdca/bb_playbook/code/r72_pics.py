"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 72 回の絵:r71_turn の turn_a=yes から 48 枚。形は r70_pics.py と同じで、入った後 120 分まで描く。
日付は出さない。題に勝ち負けは書かない。
  python -B research_pdca/bb_playbook/code/r72_pics.py [開始 終了]"""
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
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r72"
AFTER = 120 * MI


def keys():
    """勝ち負け(r68_all の動かさない形 out_price)はここで選ぶためだけに使う。"""
    d = pd.read_csv(TAB / "r68_all.csv", comment="#")
    turn = pd.read_csv(TAB / "r71_turn.csv", comment="#", usecols=K.KEYS + ["turn_a"])
    d = d.merge(turn, on=K.KEYS, validate="one_to_one")
    d = d[d.turn_a == "yes"].copy()
    d["t"] = pd.to_datetime(d.entry_utc)
    d = d.sort_values(["t", "row"], kind="stable")
    won = (d.out_price - d.entry_price) * np.where(d.side.str.lower() == "buy", 1, -1) > 0
    win, lose = d[won], d[~won]
    pick = lose.iloc[(np.arange(26) * len(lose)) // 26]
    sel = pd.concat([win, pick]).sort_values(["t", "row"], kind="stable")
    sel = sel.iloc[np.random.RandomState(72).permutation(len(sel))]
    key = sel[K.KEYS].copy()
    key.insert(0, "name", [f"A{i:02d}" for i in range(1, len(sel) + 1)])
    with open(TAB / "r72_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. From r71_turn turn_a=yes: all rows whose unmoved exit "
                 "(r68_all out_price) is a gain, plus 26 of the others (entry_utc order, index i*n//26), shuffled "
                 "together by numpy RandomState(72).\n")
        key.to_csv(fh, index=False)
    print("turn_a_yes", len(d), "wins", len(win), "losses", len(lose), "picked_losses", len(pick), "pictures", len(sel))


def panel(ax, f, q, sg, ticks, title, x_in, x_stop, keep):
    """keep: 利確が遠すぎて足がつぶれる時は、線の代わりに端に書く(5 分足だけ)。"""
    n = len(f)
    D.candles(ax, np.arange(n), f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    lo = min(f.l.min(), q.entry_price, q.stop_price)
    hi = max(f.h.max(), q.entry_price, q.stop_price)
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
    gain = (q.target - q.entry_price) * sg * 100
    lines = [(q.entry_price, "#0050d0", "-", picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target),
              "bottom" if sg > 0 else "top"),
             (q.stop_price, "#d00000", "--", "損切り", "top" if sg > 0 else "bottom")]
    if show:
        lines.append((q.target, "#008000", "--", "利確", "center"))
    else:
        ax.text(.995, .985 if sg > 0 else .015, f"利確は{'この上' if sg > 0 else 'この下'}(+{gain:.1f} pips)",
                transform=ax.transAxes, ha="right", va="top" if sg > 0 else "bottom", color="#008000", fontsize=12)
    for val, color, style, text, va in lines:
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.04, val, text, color=color, fontsize=11, va=va, zorder=7)
    ax.axvline(x_in - .5, color="#0050d0", ls=":", lw=1.1, zorder=2)
    ax.plot(x_in, q.entry_price, marker="^" if sg > 0 else "v", ms=12, color="#0050d0", mec="black", ls="", zorder=8)
    if x_stop is not None:
        ax.plot(x_stop, q.stop_price, marker="X", ms=13, color="#ffcc00", mec="black", ls="", zorder=9)
        ax.annotate("損切りに当たった", (x_stop, q.stop_price), xytext=(0, -20 if sg > 0 else 12),
                    textcoords="offset points", ha="center", fontsize=10, color="#d00000", zorder=9)
    ax.set_xticks([i for i, _ in ticks], [s for _, s in ticks], fontsize=10)
    ax.yaxis.set_major_formatter(P.FuncFormatter(lambda v, _: f"{round((v - q.entry_price) * 100):+d}"))
    ax.set_ylabel("入る値段からの pips", fontsize=10)
    ax.set_title(title, fontsize=11)


def bars(m1, rule):
    return m1.resample(rule).agg(dict(o="first", h="max", l="min", c="last")).dropna()


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = K.R.Ctx()
    keys()
    s = pd.read_csv(TAB / "r72_key.csv", comment="#").merge(K.table(), on=K.KEYS, validate="one_to_one")
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    for num, q in enumerate(s.itertuples(index=False), 1):
        if not a <= num <= b:
            continue
        sg = 1 if q.side.lower() == "buy" else -1
        cut = q.t + AFTER
        m1 = c.px[sg].iloc[c.at(q.t - pd.Timedelta(days=10)):c.at(cut)]     # 120 分より先は切ってから足を作る
        assert m1.index[-1] < cut
        f5, f60 = bars(m1, "5min"), bars(m1, "60min")
        f60["sma"] = f60.c.rolling(20).mean()
        f5 = f5[f5.index >= q.t - 6 * H1]
        f60 = f60[f60.index >= q.t - pd.Timedelta(days=3)]
        after = m1[m1.index >= q.t]
        hit = after[(after.l <= q.stop_price) if sg > 0 else (after.h >= q.stop_price)]
        place = lambda f, t: int(f.index.searchsorted(t, side="right")) - 1
        t5 = [(i, f"{t:%H:%M}") for i, t in enumerate(f5.index) if t.minute == 0]
        pos = {}
        for k in (3, 2, 1):
            pos[int(f60.index.searchsorted(q.t - pd.Timedelta(days=k)))] = f"-{k}日"
        t60 = sorted((i, v) for i, v in pos.items() if i < len(f60))
        rr = (q.target - q.entry_price) * sg * 100 / q.stop_pips
        fig = plt.figure(figsize=(16, 13), dpi=100)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.06, .975, f"{q.name}  {'買い' if sg > 0 else '売り'}  損切り {q.stop_pips:.1f} pips  利確 "
                            f"{(q.target - q.entry_price) * sg * 100:.1f} pips  倍率 {rr:.2f}", fontsize=16, va="center")
        fig.text(.06, .95, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
                 + "   点線=入った時。入った後 120 分まで描く", fontsize=11, va="center",
                 color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
        for ax, f, ticks, title, keep in ((axes[0], f5, t5, "5分足", True),
                                          (axes[1], f60, t60, "60分足 + SMA20(青い線)", False)):
            panel(ax, f, q, sg, ticks, title, place(f, q.t),
                  place(f, hit.index[0]) if len(hit) else None, keep)
        path = DOC / f"{q.name}.png"
        fig.savefig(path, metadata={"Software": None})
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
    pngs = list(DOC.glob("A*.png"))
    print("set", len(s), "drawn", a, b, "pngs", len(pngs), "max_bytes", max(p.stat().st_size for p in pngs))


if __name__ == "__main__":
    main()
