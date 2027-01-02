"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 33 回の結果を隠した絵 24 枚(N=24、alive=1、r32 の絵に無い回を時刻順に均等に取る)。上は 60 分足、下は 5 分足(Bid)。
遅れて入る足より後は描かない。日付は出さない(横軸は合図からの時間)。損切りは A(元)・B・C。
  python -B r33_pics.py"""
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
OUT = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r33"
H = pd.Timedelta(hours=1)


def panel(ax, f, q, minutes, title, mid):
    n = len(f)
    i = np.arange(n)
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    if mid:
        ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
    levels = [q.signal_price, q.late_price, q.stop_A, q.stop_B, q.stop_C, q.target]
    lo, hi = min([f.bl.min()] + levels), max([f.bh.max()] + levels)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.34)
    sg = 1 if q.side == "buy" else -1
    pips = lambda x: f"{getattr(q, f'stop_pips_{x}'):.0f} p" if getattr(q, f"valid_{x}") == 1 else "(not usable)"
    # 線の名前は右の余白に。近い線は縦にずらす
    items = [(q.signal_price, "#888888", "-", 1.3, "signal"), (q.late_price, "black", "-", 1.3, "late entry"),
             (q.stop_A, "#d00000", "--", 1.4, f"stop A {pips('A')}"), (q.stop_B, "#e07b00", "--", .9, f"stop B {pips('B')}"),
             (q.stop_C, "#7b3fb5", "--", .9, f"stop C {pips('C')}"),
             (q.target, "#0a8a2a", "--", 1.4, f"target {sg * (q.target - q.late_price) * 100:.0f} p")]
    gap, y = (hi - lo + 2 * pad) * .055, None
    for val, color, style, width, text in sorted(items):
        ax.axhline(val, color=color, ls=style, lw=width, zorder=4)
        y = val if y is None else max(val, y + gap)
        ax.annotate(text, xy=(n * 1.01, val), xytext=(n * 1.07, y), color=color, fontsize=10, va="center", zorder=7,
                    arrowprops=dict(arrowstyle="-", color=color, lw=.6), bbox=dict(fc="white", ec="none", pad=1))
    ax.axvline(xpos(f, minutes, q.t), color="#666666", ls=":", lw=1.2)
    ticks = list(range(0, n, max(n // 8, 1)))
    ax.set_xticks(ticks, [f"{(f.index[t] - q.t) / H:+.0f}h" for t in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = F.load_m1()
    assert m1.DateTime.max() < F.CUT
    m1 = m1.rename(columns=dict(DateTime="t", BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc")).set_index("t")
    t = pd.read_csv(F.TABLES / "r33_late.csv", comment="#")
    used = set(pd.read_csv(F.TABLES / "r32_key.csv", comment="#", usecols=["row"]).row)
    p = t[(t.N == 24) & (t.alive == 1) & ~t.row.isin(used)].assign(t=lambda z: pd.to_datetime(z.signal_utc))
    p = p.sort_values(["t", "row"]).reset_index(drop=True)
    assert len(p) >= 24, len(p)
    p = p.iloc[np.linspace(0, len(p) - 1, 24).round().astype(int)]
    order = np.random.RandomState(33).permutation(24)
    key = []
    for n, k in enumerate(order, 1):
        q = next(p.iloc[[k]].itertuples())
        name, sg = f"J{n:02d}", 1 if q.side == "buy" else -1
        past = m1[m1.index < pd.Timestamp(q.late_utc)]
        hours = bars(past, 60)
        hours["mid"] = hours.bc.rolling(20).mean()
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .98, f"{name}  {q.side.upper()}", fontsize=15, va="center")
        if q.valid_A == 1:
            ok = picture_gate.check(sg, q.late_price, q.stop_A, q.target)[0]
            text = picture_gate.headline(sg, q.late_price, q.stop_A, q.target)
        else:
            ok, text = False, "見送り(損切り A が使えない)"
        fig.text(.95, .98, "損切り A で " + text, fontsize=11, ha="right", va="center",
                 color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .40]) for y in (.53, .05)]
        panel(axes[0], hours[hours.index >= q.t - 72 * H], q, 60,
              "60-min Bid   pink = 20-bar mid   (hours from signal)", True)
        panel(axes[1], bars(past[past.index >= q.t - 6 * H], 5), q, 5, "5-min Bid", False)
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
        key.append(dict(micro=name, row=q.row))
    with open(F.TABLES / "r33_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# blind key, experiment only. do not open before the pictures are judged\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    got = list(OUT.glob("J*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
