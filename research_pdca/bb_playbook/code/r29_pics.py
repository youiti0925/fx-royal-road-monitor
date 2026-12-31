"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 29 回:数え終えた 27 回の、入る前と後の絵(設計役が負けを見直すため)。合計・勝率は計算しない。
60 分足(5 日前〜出た時+2 日)・5 分足・1 分足。入る値段、損切り(s4)、利確(target_b)、出た所 X。
  python -B r29_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import draw as D                                                             # noqa: E402
import r21_follow_daily as r21                                              # noqa: E402
import r26_micro as micro                                                   # noqa: E402
from signals import TABLES, JST, PIP, np, pd                                # noqa: E402

plt, Image = D.plt, D.Image
OUT = r21.DOCS / "r29"
H = pd.Timedelta(hours=1)


def rows():
    r = pd.read_csv(TABLES / "r29_rows.csv", comment="#")
    e = pd.read_csv(TABLES / "r22_check_by_designer.csv", comment="#",
                    usecols=["row", "entry", "target_b", "s4", "pips_s4"])
    p = r.merge(e, on="row", how="left", validate="one_to_one")
    p["t"] = pd.to_datetime(p.entry_utc)
    p = p.sort_values(["t", "row"]).reset_index(drop=True)
    assert len(p) == 27 and p.row.is_unique and p.s4.notna().all()
    p.insert(0, "picture", [f"T{i + 1:02d}" for i in range(len(p))])
    return p


def xpos(f, minutes, t):
    """時刻 t の横の位置(足 i は i-0.5 から i+0.5)。"""
    i = max(f.index.searchsorted(t, side="right") - 1, 0)
    return i - .5 + min(max((t - f.index[i]) / pd.Timedelta(minutes=minutes), 0), 1)


def panel(ax, f, q, minutes, title, fmt, bands):
    n, sg = len(f), 1 if q.side == "buy" else -1
    i = np.arange(n)
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    lows, highs = [f.bl.min(), q.entry, q.s4, q.target_b], [f.bh.max(), q.entry, q.s4, q.target_b]
    if bands:
        ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
        for c in ("u2", "l2"):
            ax.plot(i, f[c].values, color="#999999", lw=.8, zorder=2)
        lows.append(f.l2.min())
        highs.append(f.u2.max())
    lo, hi = min(lows), max(highs)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.14)
    _, risk, gain, _ = r21.picture_gate.check(sg, q.entry, q.s4, q.target_b)
    for val, color, style, text in ((q.entry, "black", "-", "entry"), (q.s4, "#d00000", "--", f"stop {risk:.0f} p"),
                                    (q.target_b, "#0a8a2a", "--", f"target {gain:.0f} p")):
        ax.axhline(val, color=color, ls=style, lw=1.3, zorder=4)
        ax.text(n * 1.01, val, text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.axvline(xpos(f, minutes, q.t), color="#777777", lw=1.4, zorder=1)
    if f.index[0] <= q.exit < f.index[-1] + pd.Timedelta(minutes=minutes):
        ax.plot(xpos(f, minutes, q.exit), q.price, "x", color="black", ms=14, mew=3, zorder=8)
    ticks = list(range(0, n, max(n // 8, 1)))
    ax.set_xticks(ticks, [f"{f.index[k] + JST:{fmt}}" for k in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = r21.r18.read_long()
    assert m1.t.max() < pd.Timestamp("2024-02-01")
    m1 = m1.set_index("t")
    hours = micro.bars(m1, 60)
    hours["mid"] = hours.bc.rolling(20).mean()
    sd = hours.bc.rolling(20).std(ddof=0)
    hours["u2"], hours["l2"] = hours["mid"] + 2 * sd, hours["mid"] - 2 * sd
    p = rows()
    for q in p.itertuples():
        sg = 1 if q.side == "buy" else -1
        # hrs_b_s4 は 1 分足の本数/60(週末を数えない)。出た足は入る足から数える
        i0 = m1.index.searchsorted(q.t)
        x = i0 + int(round(q.hrs_b_s4 * 60))
        price = q.entry + sg * (q.res_b_s4 + .5) * PIP                     # 表の結果は費用 0.5 pips を引いた値
        how = "stop" if abs(price - q.s4) < .0015 else "target" if abs(price - q.target_b) < .0015 else "time limit"
        if how == "time limit":
            x -= 1                                                          # 期限は最後の足の終値
            assert x + 1 == m1.index.searchsorted(q.t + pd.Timedelta(days=10)), q.row
        q = type("Q", (), dict(q._asdict(), exit=m1.index[x], price=price))
        cut = lambda f, a, z: f[(f.index >= a) & (f.index < z)]
        hour = cut(hours, q.t - pd.Timedelta(days=5), q.exit + pd.Timedelta(days=2))
        five = micro.bars(cut(m1, q.t - 12 * H, min(q.t + 12 * H, q.exit + 2 * H)), 5)
        one = cut(m1, q.t - H, q.t + 2 * H)
        fig = plt.figure(figsize=(14, 14), dpi=100)
        result = ("WIN +" if q.res_b_s4 > 0 else "LOSS −") + f"{abs(q.res_b_s4):.0f}"
        fig.text(.05, .984, f"{q.picture}  {q.side.upper()}  {q.t + JST:%Y-%m-%d %H:%M} JST  {result} p  "
                            f"held {q.hrs_b_s4:.1f} h", fontsize=15, va="center")
        head = r21.picture_gate.headline(sg, q.entry, q.s4, q.target_b)
        fig.text(.95, .984, head, fontsize=11, ha="right", va="center",
                 color="black" if r21.picture_gate.check(sg, q.entry, q.s4, q.target_b)[0] else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .27]) for y in (.69, .36, .03)]
        for ax, f, minutes, title, fmt, bands in zip(
                axes, (hour, five, one), (60, 5, 1),
                ("60-min Bid   pink = 20-bar mid, grey = ±2σ   (times JST)", "5-min Bid", "1-min Bid"),
                ("%m/%d %H:%M", "%d %H:%M", "%H:%M"), (True, False, False)):
            panel(ax, f, q, minutes, title, fmt, bands)
        path = OUT / f"{q.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.picture, path.stat().st_size)
        # 1 回ずつの確かめ:出た分が初めて線に届いた分か(買いはビッド、売りはアスクで出る)
        lo, hi = (m1.bl, m1.bh) if sg > 0 else (m1.al, m1.ah)
        lo, hi = lo.values[i0:x + 1], hi.values[i0:x + 1]
        down, up = (q.s4, q.target_b) if sg > 0 else (q.target_b, q.s4)
        hit = np.flatnonzero((lo <= down) | (hi >= up))
        ok = (len(hit) == 0) if how == "time limit" else (len(hit) > 0 and hit[0] == x - i0)
        if how == "time limit":
            close = (m1.bc if sg > 0 else m1.ac).iat[x]
            ok = ok and abs(close - price) < .0015
        ok = ok and (how != "stop" or q.res_b_s4 < 0) and (how != "target" or q.res_b_s4 > 0)
        print(q.picture, q.row, result, how, f"{q.exit + JST:%m-%d %H:%M}", "ok" if ok else "NG")
    p[["picture", "row"]].to_csv(TABLES / "r29_pics.csv", index=False)
    got = list(OUT.glob("T*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
