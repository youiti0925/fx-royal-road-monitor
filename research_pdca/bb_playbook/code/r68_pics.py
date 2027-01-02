"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 68 回の絵(結果も描く):r68_all の行を入る時刻順に 2 つおき(2 番目から)、48 枚まで。
上:5 分足(入る 3 時間前から)、下:60 分足と SMA20(3 日前から)。合計は出さない。
  python -B research_pdca/bb_playbook/code/r68_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
import r67_pics as P                                                         # noqa: E402
import r68_all as A                                                          # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image, TAB, MI = D.plt, D.Image, A.TAB, A.MI
DOC = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r68"
STYLE = dict(base=("元", "o", "#222222"), d120=("120分", "s", "#e08000"), d60=("60分", "D", "#8b1fb0"),
             d0=("平均線だけ", "P", "#008b8b"))
P.STYLE = STYLE                        # labels() は r67_pics の STYLE を見る
WHY = dict(stop="元の損切り", target="利確", life_end="10日で終了", sma="平均線の向こうで終了",
           cut120="2 時間後に含み益がないので終了", cut60="60 分後に含み益がないので終了")


def pips(v):
    return f"{round(v, 1) + 0.0:+.1f}"


def panel(ax, f, minutes, q, sg, res, right, title):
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
    ax.plot(P.xpos(f.index, q.t, minutes), q.entry_price, marker="^" if sg > 0 else "v", ms=12, color="#0050d0",
            mec="black", ls="", zorder=8)
    for m, text in ((60, "60分後"), (120, "2時間後")):
        t = q.t + m * MI
        if t < right:
            x = P.xpos(f.index, t, minutes)
            ax.axvline(x, color="#444444", lw=1.0, ls=":", zorder=3)
            if minutes == 5:
                ax.text(x, .005 if m == 60 else .04, text, transform=ax.get_xaxis_transform(), fontsize=8,
                        color="#444444", ha="center", va="bottom")
    groups = {}
    for v, (t, p, _) in res.items():
        if t <= right:
            groups.setdefault((t, round(p, 4)), []).append(v)
    P.labels(ax, f, minutes, groups)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def select():
    return A.entries().iloc[1::3].iloc[:48]


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    c = A.R.Ctx()
    s = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    key = []
    for num, q in enumerate(s.itertuples(index=False), 1):
        name, sg = f"W{num:02d}", 1 if q.side.lower() == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N, attempt=q.attempt, side=q.side, entry_utc=q.entry_utc))
        if not a <= num <= b:
            continue
        res = A.variants(c, q)
        right = min(max(r[0] for r in res.values()) + pd.Timedelta(hours=1), q.t + pd.Timedelta(hours=36))
        f5 = c.m5[sg]
        f5 = f5[(f5.index >= q.t - 180 * MI) & (f5.index < right)]
        f60 = c.h1[sg]
        f60 = f60[(f60.index >= q.t - pd.Timedelta(days=3)) & (f60.index < right)]
        fig = plt.figure(figsize=(16, 14), dpi=100)
        head = picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        at60 = f"60 分後 {pips(q.pl_60)} pips" if q.alive_60 == 1 else "60 分たつ前に終わった"
        at120 = f"2 時間後 {pips(q.pl_120)} pips" if q.alive_120 == 1 else "2 時間たつ前に終わった"
        fig.text(.05, .983, f"{name}  {'買い' if sg > 0 else '売り'}  損切り {q.stop_pips:.1f} pips / 利確 "
                            f"{q.target_pips:.1f} pips / 倍率 {q.rr:.2f} / {at60} / {at120}",
                 fontsize=15, va="center")
        fig.text(.05, .962, f"{head}    実験 / 売買未使用   入る {q.t:%Y-%m-%d %H:%M} UTC(青の三角)   "
                            f"縦の点線 = 60 分後・2 時間後   利確 {q.target:.3f}", fontsize=10, va="center",
                 color="black" if ok else "#d00000")
        for k, (v, (t, p, why)) in enumerate(res.items()):
            fig.text(.05, .941 - .0175 * k, f"{STYLE[v][0]}:{t:%m-%d %H:%M}  {pips(sg * (p - q.entry_price) * 100)} "
                                            f"pips  ({WHY[why]})", fontsize=12, va="center", color=STYLE[v][2])
        axes = [fig.add_axes([.055, .385, .93, .465]), fig.add_axes([.055, .035, .93, .305])]
        word = "Bid" if sg > 0 else "Ask"
        panel(axes[0], f5, 5, q, sg, res, right, f"5分足 {word}  入る 3 時間前から")
        panel(axes[1], f60, 60, q, sg, res, right, f"60分足 {word} + SMA20(青い線)  入る 3 日前から")
        out = [f"{STYLE[v][0]} {r[0]:%m-%d %H:%M}" for v, r in res.items() if r[0] > right]
        if out:
            low = (q.entry_price - axes[0].get_ylim()[0]) < np.ptp(axes[0].get_ylim()) / 2
            axes[0].text(.995, .985 if low else .015, "絵の右端(入って 36 時間)より後に出た:\n" + "\n".join(out),
                         transform=axes[0].transAxes, ha="right", va="top" if low else "bottom", fontsize=11,
                         zorder=13, bbox=dict(facecolor="#fff6c0", edgecolor="#888888"))
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r68_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures show results. Rows of r68_all.csv in "
                 "entry_utc order, every 3rd (offset 1), up to 48.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("pics", len(s), "drawn", a, b, "pngs", len(list(DOC.glob("W*.png"))))


if __name__ == "__main__":
    main()
