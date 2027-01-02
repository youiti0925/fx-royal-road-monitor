"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 77 回の絵(B=2、出た理由が be の leg。40 を超える時は leg_entry_utc 順に 1 つおき)。後から見る絵。
上=細かい足(入りの 6 時間前〜入値で出た 60 分後)、下=60 分足(入りの 3 日前〜寿命の終わり)。日付は出さない。
  python -B research_pdca/bb_playbook/code/r77_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r69_pics as P                                                         # noqa: E402
import r73_reentry as R73                                                    # noqa: E402
import r77_be as R77                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image, D, K, TAB, H1, MI = P.plt, P.Image, P.D, P.K, P.TAB, P.H1, P.MI
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r77"
B = 2


def legs():
    o = pd.read_csv(TAB / "r77_be.csv", comment="#", dtype={"B": str})
    return o[(o.B == str(B)) & (o.leg_reason == "be")].copy()


def keys():
    s = legs()
    s["t"] = pd.to_datetime(s.leg_entry_utc)
    s = s.sort_values(["t", "row", "attempt", "leg"], kind="stable")
    sel = s.iloc[::2] if len(s) > 40 else s
    key = sel[K.KEYS + ["B", "leg"]].copy()
    key.insert(0, "name", [f"F{i:02d}" for i in range(1, len(sel) + 1)])
    with open(TAB / "r77_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. B=2 legs of r77_be.csv with leg_reason=be in "
                 "leg_entry_utc order; every 2nd if more than 40.\n")
        key.to_csv(fh, index=False)
    print("be_legs_B2", len(s), "pictures", len(sel))


def bars(m1, rule):
    return m1.resample(rule).agg(dict(o="first", h="max", l="min", c="last")).dropna()


def panel(ax, f, g, sg, ticks, title, keep):
    """g = leg の情報。keep: 利確が遠すぎて足がつぶれる時は、線の代わりに端に書く。"""
    n = len(f)
    D.candles(ax, np.arange(n), f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    e, stop, target = g["entry"], g["stop"], g["target"]
    r2 = e + B * (e - stop)
    lo = min(f.l.min(), e, stop, r2)
    hi = max(f.h.max(), e, stop, r2)
    base = hi - lo
    show = not keep or max(hi, target) - min(lo, target) <= base * 2.5
    if show:
        lo, hi = min(lo, target), max(hi, target)
    pad = (hi - lo) * .09
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n / .74)
    if "sma" in f:
        ax.plot(np.arange(n), f.sma.values, color="#3060c0", lw=1.2)
    lines = [(e, "#0050d0", "-", picture_gate.entry_label(sg, e, stop, target) + "(+2R の後の損切りもここ)",
              "bottom" if sg > 0 else "top", 1.015),
             (stop, "#d00000", "--", "損切り", "top" if sg > 0 else "bottom", 1.015),
             (r2, "#8000c0", ":", "+2R", "center", 1.24)]
    if show:
        lines.append((target, "#008000", "--", "利確", "center", 1.015))
    else:
        ax.text(.995, .985 if sg > 0 else .015,
                f"利確は{'この上' if sg > 0 else 'この下'}(+{sg * (target - e) * 100:.1f} pips)",
                transform=ax.transAxes, ha="right", va="top" if sg > 0 else "bottom", color="#008000", fontsize=12)
    for val, color, style, text, va, x in lines:
        ax.axhline(val, color=color, ls=style, lw=1.2, zorder=2)
        ax.text(n * x, val, text, color=color, fontsize=11, va=va, zorder=7)
    place = lambda t: int(f.index.searchsorted(t, side="right")) - 1
    x_in = place(g["t_in"])
    ax.axvline(x_in - .5, color="#0050d0", ls=":", lw=1.1, zorder=2)
    mark = "^" if sg > 0 else "v"
    for x, price, shape, color, ms, text, dy in (
            (x_in, e, mark, "#0050d0", 12, g["name_in"], -22 if sg > 0 else 14),
            (place(g["t_2r"]), r2, "*", "#ff40ff", 17, "+2R に届いた足", 11 if sg > 0 else -20),
            (place(g["t_be"]), e, "X", "#ffcc00", 13, "入値で出た", 14 if sg > 0 else -22)):
        ax.plot(x, price, marker=shape, ms=ms, color=color, mec="black", ls="", zorder=8)
        ax.annotate(text, (x, price), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=10,
                    zorder=9, bbox=dict(boxstyle="square,pad=.1", fc="white", ec="none", alpha=.75))
    ax.set_xticks([i for i, _ in ticks], [s for _, s in ticks], fontsize=10)
    ax.yaxis.set_major_formatter(P.FuncFormatter(lambda v, _: f"{round((v - e) * 100):+d}"))
    ax.set_ylabel("入る値段からの pips", fontsize=10)
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = K.R.Ctx()
    keys()
    key = pd.read_csv(TAB / "r77_key.csv", comment="#", dtype={"B": str})
    s = legs().set_index(K.KEYS + ["leg"])
    d = R73.entries().set_index(K.KEYS)
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(key))
    for num, q in enumerate(key.itertuples(index=False), 1):
        if not a <= num <= b:
            continue
        k = tuple(getattr(q, x) for x in K.KEYS)
        r = s.loc[k + (q.leg,)]
        base = d.loc[k]
        sg = 1 if q.side.lower() == "buy" else -1
        start = pd.Timestamp(r.leg_entry_utc)
        end = pd.Timestamp(base.signal_utc) + pd.Timedelta(days=10)
        row = type("Q", (), dict(row=q.row, N=q.N, target=r.target))
        i, p, why, _, armed = R77.leg(c, row, sg, start, float(r.leg_entry_price), float(r.leg_stop_price), B, end)
        t_be, t_2r = pd.Timestamp(c.T[i]), pd.Timestamp(c.T[armed])
        assert why == "be" and t_be == pd.Timestamp(r.leg_out_utc)
        g = dict(entry=float(r.leg_entry_price), stop=float(r.leg_stop_price), target=float(r.target), t_in=start,
                 t_2r=t_2r, t_be=t_be, name_in="入り" if q.leg == 1 else f"入り直し({q.leg}回目)")
        near = max(start + 120 * MI, t_be + 61 * MI)
        m1 = c.px[sg].iloc[c.at(start - pd.Timedelta(days=10)):c.at(end)]
        m_near = m1[m1.index < near]
        for rule, label in (("5min", "5分足"), ("15min", "15分足"), ("30min", "30分足"), ("60min", "60分足")):
            fu = bars(m_near, rule)
            fu = fu[fu.index >= (start - 6 * H1).floor(rule)]
            if len(fu) <= 360:
                break
        f60 = bars(m1, "60min")
        f60["sma"] = f60.c.rolling(20).mean()
        f60 = f60[f60.index >= start - pd.Timedelta(days=3)]
        hours = (fu.index[-1] - fu.index[0]) / H1
        step = next((h for h in (1, 2, 4, 6, 12, 24, 48) if hours / h <= 14), 48)
        tu = {}
        for j in range(-(6 // step), int(hours / step) + 1):
            when = start + j * step * H1
            if fu.index[0] <= when <= fu.index[-1]:
                tu[int(fu.index.searchsorted(when))] = "入り" if j == 0 else f"{j * step:+d}h"
        days = {}
        for j in range(-3, 24):
            when = start + pd.Timedelta(days=j)
            if when <= f60.index[-1]:
                days[int(f60.index.searchsorted(when))] = "入り" if j == 0 else f"{j:+d}日"
        for i2, i1 in zip(sorted(days)[1:][::-1], sorted(days)[:-1][::-1]):      # 土日で詰まる目盛りは後の方だけ残す
            if i2 in days and i2 - i1 < len(f60) * .035:
                days.pop(i1, None)
        e, stop, target = g["entry"], g["stop"], g["target"]
        fig = plt.figure(figsize=(16, 13), dpi=100)
        ok = picture_gate.check(sg, e, stop, target)[0]
        m2 = int((t_2r - start) / MI)
        m3 = int((t_be - start) / MI)
        fig.text(.06, .975, f"{q.name}  {'買い' if sg > 0 else '売り'}  {q.leg}本目  損切り {r.leg_stop_pips:.1f} pips  "
                            f"利確 {sg * (target - e) * 100:.1f} pips    +2R に届いた {m2} 分後  入値で出た {m3} 分後",
                 fontsize=15, va="center")
        fig.text(.06, .95, picture_gate.headline(sg, e, stop, target)
                 + "   点線(縦)=入った時。下の段は寿命の終わりまで(出た後も描く)", fontsize=11, va="center",
                 color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
        panel(axes[0], fu, g, sg, sorted(tu.items()), f"{label}(入値で出た 60 分後まで)", True)
        panel(axes[1], f60, g, sg, sorted(days.items()), "60分足 + SMA20(青い線)寿命の終わりまで", False)
        path = DOC / f"{q.name}.png"
        fig.savefig(path, metadata={"Software": None})
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
        print(q.name, label, len(fu), len(f60), "rr_ok" if ok else "rr_no", path.stat().st_size, flush=True)
    pngs = list(DOC.glob("F*.png"))
    print("set", len(key), "drawn", a, b, "pngs", len(pngs), "max_bytes", max(p.stat().st_size for p in pngs))


if __name__ == "__main__":
    main()
