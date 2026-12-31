"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 65 回の絵:入る 3 時間前から入って 4 時間後までの 5 分足に、入る値段・損切り・破った 12 本の線・その半分の線と、
最初に触れた所を描く。別々の入り(向き・入る時刻・損切りが同じ物は 1 回)から入る時刻順に等間隔で 12 件。
  python -B research_pdca/bb_playbook/code/r65_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
from r30_pics import bars                                                    # noqa: E402
from r53_stops import TAB, ROOT                                              # noqa: E402
from r65_pullback import table                                               # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image = D.plt, D.Image
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r65"
mi = pd.Timedelta(minutes=1)


def txt(v, fmt="{:+.1f}"):
    return "なし" if pd.isna(v) else fmt.format(v)


def box(q):
    lines = [f"破った線 {q.broken_level:.3f} / 半分の線 {q.base_mid:.3f}",
             "入ってから最初に触れるまで(分):",
             f"  破った線 {txt(q.t_back_to_broken_min, '{:.0f}')} / 半分 {txt(q.t_back_to_mid_min, '{:.0f}')}"
             f" / 損切り {txt(q.t_back_to_stop_min, '{:.0f}')}",
             f"破った線に触れる前の最大 {txt(q.max_fav_before_broken_pips)} pips",
             f"240分の一番深い所 {txt(q.deepest_240_pips)} pips(入る値段から)"]
    for k, name in (("broken", "破った線"), ("mid", "半分の線")):
        g = lambda c: getattr(q, c.format(k))
        hit = g("hit_stop_after_{}_240")
        lines += [f"{name}に触れた後(その線からの pips)",
                  f"  順 60分 {txt(g('fav_after_{}_60'))} / 240分 {txt(g('fav_after_{}_240'))}",
                  f"  逆 60分 {txt(g('adv_after_{}_60'))} / 240分 {txt(g('adv_after_{}_240'))}",
                  f"  240分後の終値 {txt(g('close_after_{}_240'))} / 損切りに触れた "
                  f"{'なし' if pd.isna(hit) else ('はい' if hit else 'いいえ')}"]
    return "\n".join(lines)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    fr, o = table()
    o["t"] = pd.to_datetime(o.entry_utc)
    d = o.sort_values(["t", "row"], kind="stable").drop_duplicates(["side", "entry_utc", "stop_price"])
    s = d.iloc[np.round(np.linspace(0, len(d) - 1, 12)).astype(int)]
    for num, q in enumerate(s.itertuples(index=False), 1):
        sg = 1 if q.side.lower() == "buy" else -1
        one = fr[sg][0]
        one = one[(one.index >= q.t - 180 * mi) & (one.index < q.t + 240 * mi)]
        f = bars(one.rename(columns=dict(o="bo", h="bh", l="bl", c="bc")), 5)
        n = len(f)
        x = np.arange(n)
        fig = plt.figure(figsize=(16, 9), dpi=100)
        ax = fig.add_axes([.055, .07, .66, .82])
        D.candles(ax, x, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
        lo = min(f.bl.min(), q.entry_price, q.stop_price)
        hi = max(f.bh.max(), q.entry_price, q.stop_price)
        pad = (hi - lo) * .07
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_xlim(-2, n * 1.2)
        enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
        levels = ((q.entry_price, "#0050d0", "-", enter), (q.broken_level, "#e08000", "-", "破った線"),
                  (q.base_mid, "#7030a0", "-.", "半分の線"), (q.stop_price, "#d00000", "--", "損切り"))
        gap, ylab = (hi - lo + 2 * pad) * .028, []
        for val, color, style, name in levels:                 # 値段の名前は重ならないようにずらす
            ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
            y = val
            while any(abs(y - u) < gap for u in ylab):
                y += gap / 4 * (1 if sg < 0 else -1)
            ylab.append(y)
            ax.text(n * 1.01, y, f"{name} {val:.3f}", color=color, fontsize=10, va="center", zorder=7,
                    bbox=dict(facecolor="white", edgecolor="none", pad=1))
        start = f.index.values
        k = int(np.searchsorted(start, np.datetime64(q.t))) - .5           # 入る時刻(足と足の間)
        ax.axvline(k, color="#0050d0", lw=1.2, ls=":", zorder=4)
        ax.plot(k, q.entry_price, marker="^" if sg > 0 else "v", ms=12, color="#0050d0", mec="black", ls="", zorder=8)
        for tm, val, mark, color in ((q.t_back_to_broken_min, q.broken_level, "o", "#e08000"),
                                     (q.t_back_to_mid_min, q.base_mid, "D", "#7030a0"),
                                     (q.t_back_to_stop_min, q.stop_price, "X", "#d00000")):
            if pd.isna(tm):
                continue
            touch = q.t + (int(tm) - 1) * mi                               # 触れた 1 分足の始まり
            i = int(np.searchsorted(start, np.datetime64(touch), side="right")) - 1
            ax.plot(i, val, marker=mark, ms=12, color=color, mec="black", ls="", zorder=9)
        ticks = list(range(0, n, 12))
        ax.set_xticks(ticks, [f"{f.index[i]:%m-%d\n%H:%M}" for i in ticks], fontsize=9)
        ax.ticklabel_format(axis="y", useOffset=False, style="plain")
        head = picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.055, .965, f"Q{num:02d}  {q.side.upper()}({'買い' if sg > 0 else '売り'})  損切り {q.stop_pips:.1f} "
                             f"pips / 利確 {q.target:.3f}    {head}", fontsize=14, va="center",
                 color="black" if ok else "#d00000")
        fig.text(.055, .93, f"実験 / 売買未使用   5分足 {'Bid' if sg > 0 else 'Ask'}   入る {q.t:%Y-%m-%d %H:%M} UTC"
                            "(点線・青の三角)   丸=破った線 / ひし形=半分の線 / ×=損切り に最初に触れた足",
                 fontsize=10, va="center")
        fig.text(.73, .87, box(q), fontsize=11, va="top", linespacing=1.6,
                 bbox=dict(facecolor="#f4f4f4", edgecolor="gray", pad=8))
        path = DOC / f"Q{num:02d}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (path, path.stat().st_size)
        print(path.name, q.row, q.N, q.attempt, q.entry_utc)


if __name__ == "__main__":
    main()
