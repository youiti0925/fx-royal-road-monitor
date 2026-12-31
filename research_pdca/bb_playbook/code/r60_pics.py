"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 60 回の絵:先を隠した絵。r59_entries.csv の別々の入り(向き・入る時刻・損切りが同じ物は 1 回)から、
r59_key.csv で描いた物を除き、入る時刻順に 2 つに 1 つ。どのパネルも入る時刻までに終わった足だけを描く。
出た時刻・出た値段・理由の列は読み込まない。
  python -B research_pdca/bb_playbook/code/r60_pics.py [開始 終了]"""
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
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r60"
COLS = ["row", "N", "side", "late_utc", "target", "attempt", "entry_utc", "entry_price", "wait_min",
        "stop_price", "stop_pips", "target_pips", "rr"]                      # 結果の列は読まない
SAME = ["side", "entry_utc", "stop_price"]


def select():
    d = pd.read_csv(TAB / "r59_entries.csv", comment="#", usecols=COLS)
    d = d[d.attempt >= 1].copy()
    d["t"] = pd.to_datetime(d.entry_utc)
    k = pd.read_csv(TAB / "r59_key.csv", comment="#", usecols=["row", "N", "attempt"])
    keyed = d.merge(k, on=["row", "N", "attempt"])
    assert len(keyed) == len(k), ("keyed not matched", len(keyed), len(k))
    drawn = set(map(tuple, keyed[SAME].values.tolist()))
    s = d.sort_values(["t", "row"], kind="stable").drop_duplicates(SAME)
    s = s[[tuple(v) not in drawn for v in s[SAME].values.tolist()]]
    return s.iloc[::2]


def panel(ax, f, minutes, q, sg, title, band=None, broke=False, fit=False):
    """f の index は足の始まり。全部の足が入る時刻までに終わっていること。"""
    ends = f.index + pd.Timedelta(minutes=minutes)
    assert len(f) and ends.max() <= q.t, ("future bar", q.row, q.N, minutes, ends.max(), q.t)
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    ys = [f.l.min(), f.h.max(), q.entry_price, q.stop_price]
    if not fit:
        ys.append(q.target)
    if band:
        ax.plot(x, f["mid"].values, color="#e08000", lw=1, zorder=1.5)
        if band == "bb":
            for col in ("up", "dn"):
                ax.plot(x, f[col].values, color="#3060c0", lw=1, zorder=1.5)
            ys += [f.dn.min(), f.up.max()]
        else:
            ys += [f["mid"].min(), f["mid"].max()]
    lo, hi = np.nanmin(ys), np.nanmax(ys)
    pad = (hi - lo) * .07
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-n * .02 - 1, n * 1.13)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    for val, color, style, text in (
            (q.entry_price, "#0050d0", "-", f"{enter} {q.entry_price:.3f}"),
            (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}"),
            (q.target, "#008a2e", "--", f"利確 {q.target:.3f}")):
        if not lo - pad <= val <= hi + pad:
            up = val > hi
            ax.text(.995, .97 if up else .03, f"利確 {val:.3f}(あと {abs(val - q.entry_price) * 100:.0f} p){'↑' if up else '↓'}",
                    transform=ax.transAxes, color=color, fontsize=11, ha="right", va="top" if up else "bottom",
                    zorder=7, bbox=dict(facecolor="white", edgecolor=color, pad=2))
            continue
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.005, val, text, color=color, fontsize=9, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    if broke:                                     # 抜かれた 12 本の高値(売りは安値)。最後の足が合図の足
        k = n - 1
        assert k >= 12 and ends[k] == q.t, ("5m signal bar", q.row, q.N)
        assert abs(f.c.iat[k] - q.entry_price) < 1e-6, ("entry != signal close", q.row, q.N)
        before = f.iloc[k - 12:k]
        level = before.h.max() if sg > 0 else before.l.min()
        assert sg * (f.c.iat[k] - level) > 0, ("not broken", q.row, q.N)
        ax.plot([k - 12.4, k + .4], [level, level], color="#8000c0", lw=2, zorder=6)
        ax.axvspan(k - 12.5, k - .5, color="#8000c0", alpha=.07, zorder=0)
        ax.text(k - 12.4, level, f"直前12本の{'高値' if sg > 0 else '安値'} {level:.3f}", color="#8000c0",
                fontsize=10, va="bottom" if sg > 0 else "top", zorder=7)
    ax.plot(n - 1, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="#0050d0", mec="black", ls="", zorder=8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(f"{title}   最後の足の終わり {ends.max():%m-%d %H:%M}", fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    s = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    m = load().set_index("t")
    px = {sg: m[[p + c for c in ("Open", "High", "Low", "Close")]].set_axis(list("ohlc"), axis=1)
          for sg, p in ((1, "Bid"), (-1, "Ask"))}
    ren = dict(o="bo", h="bh", l="bl", c="bc")

    def resample(f, minutes):
        return bars(f.rename(columns=ren), minutes).set_axis(list("ohlc"), axis=1)

    big = {mins: resample(px[1], mins) for mins in (240, 60)}
    for f in big.values():                        # 線は各足の終値まで(後ろを見ない)
        mid, sd = f.c.rolling(20).mean(), f.c.rolling(20).std(ddof=0)
        f["mid"], f["up"], f["dn"] = mid, mid + 2 * sd, mid - 2 * sd
    m5 = {sg: resample(px[sg], 5) for sg in px}
    key, skipped = [], 0
    mi = pd.Timedelta(minutes=1)
    for num, q in enumerate(s.itertuples(index=False), 1):
        name, sg = f"B{num:02d}", 1 if q.side.lower() == "buy" else -1
        key.append(dict(name=name, row=q.row, N=q.N, attempt=q.attempt, side=q.side, entry_utc=q.entry_utc))
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        skipped += not ok
        if not a <= num <= b:
            continue
        done = lambda f, mins: f.loc[:q.t - mins * mi]     # 入る時刻までに終わった足
        f240 = done(big[240], 240).iloc[-60:]
        f60 = done(big[60], 60).iloc[-96:]
        f5 = done(m5[sg], 5)
        f5 = f5.iloc[min(f5.index.searchsorted(q.t - pd.Timedelta(hours=4)), len(f5) - 13):]
        f1 = done(px[sg], 1)
        f1 = f1[f1.index >= q.t - 90 * mi]
        word = "Bid" if sg > 0 else "Ask"
        fig = plt.figure(figsize=(16, 15), dpi=100)
        head = picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
        fig.text(.05, .985, head, fontsize=15, va="center", color="black" if ok else "#d00000")
        fig.text(.05, .965, f"{name}  {q.side.upper()}({'買い' if sg > 0 else '売り'})  損切り {q.stop_pips:.1f} pips / "
                            f"利確 {q.target_pips:.1f} pips / 倍率 {q.rr:.2f} / 待ち {q.wait_min:.0f} 分", fontsize=14, va="center")
        fig.text(.05, .947, f"実験 / 売買未使用   入る時刻 {q.t:%Y-%m-%d %H:%M} UTC(ここより後は描いていない)   "
                            f"青の三角 = 入り   紫の線 = 抜いた直前12本   橙 = 20本平均", fontsize=10, va="center")
        boxes = ((.745, .18), (.51, .195), (.215, .255), (.03, .145))
        axes = [fig.add_axes([.055, y, .93, ht]) for y, ht in boxes]
        for ax, f, mins, title, kw in (
                (axes[0], f240, 240, "4時間足 Bid + 20本平均", dict(band="sma")),
                (axes[1], f60, 60, "60分足 Bid + ボリンジャー(20, 2σ)", dict(band="bb")),
                (axes[2], f5, 5, f"5分足 {word}  直前 4 時間", dict(broke=True, fit=True)),
                (axes[3], f1, 1, f"1分足 {word}  直前 90 分", dict(fit=True))):
            panel(ax, f, mins, q, sg, title, **kw)
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r60_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Future-hidden pictures. Every 2nd distinct entry "
                 "(side+entry_utc+stop_price, entry_utc order) of r59_entries.csv not in r59_key.csv.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("pics", len(s), "skip(rr<2)", skipped, "drawn", a, b, "pngs", len(list(DOC.glob("B*.png"))))


if __name__ == "__main__":
    main()
