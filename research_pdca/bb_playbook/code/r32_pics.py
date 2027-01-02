"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 32 回の伏せた絵。倍率 2 以上で 24 時間以内に損切りも利確もない回を、時刻順に同じ間隔で 24 枚。
上は 60 分足、下は 5 分足(Bid)。入った後 24 時間より先は描かない。横軸は入った時からの時間。
  python -B r32_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
import r30_fills as F                                                        # noqa: E402
import r32_early as E32                                                      # noqa: E402
from r29_pics import xpos                                                    # noqa: E402
from r30_pics import bars                                                    # noqa: E402

plt, Image, np, pd = D.plt, D.Image, F.np, F.pd
OUT = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r32"
H = pd.Timedelta(hours=1)


def panel(ax, f, q, minutes, title, mid):
    n = len(f)
    i = np.arange(n)
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    if mid:
        ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
    levels = [q.entry_price, q.stop, q.target]
    lo, hi = min([f.bl.min()] + levels), max([f.bh.max()] + levels)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.14)
    for val, color, style, text in ((q.entry_price, "#555555", "-", "entry"),
                                    (q.stop, "#d00000", "--", f"stop {q.stop_pips:.0f} p"),
                                    (q.target, "#0a8a2a", "--", f"target {q.target_pips:.0f} p")):
        ax.axhline(val, color=color, ls=style, lw=1.3, zorder=4)
        ax.text(n * 1.01, val, text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.axvline(xpos(f, minutes, q.t), color="#555555", ls=":", lw=1.4, zorder=5)
    ticks = list(range(0, n, max(n // 8, 1)))
    ax.set_xticks(ticks, [f"{(f.index[t] - q.t) / H:+.0f}h" for t in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = F.load_m1()
    assert m1.DateTime.max() < F.CUT
    m1 = m1.rename(columns=dict(DateTime="t", BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc")).set_index("t")
    early = pd.read_csv(F.TABLES / "r32_early.csv", comment="#")
    keep = early[(early.rr >= 2) & (early.stopped_by_24h == 0) & (early.target_by_24h == 0)]
    sig = E32.signals()
    pool = sig[sig.row.isin(keep.row)].reset_index(drop=True)          # already in time order
    k = min(24, len(pool))
    p = pool.iloc[np.round(np.linspace(0, len(pool) - 1, k)).astype(int)].reset_index(drop=True)
    assert p.row.is_unique
    order = np.random.RandomState(32).permutation(k)
    key = []
    for n, x in enumerate(order, 1):
        q = next(p.iloc[[x]].itertuples())
        name, sg = f"H{n:02d}", 1 if q.side == "buy" else -1
        seen = m1[(m1.index >= q.t - pd.Timedelta(days=40)) & (m1.index < q.t + 24 * H)]
        hours = bars(seen, 60)
        hours["mid"] = hours.bc.rolling(20).mean()
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .98, f"{name}  {q.side.upper()}", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.entry_price, q.stop, q.target)[0]
        fig.text(.95, .98, picture_gate.headline(sg, q.entry_price, q.stop, q.target), fontsize=11, ha="right",
                 va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .40]) for y in (.53, .05)]
        panel(axes[0], hours[hours.index >= q.t - 72 * H], q, 60,
              "60-min Bid   pink = 20-bar mid   (hours from entry)", True)
        panel(axes[1], bars(seen[seen.index >= q.t - 6 * H], 5), q, 5, "5-min Bid", False)
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
        key.append(dict(micro=name, row=q.row))
    with open(F.TABLES / "r32_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# blind key, experiment only. do not open before the pictures are judged\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    got = list(OUT.glob("H*.png"))
    print("pool", len(pool), "pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
