"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 59 回の絵:r59_entries.csv の別々の入り(向き・入る時刻・損切りが同じ物は 1 回)を入る時刻順にして 3 つに 1 つ。結果では選ばない。
上から 60 分足(Bid, ボリンジャー)、5 分足、1 分足(5 分足と 1 分足は、買いは Bid、売りは Ask)。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r59_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
from r30_pics import bars                                                    # noqa: E402
from r53_stops import load, TAB, ROOT                                        # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image = D.plt, D.Image
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r59"
WHY = dict(stop="損切り", target="利確", life_end="10日で終了")


def panel(ax, f, q, sg, title, band=False, broke=False, fit=False):
    """f の index は足の始まり。入る印は入る時刻の直前の足(合図の足)、X は出た時刻を含む足。"""
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    ys = [f.l.min(), f.h.max(), q.entry_price, q.stop_price]
    if not fit:
        ys.append(q.target)
    if band:
        ax.plot(x, f["mid"].values, color="#e08000", lw=1, zorder=1.5)
        for col in ("up", "dn"):
            ax.plot(x, f[col].values, color="#3060c0", lw=1, zorder=1.5)
        ys += [f.dn.min(), f.up.max()]
    lo, hi = np.nanmin(ys), np.nanmax(ys)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-n * .02 - 1, n * 1.13)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    for val, color, style, text in (
            (q.entry_price, "#0050d0", "-", f"{enter}\n{q.entry_price:.3f}"),
            (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}"),
            (q.target, "#008a2e", "--", f"利確 {q.target:.3f}")):
        if not lo - pad <= val <= hi + pad:
            up = val > hi
            ax.text(.995, .97 if up else .03, f"利確まで {abs(val - q.entry_price) * 100:.0f} p {'↑' if up else '↓'}",
                    transform=ax.transAxes, color=color, fontsize=11, ha="right", va="top" if up else "bottom",
                    zorder=7, bbox=dict(facecolor="white", edgecolor=color, pad=2))
            continue
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.01, val, text, color=color, fontsize=9, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    at = lambda ts: int(f.index.searchsorted(ts, side="right")) - 1
    ie = at(q.t - pd.Timedelta(minutes=1))
    if broke:                                     # 抜かれた 12 本の高値(売りは安値)
        k = at(q.t - pd.Timedelta(minutes=5))
        assert k >= 12, ("short 5m panel", q.row)
        before = f.iloc[k - 12:k]
        level = before.h.max() if sg > 0 else before.l.min()
        ax.plot([k - 12.4, k + .4], [level, level], color="#8000c0", lw=2, zorder=6)
        ax.axvspan(k - 12.5, k - .5, color="#8000c0", alpha=.07, zorder=0)
        ax.text(k - 12.4, level, f"直前12本の{'高値' if sg > 0 else '安値'} {level:.3f}", color="#8000c0",
                fontsize=10, va="bottom" if sg > 0 else "top", zorder=7)
    ax.plot(ie, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="#0050d0", mec="black", ls="", zorder=8)
    ax.axvline(ie, color="#0050d0", ls=":", lw=1, zorder=2)
    if f.index[0] <= q.out <= q.last:
        ax.plot(at(q.out), q.out_price, marker="X", ms=11, color="#ff00ff", mec="black", ls="", zorder=9)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m = load().set_index("t")
    px = {sg: m[[p + c for c in ("Open", "High", "Low", "Close")]].set_axis(list("ohlc"), axis=1)
          for sg, p in ((1, "Bid"), (-1, "Ask"))}
    ren = dict(o="bo", h="bh", l="bl", c="bc")

    def resample(f, minutes):
        return bars(f.rename(columns=ren), minutes).set_axis(list("ohlc"), axis=1)

    h1 = resample(px[1], 60)
    mid, sd = h1.c.rolling(20).mean(), h1.c.rolling(20).std(ddof=0)
    h1 = h1.assign(mid=mid, up=mid + 2 * sd, dn=mid - 2 * sd)
    m5 = {sg: resample(px[sg], 5) for sg in px}
    d = pd.read_csv(TAB / "r59_entries.csv", comment="#")
    d = d[d.attempt >= 1].copy()
    d["t"], d["out"] = pd.to_datetime(d.entry_utc), pd.to_datetime(d.out_utc)
    s = d.sort_values(["t", "row"], kind="stable")
    entered = len(s)
    s = s.drop_duplicates(["side", "entry_utc", "stop_price"])
    distinct = len(s)
    s = s.iloc[::3]
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    key, skipped = [], 0
    for num, q in enumerate(s.itertuples(index=False), 1):
        name, sg = f"M{num:02d}", 1 if q.side.lower() == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N, attempt=q.attempt, side=q.side, entry_utc=q.entry_utc,
                        reason=q.reason))
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        skipped += not ok
        if not a <= num <= b:
            continue
        one = px[sg]
        mi = pd.Timedelta(minutes=1)
        f60 = h1.iloc[max(h1.index.searchsorted(q.t - mi, side="right") - 121, 0):
                      h1.index.searchsorted(q.out, side="right")]
        if f60.index[-1] < q.t - mi:
            f60 = h1.loc[f60.index[0]:q.t - mi]
        k = m5[sg].index.searchsorted(q.t - 5 * mi, side="right") - 1
        stop5 = m5[sg].index.searchsorted(max(min(q.t + pd.Timedelta(hours=6), q.out), q.t), side="right")
        f5 = m5[sg].iloc[max(min(m5[sg].index.searchsorted(q.t - pd.Timedelta(hours=3)), k - 12), 0):stop5]
        f1 = one[(one.index >= q.t - 60 * mi) & (one.index < q.t + 120 * mi)]
        q60 = pd.Series(q._asdict())
        got = sg * (q.out_price - q.entry_price) * 100
        word = "Bid" if sg > 0 else "Ask"
        fig = plt.figure(figsize=(16, 13), dpi=100)
        head = picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
        fig.text(.05, .982, head, fontsize=15, va="center", color="black" if ok else "#d00000")
        fig.text(.05, .960, f"{name}  {q.side.upper()}({'買い' if sg > 0 else '売り'}) {int(q.attempt)} 回目  "
                            f"損切り {q.stop_pips:.1f} pips / 利確 {q.target_pips:.1f} pips / 倍率 {q.rr:.2f} / "
                            f"待ち {q.wait_min:.0f} 分   結果: {WHY[q.reason]} {got:+.1f} pips(費用前)",
                 fontsize=14, va="center")
        fig.text(.05, .940, f"実験 / 売買未使用   入った時刻 {q.t:%Y-%m-%d %H:%M} UTC   青の三角 = 入り   紫の線 = 抜いた直前12本   "
                            f"紫の X = 出た所 {q.out:%m-%d %H:%M}", fontsize=10, va="center")
        a1, a5, am = (fig.add_axes([.055, y, .93, ht]) for y, ht in ((.69, .22), (.36, .29), (.03, .29)))
        for ax, f, title, kw in (
                (a1, f60, "60分足 Bid + ボリンジャー(20, 2σ)", dict(band=True)),
                (a5, f5, f"5分足 {word}  入る 3 時間前〜6 時間後(先に出たらそこまで)", dict(broke=True, fit=True)),
                (am, f1, f"1分足 {word}  入る 60 分前〜120 分後", dict(fit=True))):
            q60["last"] = f.index[-1] + (60 if ax is a1 else 5 if ax is a5 else 1) * mi - mi
            panel(ax, f, q60, sg, title, **kw)
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r59_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Every 3rd distinct entry (side+entry_utc+stop_price, "
                 "entry_utc order) of r59_entries.csv.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("entries", entered, "distinct", distinct, "pics", len(s), "skip(rr<2)", skipped, "drawn", a, b,
          "pngs", len(list(DOC.glob("M*.png"))))


if __name__ == "__main__":
    main()
