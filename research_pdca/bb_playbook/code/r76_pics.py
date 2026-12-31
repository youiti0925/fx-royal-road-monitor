"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 76 回の絵(X=1.5 だけ):r76_reentry の 2 本目以降で rr_ok=yes の回。48 を超える時は leg_entry_utc 順に 1 つおき
(結果は見ずに選ぶ)。入り直した足より後は何も描かない。日付は出さない。勝ち負けは書かない。
  python -B research_pdca/bb_playbook/code/r76_pics.py [開始 終了]"""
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
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r76"
X = 1.5


def legs():
    o = pd.read_csv(TAB / "r76_reentry.csv", comment="#")
    return o[o.X == X]


def keys():
    s = legs()
    s = s[(s.leg >= 2) & (s.rr_ok == "yes")].copy()
    s["t"] = pd.to_datetime(s.leg_entry_utc)
    s = s.sort_values(["t", "row", "attempt", "leg"], kind="stable")
    sel = s.iloc[::2] if len(s) > 48 else s
    key = sel[K.KEYS + ["X", "leg"]].copy()
    key.insert(0, "name", [f"E{i:02d}" for i in range(1, len(sel) + 1)])
    with open(TAB / "r76_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. X=1.5 re-entry legs (leg>=2, rr_ok=yes) of "
                 "r76_reentry.csv in leg_entry_utc order; every 2nd if more than 48. Results are not used to choose.\n")
        key.to_csv(fh, index=False)
    print("reentry_rr_ok", len(s), "pictures", len(sel))


def panel(ax, f, rows, sg, ticks, title, place, keep):
    """rows = 1 本目から今の leg まで。keep: 利確が遠すぎて足がつぶれる時は、線の代わりに端に書く。"""
    a, prev, b = rows[0], rows[-2], rows[-1]
    n = len(f)
    D.candles(ax, np.arange(n), f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    lo = min(f.l.min(), a.leg_entry_price, b.leg_stop_price)
    hi = max(f.h.max(), a.leg_entry_price, b.leg_stop_price)
    base = hi - lo
    show = not keep or max(hi, b.target) - min(lo, b.target) <= base * 2.5
    if show:
        lo, hi = min(lo, b.target), max(hi, b.target)
    pad = (hi - lo) * .09
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n / .72)
    enter = picture_gate.entry_label(sg, b.leg_entry_price, b.leg_stop_price, b.target)
    lines = [(b.leg_entry_price, "#0050d0", "-", f"入り直し:{enter}", "bottom" if sg > 0 else "top"),
             (b.leg_stop_price, "#d00000", "--", "入り直しの損切り", "top" if sg > 0 else "bottom")]
    gain = (b.target - b.leg_entry_price) * sg * 100
    if show:
        lines.append((b.target, "#008000", "--", "利確", "center"))
    else:
        ax.text(.995, .985 if sg > 0 else .015,
                f"利確は{'この上' if sg > 0 else 'この下'}(入り直しから +{gain:.1f} pips)",
                transform=ax.transAxes, ha="right", va="top" if sg > 0 else "bottom", color="#008000", fontsize=12)
    for val, color, style, text, va in lines:
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.04, val, text, color=color, fontsize=11, va=va, zorder=7)
    mark = "^" if sg > 0 else "v"
    under, over = (-22, 14) if sg > 0 else (14, -22)
    marks = [(a.leg_entry_utc, a.leg_entry_price, mark, "#888888", "1回目の入り", under)]
    for r in rows[1:-1]:                                        # 前の入り直し
        marks.append((r.leg_entry_utc, r.leg_entry_price, mark, "#888888", f"{int(r.leg)}回目の入り", under))
    for r in rows[:-2]:                                         # それより前の出た所
        marks.append((r.leg_out_utc, r.leg_out_price, "s", "#dddddd", "", over))
    marks.append((prev.leg_out_utc, prev.leg_out_price, "s", "#ffcc00", "戻して出た", over))
    marks.append((b.leg_entry_utc, b.leg_entry_price, mark, "#0050d0", "入り直し", under))
    for when, price, shape, color, text, dy in marks:
        x = place(pd.Timestamp(when))
        ax.plot(x, price, marker=shape, ms=11, color=color, mec="black", ls="", zorder=8)
        if text:
            ax.annotate(text, (x, price), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=10,
                        zorder=9, bbox=dict(boxstyle="square,pad=.1", fc="white", ec="none", alpha=.75))
    ax.set_xticks([i for i, _ in ticks], [s for _, s in ticks], fontsize=10)
    ax.yaxis.set_major_formatter(P.FuncFormatter(lambda v, _: f"{round((v - b.leg_entry_price) * 100):+d}"))
    ax.set_ylabel("入り直しの値段からの pips", fontsize=10)
    ax.set_title(title, fontsize=11)


def bars(m1, rule):
    return m1.resample(rule).agg(dict(o="first", h="max", l="min", c="last")).dropna()


def placer(f, cut):
    """入り直し(cut)は最後の足の上に置く。"""
    return lambda t: len(f) - 1 if t >= cut else int(f.index.searchsorted(t, side="right")) - 1


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = K.R.Ctx()
    keys()
    key = pd.read_csv(TAB / "r76_key.csv", comment="#")
    all_legs = legs()
    a0, b0 = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(key))
    for num, q in enumerate(key.itertuples(index=False), 1):
        if not a0 <= num <= b0:
            continue
        m = np.logical_and.reduce([all_legs[x] == getattr(q, x) for x in K.KEYS]) & (all_legs.leg <= q.leg)
        rows = list(all_legs[m].sort_values("leg").itertuples(index=False))
        assert [r.leg for r in rows] == list(range(1, q.leg + 1))
        b = rows[-1]
        sg = 1 if q.side.lower() == "buy" else -1
        t, cut = pd.Timestamp(q.entry_utc), pd.Timestamp(b.leg_entry_utc)
        m1 = c.px[sg].iloc[c.at(t - pd.Timedelta(days=10)):c.at(cut)]      # 入り直しの足より先は切ってから足を作る
        assert m1.index[-1] == cut - MI and abs(m1.c.iloc[-1] - b.leg_entry_price) < 2e-5
        for rule, label in (("5min", "5分足"), ("15min", "15分足"), ("30min", "30分足"), ("60min", "60分足")):
            fu = bars(m1, rule)
            fu = fu[fu.index >= (t - 2 * H1).floor(rule)]
            if len(fu) <= 360:
                break
        f60 = bars(m1, "60min")
        f60 = f60[f60.index >= t - pd.Timedelta(days=3)]
        hours = (cut - fu.index[0]) / H1
        step = next((h for h in (1, 2, 4, 6, 12, 24, 48) if hours / h <= 12), 48)
        tu = {}
        for k in range(-(2 // step), int((cut - t) / H1 / step) + 1):
            when = t + k * step * H1
            if fu.index[0] <= when <= fu.index[-1]:
                tu[int(fu.index.searchsorted(when))] = "1回目" if k == 0 else f"{k * step:+d}h"
        days = {}
        for k in range(-3, 12):
            when = t + pd.Timedelta(days=k)
            if when <= f60.index[-1]:
                days[int(f60.index.searchsorted(when))] = "1回目" if k == 0 else f"{k:+d}日"
        fig = plt.figure(figsize=(16, 13), dpi=100)
        ok = picture_gate.check(sg, b.leg_entry_price, b.leg_stop_price, b.target)[0]
        wait = int((cut - pd.Timestamp(rows[-2].leg_out_utc)).total_seconds() // 60)
        fig.text(.06, .975, f"{q.name}  {'買い' if sg > 0 else '売り'}  入り直し({q.leg}回目)  損切り "
                            f"{b.leg_stop_pips:.1f} pips  利確まで {(b.target - b.leg_entry_price) * sg * 100:.1f} pips",
                 fontsize=16, va="center")
        fig.text(.06, .95, picture_gate.headline(sg, b.leg_entry_price, b.leg_stop_price, b.target)
                 + f"   出てから {wait} 分後に入り直し。入り直した足より後は描かない", fontsize=11, va="center",
                 color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
        panel(axes[0], fu, rows, sg, sorted(tu.items()), f"{label}(1回目の2時間前から、入り直しまで)",
              placer(fu, cut), True)
        panel(axes[1], f60, rows, sg, sorted(days.items()), "60分足(1回目の3日前から、入り直しまで)",
              placer(f60, cut), False)
        path = DOC / f"{q.name}.png"
        fig.savefig(path, metadata={"Software": None})
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
        print(q.name, label, len(fu), path.stat().st_size, flush=True)
    pngs = list(DOC.glob("E*.png"))
    print("set", len(key), "drawn", a0, b0, "pngs", len(pngs), "max_bytes", max(p.stat().st_size for p in pngs))


if __name__ == "__main__":
    main()
