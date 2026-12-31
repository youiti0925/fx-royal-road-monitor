"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 67 回の絵(結果も描く):2 時間後に含み益だった入りを、入る時刻順に 1 つおき(1 番目から)、48 枚まで。
上:5 分足(入る 3 時間前から)、下:60 分足と SMA20(3 日前から)。合計は出さない。
  python -B research_pdca/bb_playbook/code/r67_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
import r67_protect as R                                                      # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image, TAB, mi = D.plt, D.Image, R.TAB, R.MI
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r67"
STYLE = dict(base=("元", "o", "#222222"), be=("A 入値へ", "s", "#e08000"), sw=("B 5分の押し", "D", "#8b1fb0"),
             half=("C 半分", "X", "#008b8b"), sma=("D 60分平均", "P", "#8a5a00"))
WHY = dict(stop="元の損切り", moved="動かした損切り", target="利確", life_end="10日で終了", sma="平均線の向こうで終了")


def xpos(index, t, minutes):
    """時刻 t(その 1 分足の真ん中)を足の並びの上の位置にする。"""
    i = int(index.searchsorted(t, side="right")) - 1
    frac = min((t - index[i]) / pd.Timedelta(minutes=minutes), 1.0)
    return i - .5 + frac


def panel(ax, f, minutes, q, sg, res, right, title, lines):
    n = len(f)
    D.candles(ax, np.arange(n), f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    lo = min(f.l.min(), q.entry_price, q.stop_price)
    hi = max(f.h.max(), q.entry_price, q.stop_price)
    pad = (hi - lo) * .09
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-n * .02 - 1, n * 1.13)
    if "sma" in f:
        ax.plot(np.arange(n), f.sma.values, color="#3060c0", lw=1.2, label="SMA20")
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    for val, color, style, text in ((q.entry_price, "#0050d0", "-", f"{enter} {q.entry_price:.3f}"),
                                    (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}")):
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.005, val, text, color=color, fontsize=9, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ke = xpos(f.index, q.t, minutes)
    ax.plot(ke, q.entry_price, marker="^" if sg > 0 else "v", ms=12, color="#0050d0", mec="black", ls="", zorder=8)
    ax.axvline(xpos(f.index, q.t + R.WAIT, minutes), color="#444444", lw=1.1, ls=":", zorder=3)
    if lines:
        for v, lw in (("sw", 1.8), ("half", 1.4)):
            t_out, _, _, steps, _ = res[v]
            pts = [(max(t, q.t + R.WAIT), s) for t, s in steps]
            pts.append((min(t_out, right), steps[-1][1]))
            pts = [(t, s) for t, s in pts if t <= right]
            ax.step([xpos(f.index, t, minutes) for t, _ in pts], [s for _, s in pts], where="post", lw=lw,
                    color=STYLE[v][2], ls="-" if v == "sw" else "-.", zorder=5,
                    label=f"{STYLE[v][0]} の損切り")
    groups = {}
    for v, (t, p, *_rest) in res.items():
        if t <= right:
            groups.setdefault((t, round(p, 4)), []).append(v)
    ylo, yhi = ax.get_ylim()
    placed = []
    for (t, p), vs in sorted(groups.items()):
        x = xpos(f.index, t, minutes)
        for k, v in enumerate(vs):
            ax.plot(x, p, marker=STYLE[v][1], ms=13 - 2 * k, color=STYLE[v][2], mec="white", mew=.8, ls="", zorder=9 + k)
        fx, fy = x / (n * 1.13), (p - ylo) / (yhi - ylo)
        tx = min(max(fx + (.015 if fx < .75 else -.13), .01), .82)
        ty = fy + (.14 if fy < .6 else -.14)
        while any(abs(tx - a) < .16 and abs(ty - b) < .085 for a, b in placed):
            ty += .09 if fy < .6 else -.09
        ty = min(max(ty, .04), .95)
        while any(abs(tx - a) < .16 and abs(ty - b) < .085 for a, b in placed):
            tx = tx - .17 if tx > .2 else tx + .17
        placed.append((tx, ty))
        ax.annotate("・".join(STYLE[v][0] for v in vs), xy=(x, p), xytext=(tx, ty), textcoords="axes fraction",
                    fontsize=11, color=STYLE[vs[0]][2], zorder=12, va="center",
                    bbox=dict(facecolor="white", edgecolor=STYLE[vs[0]][2], pad=2),
                    arrowprops=dict(arrowstyle="-", color=STYLE[vs[0]][2], lw=.8))
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)
    if ax.get_legend_handles_labels()[0]:
        ax.legend(loc="upper left" if (q.entry_price - ylo) / (yhi - ylo) < .5 else "lower left", fontsize=9)


def select():
    d = R.rows()
    d = d[d.pl_120 > 0].sort_values(["t", "row"], kind="stable")
    return d, d.iloc[::2].iloc[:48]


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = R.Ctx()
    pool, s = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    key = []
    for num, q in enumerate(s.itertuples(index=False), 1):
        name, sg = f"V{num:02d}", 1 if q.side.lower() == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N, attempt=q.attempt, side=q.side, entry_utc=q.entry_utc))
        if not a <= num <= b:
            continue
        res = {v: R.walk(c, q, v) for v in STYLE}
        last = max(r[0] for r in res.values())
        cap = q.t + pd.Timedelta(hours=36)
        right = min(last + pd.Timedelta(hours=1), cap)
        f5 = c.m5[sg]
        f5 = f5[(f5.index >= q.t - 180 * mi) & (f5.index < right)]
        f60 = c.h1[sg]
        f60 = f60[(f60.index >= q.t - pd.Timedelta(days=3)) & (f60.index < right)]
        fig = plt.figure(figsize=(16, 14), dpi=100)
        head = picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.05, .983, f"{name}  {'買い' if sg > 0 else '売り'}  損切り {q.stop_pips:.1f} pips / 利確 "
                            f"{q.target_pips:.1f} pips / 倍率 {q.rr:.2f} / 2 時間後 {q.pl_120:+.1f} pips",
                 fontsize=16, va="center")
        fig.text(.05, .962, f"{head}    実験 / 売買未使用   入る {q.t:%Y-%m-%d %H:%M} UTC(青の三角)   "
                            f"縦の点線 = 2 時間後   利確 {q.target:.3f}", fontsize=10, va="center",
                 color="black" if ok else "#d00000")
        for k, (v, (t, p, why, _, _)) in enumerate(res.items()):
            fig.text(.05, .941 - .0175 * k, f"{STYLE[v][0]}:{t:%m-%d %H:%M}  {sg * (p - q.entry_price) * 100:+.1f} pips"
                                            f"  ({WHY[why]})", fontsize=12, va="center", color=STYLE[v][2])
        axes = [fig.add_axes([.055, .385, .93, .46]), fig.add_axes([.055, .035, .93, .305])]
        word = "Bid" if sg > 0 else "Ask"
        panel(axes[0], f5, 5, q, sg, res, right, f"5分足 {word}  入る 3 時間前から", True)
        panel(axes[1], f60, 60, q, sg, res, right, f"60分足 {word} + SMA20  入る 3 日前から", False)
        out = [f"{STYLE[v][0]} {r[0]:%m-%d %H:%M}" for v, r in res.items() if r[0] > right]
        if out:
            axes[0].text(.995, .985 if (q.entry_price - axes[0].get_ylim()[0]) < np.ptp(axes[0].get_ylim()) / 2
                         else .015, f"絵の右端(入って 36 時間)より後に出た:\n" + "\n".join(out),
                         transform=axes[0].transAxes, ha="right",
                         va="top" if (q.entry_price - axes[0].get_ylim()[0]) < np.ptp(axes[0].get_ylim()) / 2 else "bottom",
                         fontsize=11, zorder=13, bbox=dict(facecolor="#fff6c0", edgecolor="#888888"))
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r67_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures show results. Rows of r67_protect.csv with "
                 "pl_120>0, entry_utc order, every 2nd (offset 0), up to 48.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("pool", len(pool), "pics", len(s), "drawn", a, b, "pngs", len(list(DOC.glob("V*.png"))))


if __name__ == "__main__":
    main()
