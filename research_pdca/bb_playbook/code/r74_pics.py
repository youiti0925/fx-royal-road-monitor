"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 74 回の絵:r73_reentry.csv の T=30、rr_ok の入り直し(2 回目・3 回目)のうち、まだ描いていない回を全部。
入り直した足より後は何も描かない。日付は出さない。勝ち負けは書かない。
  python -B research_pdca/bb_playbook/code/r74_pics.py [開始 終了]"""
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r73_pics as Q                                                         # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

P, plt, Image, D, K, TAB, H1, MI = Q.P, Q.plt, Q.Image, Q.D, Q.K, Q.TAB, Q.H1, Q.MI
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r74"
LOG = Path("/tmp/claude-0/s/297670254253/scratchpad/r74w/progress.log")


def keys():
    s = Q.legs()
    s = s[s.leg.isin((2, 3)) & (s.rr_ok == "yes")].copy()
    old = pd.read_csv(TAB / "r73_key.csv", comment="#")
    done = set(map(tuple, old[K.KEYS].values.tolist()))
    s = s[[not (q.leg == 2 and tuple(getattr(q, x) for x in K.KEYS) in done) for q in s.itertuples()]]
    s["t"] = pd.to_datetime(s.leg_entry_utc)
    s = s.sort_values(["t", "row", "leg"], kind="stable")
    key = s[K.KEYS + ["leg"]].copy()
    key.insert(0, "name", [f"C{i:02d}" for i in range(1, len(s) + 1)])
    with open(TAB / "r74_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. All T=30 leg 2/3 rows of r73_reentry.csv with rr_ok=yes, "
                 "except leg 2 of the entries in r73_key.csv; leg_entry_utc order. Results are not used to choose.\n")
        key.to_csv(fh, index=False)
    return key


def panel(ax, f, prior, b, sg, ticks, title):
    """prior = 前の leg(古い順)、b = 描く leg。利確は線にせず端に書く。"""
    n = len(f)
    D.candles(ax, np.arange(n), f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    place = lambda x: int(f.index.searchsorted(x, side="right")) - 1
    mark = "^" if sg > 0 else "v"
    under, over = (-22, 14) if sg > 0 else (14, -22)
    points = []
    for num, a in enumerate(prior, 1):
        for when, price, shape, color, text, dy in (
                (a.leg_entry_utc, a.leg_entry_price, mark, "#888888", f"{num}回目の入り", under),
                (a.leg_out_utc, a.leg_out_price, "s", "#ffcc00", f"{num}回目を出た(勢いなし)", over)):
            when = pd.Timestamp(when)
            if when >= f.index[0]:                        # 絵の左より前の印は描かない
                points.append((place(when), price, shape, color, text, dy + (num - 1) * (12 if dy > 0 else -12)))
    points.append((n - 1, b.leg_entry_price, mark, "#0050d0", "入り直し", under))
    values = [b.leg_entry_price, b.leg_stop_price] + [p[1] for p in points]
    lo, hi = min(f.l.min(), *values), max(f.h.max(), *values)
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
    for x, price, shape, color, text, dy in points:
        ax.plot(x, price, marker=shape, ms=11, color=color, mec="black", ls="", zorder=8)
        ax.annotate(text, (x, price), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=10,
                    zorder=9, bbox=dict(boxstyle="square,pad=.1", fc="white", ec="none", alpha=.75))
    ax.set_xticks([i for i, _ in ticks], [s for _, s in ticks], fontsize=10)
    ax.yaxis.set_major_formatter(P.FuncFormatter(lambda v, _: f"{round((v - b.leg_entry_price) * 100):+d}"))
    ax.set_ylabel("入り直しの値段からの pips", fontsize=10)
    ax.set_title(title, fontsize=11)


def main():
    t0 = time.time()
    DOC.mkdir(parents=True, exist_ok=True)
    c = K.R.Ctx()
    assert c.T[-1] < np.datetime64("2024-02-01")
    key = keys()
    all_legs = Q.legs().set_index(K.KEYS + ["leg"]).sort_index()
    a0, b0 = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(key))
    drawn = 0
    for num, q in enumerate(key.itertuples(index=False), 1):
        if not a0 <= num <= b0:
            continue
        k = tuple(getattr(q, x) for x in K.KEYS)
        prior = [all_legs.loc[k + (i,)] for i in range(1, q.leg)]
        b = all_legs.loc[k + (q.leg,)]
        sg = 1 if q.side.lower() == "buy" else -1
        t = pd.Timestamp(q.entry_utc)
        cut, out = pd.Timestamp(b.leg_entry_utc), pd.Timestamp(prior[-1].leg_out_utc)
        m1 = c.px[sg].iloc[c.at(t - pd.Timedelta(days=10)):c.at(cut)]      # 入り直しの足より先は切ってから足を作る
        assert m1.index[-1] == cut - MI and abs(m1.c.iloc[-1] - b.leg_entry_price) < 2e-5
        f5, f60 = Q.bars(m1, "5min"), Q.bars(m1, "60min")
        start = t - 2 * H1
        long = cut - start > 12 * H1
        if long:
            start = cut - 12 * H1
        f5 = f5[f5.index >= start.floor("5min")]
        f60 = f60[f60.index >= t - pd.Timedelta(days=3)]
        step = max(1, int(np.ceil((cut - f5.index[0]) / H1 / 12)))
        hours = [(i, x) for i, x in enumerate(f5.index) if x.minute == 0]
        t5 = [(i, f"{x:%H:%M}") for i, x in hours[::step]]
        pos = {}
        for d in (3, 2, 1):
            pos[int(f60.index.searchsorted(t - pd.Timedelta(days=d)))] = f"-{d}日"
        pos[int(f60.index.searchsorted(t, side="right")) - 1] = "1回目"
        t60 = sorted((i, v) for i, v in pos.items() if i < len(f60))
        fig = plt.figure(figsize=(16, 13), dpi=100)
        ok = picture_gate.check(sg, b.leg_entry_price, b.leg_stop_price, b.target)[0]
        wait = int((cut - out).total_seconds() // 60)
        fig.text(.06, .975, f"{q.name}  {'買い' if sg > 0 else '売り'}  入り直し({q.leg}回目)  "
                            f"損切り {b.leg_stop_pips:.1f} pips  利確まで {(b.target - b.leg_entry_price) * sg * 100:.1f} pips",
                 fontsize=16, va="center")
        fig.text(.06, .95, picture_gate.headline(sg, b.leg_entry_price, b.leg_stop_price, b.target)
                 + f"   出てから {wait} 分後に入り直し。入り直した足より後は描かない", fontsize=11, va="center",
                 color="black" if ok else "#d00000")
        top = ("5分足(入り直しの12時間前から、入り直しまで。それより前の印は描かない)" if long
               else "5分足(1回目の2時間前から、入り直しまで)")
        axes = [fig.add_axes([.06, .39, .925, .53]), fig.add_axes([.06, .04, .925, .30])]
        panel(axes[0], f5, prior, b, sg, t5, top)
        panel(axes[1], f60, prior, b, sg, t60, "60分足(1回目の3日前から、入り直しまで)")
        path = DOC / f"{q.name}.png"
        fig.savefig(path, metadata={"Software": None})
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
        drawn += 1
    pngs = list(DOC.glob("C*.png"))
    msg = (f"pics set {len(key)} drawn {drawn} ({a0}-{b0}) pngs {len(pngs)} max_bytes "
           f"{max(p.stat().st_size for p in pngs)} {time.time() - t0:.1f}s")
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(msg + "\n")
    print(msg)


if __name__ == "__main__":
    main()
