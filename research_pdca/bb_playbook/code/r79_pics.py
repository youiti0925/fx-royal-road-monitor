"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 79 回の絵:r79_reentry の 1 本ずつ(入り 1 枚、入り直し 1 枚)。数える形と同じく、2 倍に足りない入り直し(rr_ok=no)と
その後の入り直しは描かない。形は r73_pics / r74_pics と同じ(上=細かい足、下=60 分足)で、降りた足まで描く(その先は描かない)。
日付は出さない。
  python -B research_pdca/bb_playbook/code/r79_pics.py 開始 終了"""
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
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r79"
CACHE = Path("/tmp/claude-0/s/297670254253/scratchpad/r79w/m1_20261219.pkl")   # r79_build.py new A が作る 1 分足
WHY = dict(stop="損切り", target="利確", flat_exit="30分で勝っていないので降りた", life_end="10日で終了")


def legs():
    g = pd.read_csv(TAB / "r79_reentry.csv", comment="#").sort_values(K.KEYS + ["leg"])
    bad = g[(g.leg > 1) & (g.rr_ok != "yes")].groupby(K.KEYS).leg.min().rename("cut")
    g = g.merge(bad, on=K.KEYS, how="left")
    return g[g.cut.isna() | (g.leg < g.cut)].drop(columns="cut")


def keys(g):
    s = g.assign(t=pd.to_datetime(g.leg_entry_utc)).sort_values(["t", "row", "attempt", "leg"], kind="stable")
    key = s[K.KEYS + ["leg", "gap"]].copy()
    key.insert(0, "name", [f"G{i:03d}" for i in range(1, len(s) + 1)])
    with open(TAB / "r79_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. One picture per leg of r79_reentry.csv that the r73 count "
                 "would take (re-entry with rr_ok=no and later ones left out), leg_entry_utc order.\n")
        key.to_csv(fh, index=False)
    return key


def bars(m1, rule):
    return m1.resample(rule).agg(dict(o="first", h="max", l="min", c="last")).dropna()


def panel(ax, f, rows, sg, ticks, title, keep):
    """rows = 1 本目から今の leg まで。keep: 利確が遠すぎて足がつぶれる時は、線の代わりに端に書く。"""
    b = rows[-1]
    n = len(f)
    D.candles(ax, np.arange(n), f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    place = lambda x: int(f.index.searchsorted(x, side="right")) - 1
    mark = "^" if sg > 0 else "v"
    under, over = (-22, 14) if sg > 0 else (14, -22)
    points = []
    for a in rows[:-1]:
        for when, price, shape, color, text, dy in (
                (a.leg_entry_utc, a.leg_entry_price, mark, "#888888", f"{a.leg}回目の入り", under),
                (a.leg_out_utc, a.leg_out_price, "s", "#dddddd", f"{a.leg}回目を降りた", over)):
            when = pd.Timestamp(when)
            if when >= f.index[0]:
                points.append((place(when), price, shape, color, text, dy + (a.leg - 1) * (12 if dy > 0 else -12)))
    x_in = place(pd.Timestamp(b.leg_entry_utc))
    x_in = max(x_in, 0)
    name = "入り" if b.leg == 1 else "入り直し"
    points.append((x_in, b.leg_entry_price, mark, "#0050d0", name, under))
    points.append((place(pd.Timestamp(b.leg_out_utc)), b.leg_out_price, "X", "#ffcc00",
                   f"降りた所({WHY[b.leg_reason].split('ので')[0]})", over))
    values = [b.leg_entry_price, b.leg_stop_price] + [p[1] for p in points]
    lo, hi = min(f.l.min(), *values), max(f.h.max(), *values)
    show = not keep or max(hi, b.target) - min(lo, b.target) <= (hi - lo) * 2.5
    if show:
        lo, hi = min(lo, b.target), max(hi, b.target)
    pad = (hi - lo) * .09
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n / .74 + 1)
    enter = picture_gate.entry_label(sg, b.leg_entry_price, b.leg_stop_price, b.target)
    lines = [(b.leg_entry_price, "#0050d0", "-", f"{name}:{enter}", "bottom" if sg > 0 else "top"),
             (b.leg_stop_price, "#d00000", "--", "損切り", "top" if sg > 0 else "bottom")]
    if show:
        lines.append((b.target, "#008000", "--", "利確", "center"))
    else:
        ax.text(.995, .985 if sg > 0 else .015,
                f"利確は{'この上' if sg > 0 else 'この下'}(+{sg * (b.target - b.leg_entry_price) * 100:.1f} pips)",
                transform=ax.transAxes, ha="right", va="top" if sg > 0 else "bottom", color="#008000", fontsize=12)
    for val, color, style, text, va in lines:
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.08 + 1, val, text, color=color, fontsize=11, va=va, zorder=7)
    ax.axvline(x_in - .5, color="#0050d0", ls=":", lw=1.1, zorder=2)
    for x, price, shape, color, text, dy in points:
        ax.plot(x, price, marker=shape, ms=11 if keep else 9, color=color, mec="black", ls="", zorder=8)
        if not keep:                                    # 下の段は印だけ(札は上の段。重なって読めなくなる)
            continue
        ax.annotate(text, (x, price), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=10,
                    zorder=9, bbox=dict(boxstyle="square,pad=.1", fc="white", ec="none", alpha=.75))
    ax.set_xticks([i for i, _ in ticks], [s for _, s in ticks], fontsize=10)
    ax.yaxis.set_major_formatter(P.FuncFormatter(lambda v, _: f"{round((v - b.leg_entry_price) * 100):+d}"))
    ax.set_ylabel("この入りの値段からの pips", fontsize=10)
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m = pd.read_pickle(CACHE)
    K.R.load = lambda: m.drop(columns="DateTime")
    c = K.R.Ctx()
    g = legs()
    key = keys(g)
    a0, b0 = (int(v) for v in sys.argv[1:3])
    for num, q in enumerate(key.itertuples(index=False), 1):
        if not a0 <= num <= b0:
            continue
        sel = np.logical_and.reduce([g[x] == getattr(q, x) for x in K.KEYS]) & (g.leg <= q.leg)
        rows = list(g[sel].sort_values("leg").itertuples(index=False))
        assert [r.leg for r in rows] == list(range(1, q.leg + 1))
        b = rows[-1]
        sg = 1 if q.side.lower() == "buy" else -1
        t, start, out = (pd.Timestamp(v) for v in (q.entry_utc, b.leg_entry_utc, b.leg_out_utc))
        end = max(out, start) + MI                                              # 降りた足まで。その先は読み込まない
        m1 = c.px[sg].iloc[c.at(t - pd.Timedelta(days=10)):c.at(end)]
        assert m1.index[-1] < end
        for rule, label in (("5min", "5分足"), ("15min", "15分足"), ("30min", "30分足"), ("60min", "60分足")):
            fu = bars(m1, rule)
            fu = fu[fu.index >= (t - 2 * H1).floor(rule)]
            if len(fu) <= 360:
                break
        f60 = bars(m1, "60min")
        f60 = f60[f60.index >= t - pd.Timedelta(days=3)]
        hours = (fu.index[-1] - fu.index[0]) / H1
        step = next((h for h in (1, 2, 4, 6, 12, 24, 48) if hours / h <= 12), 48)
        tu = {}
        for k in range(-(2 // step), int(hours / step) + 2):
            when = t + k * step * H1
            if fu.index[0] <= when <= fu.index[-1]:
                tu[int(fu.index.searchsorted(when))] = "1回目" if k == 0 else f"{k * step:+d}h"
        days = {}
        for k in range(-3, 24):
            when = t + pd.Timedelta(days=k)
            if when <= f60.index[-1]:
                days[int(f60.index.searchsorted(when))] = "1回目" if k == 0 else f"{k:+d}日"
        order = sorted(days)
        for i1, i2 in zip(order[:-1][::-1], order[1:][::-1]):                  # 土日で詰まる目盛りは後の方だけ残す
            if i2 in days and i2 - i1 < len(f60) * .035:
                days.pop(i1, None)
        target = sg * (b.target - b.leg_entry_price) * 100
        fig = plt.figure(figsize=(16, 13), dpi=100)
        ok = picture_gate.check(sg, b.leg_entry_price, b.leg_stop_price, b.target)[0]
        head = (f"{q.name}  {'買い' if sg > 0 else '売り'}  " + ("入り(1回目)" if q.leg == 1 else f"入り直し({q.leg}回目)")
                + f"  損切り {b.leg_stop_pips:.1f} pips  利確まで {target:.1f} pips    降りた所:{WHY[b.leg_reason]}")
        fig.text(.06, .975, head, fontsize=15, va="center")
        note = "   点線(縦)=この入り。降りた足より後は描かない" + ("   データの穴をまたぐ(数から外す)" if b.gap == "○" else "")
        fig.text(.06, .95, picture_gate.headline(sg, b.leg_entry_price, b.leg_stop_price, b.target) + note,
                 fontsize=11, va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
        panel(axes[0], fu, rows, sg, sorted(tu.items()), f"{label}(1回目の2時間前から、降りた足まで)", True)
        panel(axes[1], f60, rows, sg, sorted(days.items()), "60分足(1回目の3日前から、降りた足まで)", False)
        path = DOC / f"{q.name}.png"
        fig.savefig(path, metadata={"Software": None})
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
        print(q.name, "leg", q.leg, label, len(fu), path.stat().st_size, flush=True)
    print("counted legs", len(key), "first entries", int((key.leg == 1).sum()), "re-entries", int((key.leg > 1).sum()),
          "gap", int((key.gap == "○").sum()), "pngs", len(list(DOC.glob("G*.png"))))


if __name__ == "__main__":
    main()
