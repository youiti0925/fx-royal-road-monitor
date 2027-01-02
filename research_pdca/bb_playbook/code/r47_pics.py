"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 47 回の結果を隠した絵(r47_rows.csv の (row, N)。列 g は読まない)。作りは r43_pics.py と同じで、
60 分足に直近 24 時間(1 分足 Bid 1,440 本)の高値・安値の細い灰色線、日足に「日足 20 日平均」の名前を足した。
順は seed 47 で混ぜる。
日の区切りは NY 17:00。遅れて入る足より後は描かない。日付は出さない。損切りは A だけ。
  python -B r47_pics.py [最初 最後]  (番号は 1 から。省略で全部)"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r34_pics as P                                                         # noqa: E402

F, D, plt, Image, np, pd, H = P.F, P.D, P.plt, P.Image, P.np, P.pd, P.H
OUT = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r47"
OLD = CODE.parents[2] / "data" / "ohlc" / "fxcm_m1_old" / "USDJPY_m1_2021.csv.gz"
NAMES = dict(DateTime="t", BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc")


def day_of(index):
    """NY 17:00 区切りの取引日(日付は絵に出さない)。"""
    ny = index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    return (ny + 7 * H).normalize()


def daily(m1):
    g = m1.groupby(day_of(m1.index)).agg(bo=("bo", "first"), bh=("bh", "max"), bl=("bl", "min"), bc=("bc", "last"))
    return g[g.index.dayofweek < 5]


def lines(ax, f, q, lows, highs):
    """panel() と同じ線。遅れて入る線の名前だけ picture_gate.entry_label。"""
    n, sg = len(f), 1 if q.side == "buy" else -1
    levels = [q.signal_price, q.late_price, q.stop_A, q.target]
    lo, hi = np.nanmin(lows + levels), np.nanmax(highs + levels)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.34)
    items = [(q.signal_price, "#888888", "-", 1.3, "signal"),
             (q.late_price, "black", "-", 1.3, picture_gate.entry_label(sg, q.late_price, q.stop_A, q.target)),
             (q.stop_A, "#d00000", "--", 1.4, f"stop {q.stop_pips_A:.0f} p"),
             (q.target, "#0a8a2a", "--", 1.4, f"target {sg * (q.target - q.late_price) * 100:.0f} p")]
    gap, y = (hi - lo + 2 * pad) * .085, None
    for val, color, style, width, text in sorted(items):
        ax.axhline(val, color=color, ls=style, lw=width, zorder=4)
        y = val if y is None else max(val, y + gap)
        ax.annotate(text, xy=(n * 1.01, val), xytext=(n * 1.07, y), color=color, fontsize=10, va="center", zorder=7,
                    arrowprops=dict(arrowstyle="-", color=color, lw=.6), bbox=dict(fc="white", ec="none", pad=1))


def panel(ax, f, q, minutes, title, bands, day=()):
    i = np.arange(len(f))
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    lows, highs = [f.bl.min()], [f.bh.max()]
    if bands:
        ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
        for c in ("u2", "l2"):
            ax.plot(i, f[c].values, color="#999999", lw=.8, zorder=2)
        lows.append(f["l2"].min())
        highs.append(f["u2"].max())
    lines(ax, f, q, lows + list(day[1:]), highs + list(day[:1]))
    for val, text in zip(day, ("24h 高値", "24h 安値")):
        ax.axhline(val, color="#777777", lw=.8, zorder=3)
        ax.annotate(text, xy=(0, val), color="#555555", fontsize=9, va="bottom", zorder=7)
    if q.t >= f.index[0]:
        ax.axvline(P.xpos(f, minutes, q.t), color="#666666", ls=":", lw=1.2)
    ticks = list(range(0, len(f), max(len(f) // 8, 1)))
    ax.set_xticks(ticks, [f"{(f.index[t] - q.t) / H:+.1f}h" for t in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def daily_panel(ax, f, q):
    n = len(f)
    i = np.arange(n)
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
    lines(ax, f, q, [f.bl.min(), f["mid"].min()], [f.bh.max(), f["mid"].max()])
    ax.annotate("日足 20 日平均", xy=(0, f["mid"].iloc[0]), xytext=(0, 8), textcoords="offset points",
                color=D.PINK, fontsize=10, zorder=7, bbox=dict(fc="white", ec="none", pad=1))
    ticks = list(range(n - 1, -1, -8))[::-1]
    ax.set_xticks(ticks, [f"-{n - t}d" for t in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title("Daily Bid, last 60 completed days   pink = 20-day average   (trading days before entry)",
                 fontsize=11)


def main(first=1, last=10 ** 6):
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = F.load_m1()
    assert m1.DateTime.max() < F.CUT
    m1 = m1.rename(columns=NAMES).set_index("t")[["bo", "bh", "bl", "bc"]]
    old = pd.read_csv(OLD, usecols=list(NAMES)).rename(columns=NAMES)
    old["t"] = pd.to_datetime(old.t, format="%m/%d/%Y %H:%M:%S.%f")
    old = old.set_index("t")
    every = pd.concat([old[old.index < m1.index[0]], m1])
    days = daily(every)
    days["mid"] = days.bc.rolling(20).mean()

    rows = pd.read_csv(F.TABLES / "r47_rows.csv", comment="#", usecols=["row", "N"])
    cand = pd.concat([pd.read_csv(F.TABLES / f"{s}_late.csv", comment="#", usecols=P.COLS)
                      for s in ("r33", "r35")])
    p = rows.merge(cand, on=["row", "N"], how="left", validate="one_to_one")
    assert len(p) == len(rows) and (p.alive == 1).all() and (p.valid_A == 1).all()
    p = p.assign(t=pd.to_datetime(p.signal_utc), late=pd.to_datetime(p.late_utc))
    p = p.sort_values(["late", "row", "N"]).reset_index(drop=True)
    p = p.iloc[np.random.RandomState(47).permutation(len(p))].reset_index(drop=True)
    key = []
    for n, q in enumerate(p.itertuples(), 1):
        name, sg = f"P{n:02d}", 1 if q.side == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N))
        if not first <= n <= last:
            continue
        past = m1[(m1.index >= q.t - pd.Timedelta(days=40)) & (m1.index < q.late)]
        hours = P.bars(past, 60)
        roll = hours.bc.rolling(20)
        hours["mid"] = roll.mean()
        sd = roll.std(ddof=0)
        hours["u2"], hours["l2"] = hours["mid"] + 2 * sd, hours["mid"] - 2 * sd
        done = days[days.index < day_of(pd.DatetimeIndex([q.late]))[0]].iloc[-60:]
        assert len(done) == 60 and done["mid"].notna().all()
        fig = plt.figure(figsize=(14, 18), dpi=100)
        fig.text(.05, .988, f"{name}  {q.side.upper()}   {q.N} 時間後", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_A, q.target)[0]
        fig.text(.95, .988, picture_gate.headline(sg, q.late_price, q.stop_A, q.target), fontsize=11,
                 ha="right", va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .205]) for y in (.76, .515, .27, .025)]
        daily_panel(axes[0], done, q)
        panel(axes[1], hours[hours.index >= q.t - 72 * H], q, 60,
              "60-min Bid   pink = 20-bar mid, grey = ±2σ   (hours from signal)", True,
              (past.bh.iloc[-1440:].max(), past.bl.iloc[-1440:].min()))
        panel(axes[2], P.bars(past[past.index >= q.t - 6 * H], 5), q, 5, "5-min Bid", False)
        panel(axes[3], P.bars(past.iloc[-90:], 1), q, 1, "1-min Bid, last 90 bars before late entry", False)
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(F.TABLES / "r47_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# blind key, experiment only. do not open before the pictures are judged\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    got = list(OUT.glob("P*.png"))
    print("to draw", len(p), "pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main(*map(int, sys.argv[1:3]))
