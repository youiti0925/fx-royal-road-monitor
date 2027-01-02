"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 54 回の絵:r53_stops.csv の元の損切りが 40 pips 以上・倍率 2 以上の場面を全部(結果では選ばない)。
上から 4 時間足、60 分足(ボリンジャー)、1 分足。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r54_pics.py [開始 終了]"""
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
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r54"
WHY = dict(stop="損切り", target="利確", life_end="10日で終了")


def panel(ax, f, q, sg, step, title, band=False, avg=False, fit=False):
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    ys = [f.bl.min(), f.bh.max(), q.late_price, q.stop_price_orig, q.target]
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
    enter = picture_gate.entry_label(sg, q.late_price, q.stop_price_orig, q.target)
    for val, color, style, text in (
            (q.late_price, "black", "-", f"{enter} {q.late_price:.3f}"),
            (q.stop_price_orig, "#d00000", "--", f"損切り {q.stop_pips_orig:.1f} p"),
            (q.target, "#008a2e", "--", f"利確 {sg * (q.target - q.late_price) * 100:.1f} p")):
        if fit and color != "black" and not lo - pad <= val <= hi + pad:
            up = val > hi
            word = "利確" if color == "#008a2e" else "損切り"
            ax.text(.995, .97 if up else .03, f"{word}まで {abs(val - q.late_price) * 100:.0f} p {'↑' if up else '↓'}",
                    transform=ax.transAxes, color=color, fontsize=11, ha="right", va="top" if up else "bottom",
                    zorder=7, bbox=dict(facecolor="white", edgecolor=color, pad=2))
            continue
        ax.axhline(val, color=color, ls=style, lw=1.2, zorder=2)
        ax.text(n * 1.01, val, text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    # 入る時刻・出る時刻を含む足の位置(足の無い時間は次の足の手前)
    at = lambda ts: max(f.index.searchsorted(ts, side="right") - 1, 0)
    ie = at(q.t)
    ax.axvline(ie, color="black", ls=":", lw=1, zorder=2)
    ax.plot(ie, q.late_price, marker="^" if sg > 0 else "v", ms=9, color="#0050d0", mec="black", ls="", zorder=8)
    out = pd.Timestamp(q.out_utc_orig)
    if f.index[0] <= out < f.index[-1] + step:
        ax.plot(at(out), q.out_price_orig, marker="X", ms=11, color="#ff00ff", mec="black", ls="", zorder=9)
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
    d = pd.read_csv(TAB / "r53_stops.csv", comment="#")
    d = d[(d.stop_pips_orig >= 40) & (d.rr_orig >= 2)].copy()
    d["t"] = pd.to_datetime(d.late_utc)
    s = d.sort_values(["t", "row"], kind="stable")
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    key = []
    for num, q in enumerate(s.itertuples(), 1):
        name, sg = f"L{num:02d}", 1 if q.side.lower() == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N, side=q.side, late_utc=q.late_utc, reason_orig=q.reason_orig))
        if not a <= num <= b:
            continue
        out = pd.Timestamp(q.out_utc_orig)

        def span(f, before, after):
            ie = max(f.index.searchsorted(q.t, side="right") - 1, 0)
            iz = max(f.index.searchsorted(out, side="right") - 1, ie)
            return f.iloc[max(ie - before, 0):min(iz, ie + after) + 1]

        f1 = m1[(m1.index >= q.t - pd.Timedelta(minutes=90)) & (m1.index <= q.t + pd.Timedelta(minutes=180))]
        gain = sg * (q.target - q.late_price) * 100
        got = sg * (q.out_price_orig - q.late_price) * 100
        hours = (out - q.t).total_seconds() / 3600
        fig = plt.figure(figsize=(16, 13), dpi=100)
        fig.text(.05, .98, f"{name}  {q.side.upper()}({'買い' if sg > 0 else '売り'})  損切り {q.stop_pips_orig:.1f} pips"
                           f" / 利確 {gain:.1f} pips / 倍率 {q.rr_orig:.2f}   結果: {WHY[q.reason_orig]} {got:+.1f} pips"
                           f"(費用前)  出るまで {hours:.1f} 時間", fontsize=15, va="center")
        fig.text(.05, .957, f"{picture_gate.headline(sg, q.late_price, q.stop_price_orig, q.target)}      "
                            f"実験 / 売買未使用  入った時刻 {q.t:%Y-%m-%d %H:%M} UTC  紫の X = 出た所",
                 fontsize=11, va="center")
        a4, a1, am = (fig.add_axes([.055, y, .93, ht]) for y, ht in ((.69, .24), (.39, .26), (.03, .32)))
        panel(a4, span(h4, 60, 60), q, sg, pd.Timedelta(hours=4), "4時間足 Bid + SMA20", avg=True)
        panel(a1, span(h1, 72, 120), q, sg, pd.Timedelta(hours=1), "60分足 Bid + ボリンジャー(20, 2σ)", band=True)
        panel(am, f1, q, sg, pd.Timedelta(minutes=1), "1分足 Bid + SMA20  入る 90 分前〜180 分後", avg=True, fit=True)
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r54_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. r53_stops.csv rows with stop_pips_orig>=40 and rr_orig>=2, "
                 "in late_utc order.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("scenes", len(s), "drawn", a, b, "pngs", len(list(DOC.glob("L*.png"))),
          "max bytes", max(f.stat().st_size for f in DOC.glob("L*.png")))


if __name__ == "__main__":
    main()
