"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 53 回の絵:r53_stops.csv を late_utc 順に並べ 3 枚に 1 枚(結果では選ばない)。
  python -B research_pdca/bb_playbook/code/r53_pics.py [開始 終了]"""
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
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r53"


def panel(ax, f, q, sg, step, title):
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    ax.plot(x, f["mid"].values, color="#e08000", lw=1, zorder=1.5)
    for col in ("up", "dn"):
        ax.plot(x, f[col].values, color="#3060c0", lw=1, zorder=1.5)
    enter = picture_gate.entry_label(sg, q.late_price, q.stop_price_k2, q.target)
    levels = [(q.late_price, "black", "-", f"{enter} {q.late_price:.3f}"),
              (q.stop_price_k2, "#d00000", "--", f"損切り(2倍幅){q.stop_pips_k2:.1f} p"),
              (q.stop_price_orig, "#808080", "--", f"元の損切り {q.stop_pips_orig:.1f} p"),
              (q.target, "#008a2e", "--", f"利確 {sg * (q.target - q.late_price) * 100:.1f} p")]
    a60 = q.a60_pips / 100
    lo = min([f.bl.min(), f.dn.min(), q.late_price - a60] + [v[0] for v in levels])
    hi = max([f.bh.max(), f.up.max(), q.late_price + a60] + [v[0] for v in levels])
    pad = (hi - lo) * .08
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-n * .02 - 1, n * 1.17)
    for val, color, style, text in levels:
        ax.axhline(val, color=color, ls=style, lw=1.3, zorder=2)
        va = "center"
        other = {"#d00000": q.stop_price_orig, "#808080": q.stop_price_k2}.get(color)
        if other is not None and abs(val - other) < (hi - lo) * .05:      # 2 本の損切りの字が重ならないように
            va = "bottom" if (val > other or (val == other and color == "#d00000")) else "top"
        ax.text(n * 1.015, val, text, color=color, fontsize=10, va=va, zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    at = lambda ts: max(f.index.searchsorted(ts, side="right") - 1, 0)
    ie = at(q.t)
    ax.axvline(ie, color="black", ls=":", lw=1, zorder=2)
    ax.plot(ie, q.late_price, marker="^" if sg > 0 else "v", ms=10, color="#0050d0", mec="black", ls="",
            zorder=8, label=f"{enter}({'買い' if sg > 0 else '売り'})")
    # 60分足の平均の値幅の物差し(入る値段から損切りの側へ)
    bx, y0, y1, w = ie - max(n * .012, 1.2), q.late_price, q.late_price - sg * a60, max(n * .005, .4)
    ax.plot([bx + w, bx, bx, bx + w], [y0, y0, y1, y1], color="#7000c0", lw=2, zorder=9)
    ax.text(bx - w, (y0 + y1) / 2, f"60分足の平均の値幅 {q.a60_pips:.1f} pips", color="#7000c0", fontsize=10,
            ha="right" if ie > n * .25 else "left", va="center", zorder=10,
            **({} if ie > n * .25 else dict(position=(bx + 4 * w + n * .02, (y0 + y1) / 2))),
            bbox=dict(facecolor="white", edgecolor="#7000c0", alpha=.9, pad=1.5))
    for key, name, marker, color, ms in (("orig", "元の損切りの出口", "s", "#808080", 12),
                                         ("k2", "2倍幅の出口", "X", "#ff00ff", 11)):
        out = pd.Timestamp(getattr(q, f"out_utc_{key}"))
        px = getattr(q, f"out_price_{key}")
        why = dict(stop="損切り", target="利確", life_end="10日で終了")[getattr(q, f"reason_{key}")]
        label = f"{name}: {why} {sg * (px - q.late_price) * 100:+.1f} pips({out:%m-%d %H:%M})"
        if out < f.index[-1] + step:
            ax.plot(at(out), px, marker=marker, ms=ms, color=color, mec="black", ls="", zorder=8 if key == "k2" else 7,
                    label=label)
        else:
            ax.plot([], [], marker=marker, ms=ms, color=color, mec="black", ls="", label=label + " 図の右の外")
    ax.legend(loc="best", fontsize=10, framealpha=.9)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def banded(b):
    mid = b.bc.rolling(20).mean()
    sd = b.bc.rolling(20).std(ddof=0)
    return b.assign(mid=mid, up=mid + 2 * sd, dn=mid - 2 * sd)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    bid = load().set_index("t").rename(columns=dict(BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc"))[
        ["bo", "bh", "bl", "bc"]]
    h, five = banded(bars(bid, 60)), banded(bars(bid, 5))
    d = pd.read_csv(TAB / "r53_stops.csv", comment="#")
    d["t"] = pd.to_datetime(d.late_utc)
    s = d.sort_values(["t", "row"], kind="stable").iloc[::3]
    assert len(s) == 33, len(s)
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, 33)
    key, skip = [], 0
    for num, q in enumerate(s.itertuples(), 1):
        name, sg = f"S{num:02d}", 1 if q.side.lower() == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N, side=q.side, late_utc=q.late_utc))
        ok = picture_gate.check(sg, q.late_price, q.stop_price_k2, q.target)[0]
        skip += not ok
        if not a <= num <= b:
            continue
        ih = max(h.index.searchsorted(q.t, side="right") - 1, 0)
        last = max(pd.Timestamp(q.out_utc_k2), pd.Timestamp(q.out_utc_orig))
        iz = max(h.index.searchsorted(last, side="right") - 1, ih + 12)
        fh_ = h.iloc[max(ih - 72, 0):min(iz, ih + 240) + 1]
        f5 = five[(five.index >= q.t - pd.Timedelta(hours=3)) & (five.index <= q.t + pd.Timedelta(hours=12))]
        fig = plt.figure(figsize=(16, 12), dpi=100)
        fig.text(.05, .978, f"{name}  {q.side.upper()}({'買い' if sg > 0 else '売り'})  損切り(2倍幅){q.stop_pips_k2:.1f} "
                            f"pips / 利確 {sg * (q.target - q.late_price) * 100:.1f} pips / 倍率 {q.rr_k2:.1f}",
                 fontsize=15, va="center")
        fig.text(.05, .952, f"{picture_gate.headline(sg, q.late_price, q.stop_price_k2, q.target)}   "
                            f"   実験 / 売買未使用  入った時刻 {q.t:%Y-%m-%d %H:%M} UTC  pips は費用を引く前",
                 fontsize=12 if ok else 14, va="center", color="black" if ok else "#d00000")
        a1, a2 = (fig.add_axes([.055, y, .93, .39]) for y in (.52, .045))
        panel(a1, fh_, q, sg, pd.Timedelta(hours=1), "60分足 Bid + ボリンジャー(20, 2σ)")
        panel(a2, f5, q, sg, pd.Timedelta(minutes=5), "5分足 Bid + ボリンジャー(20, 2σ) 入る 3 時間前〜12 時間後")
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r53_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. r53_stops.csv sorted by late_utc, every 3rd from the first.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("pictures", a, b, "miokuri total", skip,
          "max bytes", max(f.stat().st_size for f in DOC.glob("S*.png")))


if __name__ == "__main__":
    main()
