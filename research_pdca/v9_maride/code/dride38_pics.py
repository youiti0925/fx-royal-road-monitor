"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride38_pullback.csv の 12 本(別々の入りを入る時刻順に並べて等間隔)の 5 分足の絵。
  python -B research_pdca/v9_maride/code/dride38_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
ROOT = CODE.parents[2]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(ROOT / "research_pdca" / "bb_playbook" / "code"))
sys.path.insert(0, str(ROOT / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402
from dride35_entries import TAB, M, sides                                    # noqa: E402

plt, Image = D.plt, D.Image
DOC = ROOT / "docs" / "research" / "v9_maride" / "dride38"


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(TAB / "dride38_pullback.csv", comment="#", parse_dates=["entry_utc"])
    tg = pd.read_csv(TAB / "dride37_path.csv", comment="#", usecols=["row", "N", "attempt", "target"])
    d = d.merge(tg, on=["row", "N", "attempt"], validate="one_to_one")
    u = d.sort_values(["entry_utc", "row"], kind="stable").drop_duplicates(["side", "entry_utc", "stop_price"])
    s = u.iloc[np.linspace(0, len(u) - 1, 12).round().astype(int)]
    m1, five = sides()
    five_open = {w: m1[w + "Open"].resample("5min").first() for w in ("Bid", "Ask")}
    for num, q in enumerate(s.itertuples(index=False), 1):
        sg = 1 if q.side == "BUY" else -1
        word = "Bid" if sg > 0 else "Ask"
        f = five[word]
        f = f[(f.index >= q.entry_utc - 180 * M) & (f.index < q.entry_utc + 240 * M)]
        n = len(f)
        x = np.arange(n)
        fig = plt.figure(figsize=(16, 11), dpi=100)
        ax = fig.add_axes([.05, .28, .83, .65])
        o = five_open[word].reindex(f.index)
        D.candles(ax, x, o.values, f.High.values, f.Low.values, f.Close.values, "#1a9850", "#d73027")
        lo = min(f.Low.min(), q.entry_price, q.stop_price)
        hi = max(f.High.max(), q.entry_price, q.stop_price)
        pad = (hi - lo) * .06
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_xlim(-1, n + 1)
        enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
        lines_at = ((q.entry_price, "#0050d0", "-", enter), (q.broken_level, "#e08000", "-", "抜けた線"),
                    (q.base_mid, "#7030a0", "-.", "中ほど"), (q.stop_price, "#d00000", "--", "損切り"))
        gap, ty = (hi - lo + 2 * pad) * .03, []
        for val, *_ in sorted(lines_at, key=lambda z: z[0]):       # 名前が重ならないように上へずらす
            ty.append(max(val, ty[-1] + gap) if ty else val)
        for (val, color, style, text), y in zip(sorted(lines_at, key=lambda z: z[0]), ty):
            ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
            ax.text(n + 1.5, y, f"{text} {val:.3f}", color=color, fontsize=10, va="center", clip_on=False)
        k = int((f.index < q.entry_utc).sum()) - .5
        ax.axvline(k, color="#0050d0", lw=1.2, ls=":")
        ax.plot(k, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="#0050d0", mec="black", ls="")
        for mins, level, color, mark in ((q.t_back_to_broken_min, q.broken_level, "#e08000", "o"),
                                         (q.t_back_to_mid_min, q.base_mid, "#7030a0", "D"),
                                         (q.t_back_to_stop_min, q.stop_price, "#d00000", "X")):
            if pd.notna(mins):
                t = q.entry_utc + (mins - 1) * M
                i = f.index.searchsorted(t.floor("5min"))
                ax.plot(i, level, marker=mark, ms=11, color=color, mec="black", ls="", zorder=8)
        ticks = list(range(0, n, max(n // 12, 1)))
        ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
        ax.ticklabel_format(axis="y", useOffset=False, style="plain")
        head = picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.05, .975, f"Q{num:02d}  {q.side}({'買い' if sg > 0 else '売り'})  row {q.row} N {q.N} 回目 {q.attempt}    "
                            f"{head}", fontsize=14, color="black" if ok else "#d00000")
        fig.text(.05, .945, f"実験 / 売買未使用   5分足 {word}   入る {q.entry_utc:%Y-%m-%d %H:%M} UTC(点線)   "
                            "印は最初に触った足(○抜けた線 ◇中ほど ×損切り)。損切り・出口は無視して測る", fontsize=10)

        def v(name, sign=True):
            val = getattr(q, name)
            return "なし" if pd.isna(val) else (f"{val:+.1f}" if sign else f"{val:.0f}")

        lines = [f"入る {q.entry_price:.3f} / 損切り {q.stop_price:.3f}({q.stop_pips:.1f} pips)/ 抜けた線 "
                 f"{q.broken_level:.3f} / 中ほど {q.base_mid:.3f}",
                 f"触るまでの分(240 分以内): 抜けた線 {v('t_back_to_broken_min', False)} / 中ほど "
                 f"{v('t_back_to_mid_min', False)} / 損切り {v('t_back_to_stop_min', False)}",
                 f"抜けた線に戻る前の最大の伸び {v('max_fav_before_broken_pips')} / 240 分の一番深い逆行 "
                 f"{v('deepest_240_pips')} pips"]
        for name, ja in (("broken", "抜けた線"), ("mid", "中ほど")):
            stop_hit = getattr(q, f"hit_stop_after_{name}_240")
            lines.append(f"{ja}に触った後: 有利 60分 {v(f'fav_after_{name}_60')} / 240分 {v(f'fav_after_{name}_240')}、"
                         f"不利 60分 {v(f'adv_after_{name}_60')} / 240分 {v(f'adv_after_{name}_240')}、損切り値に触れた "
                         f"{'なし' if pd.isna(stop_hit) else ('はい' if stop_hit else 'いいえ')}、240分後の終値 "
                         f"{v(f'close_after_{name}_240')}(線から pips。絵の右端より先を含むことがある)")
        fig.text(.05, .21, "\n".join(lines), fontsize=12, va="top", linespacing=1.8,
                 bbox=dict(facecolor="#f4f4f4", edgecolor="#888888", pad=8))
        path = DOC / f"Q{num:02d}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (path.name, path.stat().st_size)
    print("pics", len(s))


if __name__ == "__main__":
    main()
