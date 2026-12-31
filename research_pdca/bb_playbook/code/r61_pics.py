"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 61 回の絵の見本:r61_path.csv の 1, 29, 57, 85, 113, 141 行目(結果では選ばない)。5 分足(買いは Bid、売りは Ask)、
入る 1 時間前〜8 時間後。合計・平均・勝率は出さない。
  python -B research_pdca/bb_playbook/code/r61_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
from r53_stops import load, TAB, ROOT                                        # noqa: E402
from r61_path import CHECK, MI                                               # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image = D.plt, D.Image
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r61"
WHY = dict(stop="損切り", target="利確", life_end="10日で終了")


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m = load().set_index("t")
    m5 = {sg: m[[p + c for c in ("Open", "High", "Low", "Close")]].set_axis(list("ohlc"), axis=1)
          .resample("5min").agg(dict(o="first", h="max", l="min", c="last")).dropna()
          for sg, p in ((1, "Bid"), (-1, "Ask"))}
    d = pd.read_csv(TAB / "r61_path.csv", comment="#")
    target = pd.read_csv(TAB / "r59_entries.csv", comment="#")
    target = target[target.attempt >= 1].target.values
    for num, i in enumerate(range(0, 6 * 28, 28), 1):
        q = d.iloc[i]
        sg = 1 if q.side.lower() == "buy" else -1
        entry, out = pd.Timestamp(q.entry_utc), pd.Timestamp(q.out_utc)
        tgt = float(target[i])
        f = m5[sg]
        f = f[(f.index >= entry - 60 * MI) & (f.index < entry + 480 * MI)]
        n = len(f)
        at = lambda ts: int(f.index.searchsorted(ts, side="right")) - 1
        fig = plt.figure(figsize=(16, 9), dpi=100)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, tgt)[0]
        fig.text(.05, .975, picture_gate.headline(sg, q.entry_price, q.stop_price, tgt), fontsize=14, va="center",
                 color="black" if ok else "#d00000")
        got = sg * (q.out_price - q.entry_price) * 100
        fig.text(.05, .942, f"P{num:02d} (表の {i + 1} 行目) {q.side.upper()} {int(q.attempt)} 回目  入った "
                            f"{entry:%Y-%m-%d %H:%M} UTC  5分足 {'Bid' if sg > 0 else 'Ask'}  実験 / 売買未使用   "
                            f"出た: {out:%m-%d %H:%M} {WHY[q.reason]} {got:+.1f} pips(費用前)",
                 fontsize=12, va="center")
        ax = fig.add_axes([.055, .07, .85, .83])
        D.candles(ax, pd.RangeIndex(n).values, f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
        lo, hi = f.l.min(), f.h.max()
        pad = (hi - lo) * .1
        lo, hi = lo - pad, hi + pad
        ax.set_ylim(lo, hi)
        ax.set_xlim(-1.5, n + .5)
        for val, color, style, text in (
                (q.entry_price, "#0050d0", "-", picture_gate.entry_label(sg, q.entry_price, q.stop_price, tgt)),
                (q.stop_price, "#d00000", "--", "損切り")):
            if lo <= val <= hi:
                ax.axhline(val, color=color, ls=style, lw=1.1)
                ax.text(n + 1, val, f"{text}\n{val:.3f}", color=color, fontsize=10, va="center")
            else:                       # 縦の幅はろうそくだけで決めるので、外の線は文で出す
                up = val > hi
                ax.text(.995, .97 if up else .012, f"{text} {val:.3f} は絵の{'上' if up else '下'}の外",
                        transform=ax.transAxes, color=color, fontsize=11, ha="right", va="top" if up else "bottom",
                        bbox=dict(facecolor="white", edgecolor=color, pad=2), zorder=11)
        if f.index[-1] < entry + 475 * MI - 30 * MI:
            ax.text(.005, .97, f"足は {f.index[-1]:%m-%d %H:%M} まで\n(週末などで値段がない)", transform=ax.transAxes,
                    fontsize=11, va="top", bbox=dict(facecolor="white", edgecolor="black", pad=2), zorder=11)
        # 入る足の左端 = 入る時刻。縦線は時刻の左端に引く。
        left = lambda ts: int(f.index.searchsorted(ts)) - .5
        ax.axvline(left(entry), color="#0050d0", lw=1)
        ax.plot(left(entry), q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="#0050d0", mec="black", zorder=8)
        for k, t in enumerate(CHECK):
            x = left(entry + t * MI)
            pl = q[f"pl_{t}"]
            word = f"{pl:+.1f}" if pd.notna(pl) else "出た後"
            ax.axvline(x, color="#777777", ls=":", lw=1)
            ax.text(x, hi - (hi - lo) * (.02 + .055 * (k % 3)), f"{t}分 {word}", fontsize=10, ha="center", va="top",
                    bbox=dict(facecolor="white", edgecolor="#777777", pad=2), zorder=7)
        if f.index[0] <= out < entry + 480 * MI:
            ax.plot(at(out), q.out_price, marker="X", ms=12, color="#ff00ff", mec="black", zorder=9)
        ru = q.reentry_utc_120
        if pd.isna(ru):
            note = "120分の入り直し: なし" if q.alive_120 else "120分の入り直し: 対象外(120分より前に出た)"
        else:
            ru, rp = pd.Timestamp(ru), float(q.reentry_price_120)
            note = f"120分の入り直し(紫の★): {ru:%m-%d %H:%M} {rp:.3f}"
            if ru <= entry + 480 * MI:
                ax.plot(at(ru - MI), rp, marker="*", ms=17, color="#8000c0", mec="black", zorder=10)
            else:
                note += "(絵の外)"
        ax.text(.005, .012, note, transform=ax.transAxes, fontsize=11, color="#8000c0",
                bbox=dict(facecolor="white", edgecolor="#8000c0", pad=2), zorder=11)
        ticks = list(range(0, n, max(n // 10, 1)))
        ax.set_xticks(ticks, [f"{f.index[k]:%m-%d %H:%M}" for k in ticks], fontsize=9)
        ax.ticklabel_format(axis="y", useOffset=False, style="plain")
        path = DOC / f"P{num:02d}.png"
        fig.savefig(path)
        plt.close(fig)
        if path.stat().st_size > 300_000:
            Image.open(path).convert("RGB").quantize(128, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000
        print(path.name, path.stat().st_size, n)


if __name__ == "__main__":
    main()
