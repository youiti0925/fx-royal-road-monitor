"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 73 回の絵(T=30 だけ):2 本目のある回を元の entry_utc 順に並べ、i*n//24 で 24 枚(結果は見ずに選ぶ)。
入り直した足より後は何も描かない。日付は出さない。勝ち負けは書かない。
  python -B research_pdca/bb_playbook/code/r73_pics.py [開始 終了]"""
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
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r73"
T, N = 30, 24


def legs():
    o = pd.read_csv(TAB / "r73_reentry.csv", comment="#")
    return o[o["T"] == T]


def keys():
    s = legs()
    s = s[s.leg == 2].copy()
    s["t"] = pd.to_datetime(s.entry_utc)
    s = s.sort_values(["t", "row"], kind="stable")
    sel = s.iloc[(np.arange(N) * len(s)) // N]
    key = sel[K.KEYS].copy()
    key.insert(0, "name", [f"B{i:02d}" for i in range(1, N + 1)])
    with open(TAB / "r73_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. T=30 entries of r73_reentry.csv that have a leg 2, "
                 "entry_utc order, index i*n//24. Results are not used to choose.\n")
        key.to_csv(fh, index=False)
    print("with_leg2", len(s), "pictures", len(sel))


def panel(ax, f, a, b, sg, ticks, title, x1, x_out, x2):
    """a = 1 本目、b = 2 本目。利確は線にせず端に書く。"""
    n = len(f)
    D.candles(ax, np.arange(n), f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    lo = min(f.l.min(), a.leg_entry_price, b.leg_stop_price)
    hi = max(f.h.max(), a.leg_entry_price, b.leg_stop_price)
    pad = (hi - lo) * .09
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n / .72)
    enter = picture_gate.entry_label(sg, b.leg_entry_price, b.leg_stop_price, b.target)
    for val, color, style, text, va in (
            (b.leg_entry_price, "#0050d0", "-", f"入り直し:{enter}", "bottom" if sg > 0 else "top"),
            (b.leg_stop_price, "#d00000", "--", "入り直しの損切り", "top" if sg > 0 else "bottom")):
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.04, val, text, color=color, fontsize=11, va=va, zorder=7)
    gain = (b.target - b.leg_entry_price) * sg * 100
    ax.text(.995, .985 if sg > 0 else .015,
            f"利確は{'この上' if sg > 0 else 'この下'}(入り直しから +{gain:.1f} pips)",
            transform=ax.transAxes, ha="right", va="top" if sg > 0 else "bottom", color="#008000", fontsize=12)
    mark = "^" if sg > 0 else "v"
    for x, price, shape, color, text, dy in (
            (x1, a.leg_entry_price, mark, "#888888", "1回目の入り", -22 if sg > 0 else 14),
            (x_out, a.leg_out_price, "s", "#ffcc00", "勢いが出ず出た", 14 if sg > 0 else -22),
            (x2, b.leg_entry_price, mark, "#0050d0", "入り直し", -22 if sg > 0 else 14)):
        ax.plot(x, price, marker=shape, ms=11, color=color, mec="black", ls="", zorder=8)
        ax.annotate(text, (x, price), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=10,
                    zorder=9, bbox=dict(boxstyle="square,pad=.1", fc="white", ec="none", alpha=.75))
    ax.set_xticks([i for i, _ in ticks], [s for _, s in ticks], fontsize=10)
    ax.yaxis.set_major_formatter(P.FuncFormatter(lambda v, _: f"{round((v - b.leg_entry_price) * 100):+d}"))
    ax.set_ylabel("入り直しの値段からの pips", fontsize=10)
    ax.set_title(title, fontsize=11)


def bars(m1, rule):
    return m1.resample(rule).agg(dict(o="first", h="max", l="min", c="last")).dropna()


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = K.R.Ctx()
    keys()
    key = pd.read_csv(TAB / "r73_key.csv", comment="#")
    all_legs = legs().set_index(K.KEYS + ["leg"]).sort_index()
    a0, b0 = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(key))
    for num, q in enumerate(key.itertuples(index=False), 1):
        if not a0 <= num <= b0:
            continue
        k = tuple(getattr(q, x) for x in K.KEYS)
        a, b = all_legs.loc[k + (1,)], all_legs.loc[k + (2,)]
        sg = 1 if q.side.lower() == "buy" else -1
        t = pd.Timestamp(q.entry_utc)
        cut, out = pd.Timestamp(b.leg_entry_utc), pd.Timestamp(a.leg_out_utc)
        m1 = c.px[sg].iloc[c.at(t - pd.Timedelta(days=10)):c.at(cut)]      # 入り直しの足より先は切ってから足を作る
        assert m1.index[-1] == cut - MI and abs(m1.c.iloc[-1] - b.leg_entry_price) < 2e-5
        f5, f60 = bars(m1, "5min"), bars(m1, "60min")
        f5 = f5[f5.index >= (t - 2 * H1).floor("5min")]
        f60 = f60[f60.index >= t - pd.Timedelta(days=3)]
        place = lambda f, x: int(f.index.searchsorted(x, side="right")) - 1
        step = max(1, int(np.ceil((cut - f5.index[0]) / H1 / 12)))         # 時刻の目盛りは 12 個くらいまで
        hours = [(i, x) for i, x in enumerate(f5.index) if x.minute == 0]
        t5 = [(i, f"{x:%H:%M}") for i, x in hours[::step]]
        pos = {}
        for d in (3, 2, 1):
            pos[int(f60.index.searchsorted(t - pd.Timedelta(days=d)))] = f"-{d}日"
        pos[place(f60, t)] = "1回目"
        t60 = sorted((i, v) for i, v in pos.items() if i < len(f60))
        fig = plt.figure(figsize=(16, 13), dpi=100)
        ok = picture_gate.check(sg, b.leg_entry_price, b.leg_stop_price, b.target)[0]
        wait = int((cut - out).total_seconds() // 60)
        fig.text(.06, .975, f"{q.name}  {'買い' if sg > 0 else '売り'}  入り直し(2回目)  損切り {b.leg_stop_pips:.1f} pips"
                            f"  利確まで {(b.target - b.leg_entry_price) * sg * 100:.1f} pips", fontsize=16, va="center")
        fig.text(.06, .95, picture_gate.headline(sg, b.leg_entry_price, b.leg_stop_price, b.target)
                 + f"   出てから {wait} 分後に入り直し。入り直した足より後は描かない", fontsize=11, va="center",
                 color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
        for ax, f, ticks, title in ((axes[0], f5, t5, "5分足(1回目の2時間前から、入り直しまで)"),
                                    (axes[1], f60, t60, "60分足(1回目の3日前から、入り直しまで)")):
            panel(ax, f, a, b, sg, ticks, title, place(f, t), place(f, out), len(f) - 1)
        path = DOC / f"{q.name}.png"
        fig.savefig(path, metadata={"Software": None})
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
    pngs = list(DOC.glob("B*.png"))
    print("set", len(key), "drawn", a0, b0, "pngs", len(pngs), "max_bytes", max(p.stat().st_size for p in pngs))


if __name__ == "__main__":
    main()
