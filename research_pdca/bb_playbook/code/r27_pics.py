"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 27 回の目隠しの絵 24 枚:39 回に入っていない回。入る分の 1 分前までの 60 分足 5 日・5 分足 12 時間・1 分足 120 本。
入る値段、損切り(s4)、近い損切り(s1)の線と利確の向き。日付と回の番号は描かない。対応は tables/r27_key.csv(画面に出さない)。
  python -B r27_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import draw as D                                                             # noqa: E402
import r21_follow_daily as r21                                              # noqa: E402
import r27_micro_all as all_                                                # noqa: E402
from signals import TABLES, JST, PIP, np, pd                                # noqa: E402

plt, Image, micro = D.plt, D.Image, all_.micro
OUT = r21.DOCS / "r27"


def choose(e):
    """-> (24 回を絵の名前順に, 損切り s4 で合格の数, 足した数)。"""
    z = e[e.in39 == 0].sort_values(["t", "row"])
    even = lambda f, n: f.iloc[[int((i + .5) * len(f) / n) for i in range(n)]]
    a = z[z.ok2x_b_s4 == "○"]
    if len(a) > 24:
        a = even(a, 24)
    b = z[(z.ok2x_b_s1 == "○") & (z.ok2x_b_s4 != "○")]
    b = b[~(b.side + b.entry_utc).isin(a.side + a.entry_utc)].drop_duplicates(["side", "entry_utc"])
    b = even(b, 24 - len(a))
    p = pd.concat([a, b])
    assert len(p) == 24 and p.row.is_unique
    p = p.iloc[np.random.RandomState(27).permutation(24)].reset_index(drop=True)
    p.insert(0, "micro", [f"N{i + 1:02d}" for i in range(24)])
    return p, len(a), len(b)


def panel(ax, f, q, sg, title, step):
    n = len(f)
    D.candles(ax, np.arange(n), f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    lo, hi = min(f.bl.min(), q.entry, q.s4, q.s1), max(f.bh.max(), q.entry, q.s4, q.s1)
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.2)
    ok, risk, gain, _ = r21.picture_gate.check(sg, q.entry, q.s4, q.target_b)
    near = r21.picture_gate.check(sg, q.entry, q.s1, q.target_b)[1]
    lines = ((q.entry, "black", "-", "entry"), (q.s1, "#e07b00", ":", f"near stop {near:.0f} p"),
             (q.s4, "#d00000", "--", f"stop {risk:.0f} p" + ("" if ok else " (<2x)")))
    used = []
    for val, color, style, text in lines:
        ax.axhline(val, color=color, ls=style, lw=1.6, zorder=4)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .055 for u in used):                    # 名前を重ねない
            y -= sg * .02
        used.append(y)
        ax.text(n * 1.01, lo + y * (hi - lo), text, color=color, fontsize=11, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    tip, tail = (.97, .80) if sg > 0 else (.03, .20)
    ax.annotate("", xy=(.97, tip), xytext=(.97, tail), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="->", color="#0077aa", lw=2.5))
    ay = next(y for y in (tail - sg * .03 * i for i in range(-4, 24)) if 0 < y < 1 and all(abs(y - u) >= .07 for u in used))
    ax.text(.96, ay, f"target {gain:.0f} p", transform=ax.transAxes, color="#0077aa", fontsize=11, ha="right", va="center")
    ticks = list(range(0, n, step))
    ax.set_xticks(ticks, [f"{f.index[i] + JST:%H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m1, e = all_.rows()
    p, na, nb = choose(e)
    for q in p.itertuples():
        sg = 1 if q.side == "buy" else -1
        b = m1.iloc[:m1.index.searchsorted(q.t)]                             # 入る分より前だけ
        b = b[b.index >= q.t - pd.Timedelta(days=21)]
        hour, five = micro.bars(b, 60), micro.bars(b, 5)
        hour["mid"], five["mid"] = hour.bc.rolling(20).mean(), five.bc.rolling(21).mean()
        hour, five, one = hour.iloc[-120:], five.iloc[-144:], b.iloc[-120:]
        assert max(hour.index[-1], five.index[-1], one.index[-1]) < q.t
        fig = plt.figure(figsize=(14, 14), dpi=100)
        fig.text(.05, .982, f"{q.micro}  {q.side.upper()}", fontsize=15, va="center")
        axes = [fig.add_axes([.06, y, .92, .27]) for y in (.69, .36, .03)]
        for ax, f, title, step, mid in zip(
                axes, (hour, five, one),
                ("60-min Bid, last 5 days (120 bars)   pink = 20-bar mid   (times JST)",
                 "5-min Bid, last 12 hours   pink = 21-bar mid",
                 "1-min Bid, last 120 bars (ends the minute before entry)"), (12, 12, 10), (True, True, False)):
            panel(ax, f, q, sg, title, step)
            if mid:
                ax.plot(np.arange(len(f)), f["mid"].values, color=D.PINK, lw=1.6, zorder=2)
        path = OUT / f"{q.micro}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.micro, path.stat().st_size)
    p[["micro", "row"]].to_csv(TABLES / "r27_key.csv", index=False)
    got = list(OUT.glob("N*.png"))
    print("pictures", len(got), "s4-ok", na, "s1-only", nb, "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
