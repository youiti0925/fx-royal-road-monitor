"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 56 回の絵:r56_switch.csv で入った場面(結果では選ばない。60 を超えたら 1 つおき)。
上から 4 時間足、60 分足(ボリンジャー)、1 分足。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r56_pics.py [開始 終了]"""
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
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r56"
WHY = dict(stop="損切り", target="利確", life_end="10日で終了")


def panel(ax, f, q, sg, step, title, band=False, avg=False, fit=False):
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    ys = [f.bl.min(), f.bh.max(), q.entry_price, q.late_price, q.stop_price, q.target]
    if band or avg:
        ax.plot(x, f["mid"].values, color="#e08000", lw=1, zorder=1.5)
    if band:
        for col in ("up", "dn"):
            ax.plot(x, f[col].values, color="#3060c0", lw=1, zorder=1.5)
        ys += [f.dn.min(), f.up.max()]
    lo, hi = np.nanmin(ys), np.nanmax(ys)
    pad = (hi - lo) * .05
    if fit:                                                   # 1 分足:足の高安に合わせる(線は範囲内の時だけ)
        lo, hi = f.bl.min(), f.bh.max()
        pad = (hi - lo) * .1
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-n * .02 - 1, n * 1.13)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    off = {True: 0, False: 0}
    for val, color, style, text in (
            (q.entry_price, "#0050d0", "-", f"{enter}\n{q.entry_price:.3f}"),
            (q.stop_price, "#d00000", "--", f"損切り {q.stop_pips:.1f} p"),
            (q.target, "#008a2e", "--", f"利確 {q.target_pips:.1f} p")):
        if fit and not lo - pad <= val <= hi + pad:
            up = val > hi
            word = {"#008a2e": "利確", "#d00000": "損切り"}.get(color, "入る値段")
            y = .97 - .1 * off[up] if up else .03 + .1 * off[up]
            off[up] += 1
            ax.text(.995, y, f"{word}まで {abs(val - q.entry_price) * 100:.0f} p {'↑' if up else '↓'}",
                    transform=ax.transAxes, color=color, fontsize=11, ha="right", va="top" if up else "bottom",
                    zorder=7, bbox=dict(facecolor="white", edgecolor=color, pad=2))
            continue
        ax.axhline(val, color=color, ls=style, lw=1.2, zorder=2)
        ax.text(n * 1.01, val, text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    at = lambda ts: max(f.index.searchsorted(ts, side="right") - 1, 0)
    inside = lambda ts: f.index[0] <= ts < f.index[-1] + step
    ie = at(q.t)
    ax.axvline(ie, color="#0050d0", ls=":", lw=1, zorder=2)
    ax.plot(ie, q.entry_price, marker="^" if sg > 0 else "v", ms=10, color="#0050d0", mec="black", ls="", zorder=8)
    if inside(q.tl):                                           # 元の遅い入り(灰色)
        ax.plot(at(q.tl), q.late_price, marker="o", ms=8, color="#a0a0a0", mec="black", ls="", zorder=7.5)
    else:
        ax.text(.005, .03, f"← 元の入り(灰) {q.wait_hours:.1f} 時間前 {q.late_price:.3f}", transform=ax.transAxes,
                color="#606060", fontsize=10, va="bottom", zorder=7, bbox=dict(facecolor="white", edgecolor="#a0a0a0", pad=2))
    if inside(q.out):
        ax.plot(at(q.out), q.out_price, marker="X", ms=11, color="#ff00ff", mec="black", ls="", zorder=9)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    bid = load().set_index("t").rename(columns=dict(BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc"))[
        ["bo", "bh", "bl", "bc"]]
    h4, h1 = bars(bid, 240), bars(bid, 60)
    h4["mid"] = h4.bc.rolling(20).mean()
    mid, sd = h1.bc.rolling(20).mean(), h1.bc.rolling(20).std(ddof=0)
    h1 = h1.assign(mid=mid, up=mid + 2 * sd, dn=mid - 2 * sd)
    m1 = bid.assign(mid=bid.bc.rolling(20).mean())
    d = pd.read_csv(TAB / "r56_switch.csv", comment="#")
    d = d[d.entry_utc.notna()].copy()
    d["t"], d["tl"], d["out"] = (pd.to_datetime(d[c]) for c in ("entry_utc", "late_utc", "out_utc"))
    s = d.sort_values(["t", "row"], kind="stable")
    total = len(s)
    if total > 60:
        s = s.iloc[::2]
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    key, skipped = [], 0
    for num, q in enumerate(s.itertuples(), 1):
        name, sg = f"W{num:02d}", 1 if q.side.lower() == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N, side=q.side, entry_utc=q.entry_utc, reason=q.reason))
        skipped += not picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        if not a <= num <= b:
            continue

        def span(f, before, after):
            il = max(f.index.searchsorted(q.tl, side="right") - 1, 0)
            ie = max(f.index.searchsorted(q.t, side="right") - 1, 0)
            iz = max(f.index.searchsorted(q.out, side="right") - 1, ie)
            return f.iloc[max(il - before, 0):min(iz, ie + after) + 1]

        f1 = m1[(m1.index >= q.t - pd.Timedelta(minutes=90)) & (m1.index <= q.t + pd.Timedelta(minutes=180))]
        got = sg * (q.out_price - q.entry_price) * 100
        fig = plt.figure(figsize=(16, 13), dpi=100)
        fig.text(.05, .98, f"{name}  {q.side.upper()}({'買い' if sg > 0 else '売り'})  損切り {q.stop_pips:.1f} pips"
                           f" / 利確 {q.target_pips:.1f} pips / 倍率 {q.rr:.2f} / 待ち {q.wait_hours:.1f} 時間   "
                           f"結果: {WHY[q.reason]} {got:+.1f} pips(費用前)", fontsize=15, va="center")
        fig.text(.05, .957, f"{picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)}      実験 / 売買未使用  "
                            f"入った時刻 {q.t:%Y-%m-%d %H:%M} UTC  青の三角 = 切り替え後の入り  灰の丸 = 元の遅い入り  紫の X = 出た所",
                 fontsize=11, va="center")
        a4, a1, am = (fig.add_axes([.055, y, .93, ht]) for y, ht in ((.69, .24), (.39, .26), (.03, .32)))
        panel(a4, span(h4, 60, 60), q, sg, pd.Timedelta(hours=4), "4時間足 Bid + SMA20", avg=True)
        panel(a1, span(h1, 48, 120), q, sg, pd.Timedelta(hours=1), "60分足 Bid + ボリンジャー(20, 2σ)", band=True)
        panel(am, f1, q, sg, pd.Timedelta(minutes=1), "1分足 Bid + SMA20  入る 90 分前〜180 分後", avg=True, fit=True)
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r56_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Entered rows of r56_switch.csv in entry_utc order"
                 f"{' (every 2nd)' if total > 60 else ''}.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("entries", total, "scenes", len(s), "skip(rr<2)", skipped, "drawn", a, b,
          "pngs", len(list(DOC.glob("W*.png"))))


if __name__ == "__main__":
    main()
