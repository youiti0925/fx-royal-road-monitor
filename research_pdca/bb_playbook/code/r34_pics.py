"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 34 回の結果を隠した絵(r33_late.csv の N=4、alive=1、valid_A=1、rr_A>=2 の全部)。上から 60 分足、5 分足、1 分足(Bid)。
遅れて入る足より後は描かない。日付は出さない(横軸は合図からの時間)。損切りは A だけ。
  python -B r34_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
import r30_fills as F                                                        # noqa: E402
from r29_pics import xpos                                                    # noqa: E402
from r30_pics import bars                                                    # noqa: E402

plt, Image, np, pd = D.plt, D.Image, F.np, F.pd
OUT = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r34"
H = pd.Timedelta(hours=1)
# 読む列だけ(out_* は読まない)
COLS = ["row", "side", "N", "signal_utc", "signal_price", "alive", "late_utc", "late_price",
        "stop_A", "valid_A", "stop_pips_A", "rr_A", "target"]


def panel(ax, f, q, minutes, title, bands):
    n = len(f)
    i = np.arange(n)
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    levels = [q.signal_price, q.late_price, q.stop_A, q.target]
    lows, highs = [f.bl.min()] + levels, [f.bh.max()] + levels
    if bands:
        ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
        for c in ("u2", "l2"):
            ax.plot(i, f[c].values, color="#999999", lw=.8, zorder=2)
        lows.append(f["l2"].min())
        highs.append(f["u2"].max())
    lo, hi = np.nanmin(lows), np.nanmax(highs)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.34)
    sg = 1 if q.side == "buy" else -1
    # 線の名前は右の余白に。近い線は縦にずらす
    items = [(q.signal_price, "#888888", "-", 1.3, "signal"), (q.late_price, "black", "-", 1.3, "late entry"),
             (q.stop_A, "#d00000", "--", 1.4, f"stop {q.stop_pips_A:.0f} p"),
             (q.target, "#0a8a2a", "--", 1.4, f"target {sg * (q.target - q.late_price) * 100:.0f} p")]
    gap, y = (hi - lo + 2 * pad) * .085, None
    for val, color, style, width, text in sorted(items):
        ax.axhline(val, color=color, ls=style, lw=width, zorder=4)
        y = val if y is None else max(val, y + gap)
        ax.annotate(text, xy=(n * 1.01, val), xytext=(n * 1.07, y), color=color, fontsize=10, va="center", zorder=7,
                    arrowprops=dict(arrowstyle="-", color=color, lw=.6), bbox=dict(fc="white", ec="none", pad=1))
    if q.t >= f.index[0]:
        ax.axvline(xpos(f, minutes, q.t), color="#666666", ls=":", lw=1.2)
    ticks = list(range(0, n, max(n // 8, 1)))
    ax.set_xticks(ticks, [f"{(f.index[t] - q.t) / H:+.1f}h" for t in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = F.load_m1()
    assert m1.DateTime.max() < F.CUT
    m1 = m1.rename(columns=dict(DateTime="t", BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc")).set_index("t")
    t = pd.read_csv(F.TABLES / "r33_late.csv", comment="#", usecols=COLS)
    p = t[(t.N == 4) & (t.alive == 1) & (t.valid_A == 1) & (t.rr_A >= 2)]
    p = p.assign(t=pd.to_datetime(p.signal_utc)).sort_values(["t", "row"]).reset_index(drop=True)
    assert len(p) == 46 and p.row.is_unique, len(p)
    order = np.random.RandomState(34).permutation(len(p))
    key, gaps = [], []
    for n, k in enumerate(order, 1):
        q = next(p.iloc[[k]].itertuples())
        name, sg = f"K{n:02d}", 1 if q.side == "buy" else -1
        late = pd.Timestamp(q.late_utc)
        past = m1[m1.index < late]
        hours = bars(past, 60)
        roll = hours.bc.rolling(20)
        hours["mid"] = roll.mean()
        sd = roll.std(ddof=0)
        hours["u2"], hours["l2"] = hours["mid"] + 2 * sd, hours["mid"] - 2 * sd
        fig = plt.figure(figsize=(14, 14), dpi=100)
        fig.text(.05, .985, f"{name}  {q.side.upper()}", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_A, q.target)[0]
        fig.text(.95, .985, picture_gate.headline(sg, q.late_price, q.stop_A, q.target), fontsize=11,
                 ha="right", va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .27]) for y in (.69, .36, .03)]
        panel(axes[0], hours[hours.index >= q.t - 72 * H], q, 60,
              "60-min Bid   pink = 20-bar mid, grey = ±2σ   (hours from signal)", True)
        panel(axes[1], bars(past[past.index >= q.t - 6 * H], 5), q, 5, "5-min Bid", False)
        last, title = past[past.index >= late - 1.5 * H], "1-min Bid, last 90 min before late entry"
        if len(last) < 30:                      # 週末などの空き。直前の 90 本を描く
            last, title = past.iloc[-90:], "1-min Bid, last 90 bars before late entry (market gap)"
            gaps.append(name)
        panel(axes[2], bars(last, 1), q, 1, title, False)
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
        key.append(dict(micro=name, row=q.row))
    with open(F.TABLES / "r34_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# blind key, experiment only. do not open before the pictures are judged\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    got = list(OUT.glob("K*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got), "gap", gaps)


if __name__ == "__main__":
    main()
