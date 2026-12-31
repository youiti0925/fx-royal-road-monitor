"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
損切りに掛かった抜けの入りを、掛かった所までで切った絵(その先は隠す)。反対向きの入る値段 = 掛かった損切り。
失敗した入り(向き・入る時刻・損切りが同じ物は 1 回)を入る時刻順に 4 つに 1 つ(先頭から)。
利確は決めていないので picture_gate は「入る」にしない(その名前をそのまま線に出す)。
dride39_after_fail.csv は読まない。
  python -B research_pdca/v9_maride/code/dride39_pics.py [開始 終了]"""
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
from dride33_horizon import load, TAB                                        # noqa: E402
from dride39_after_fail import failed, levels                                # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image = D.plt, D.Image
DOC = ROOT / "docs" / "research" / "v9_maride" / "dride39"
mi = pd.Timedelta("1min")
NO_TARGET = float("nan")                                  # 利確は決めていない


def resample(f, minutes):
    return f.resample(f"{minutes}min").agg(dict(o="first", h="max", l="min", c="last")).dropna()


def panel(ax, f, q, sg, opp_stop, title, bb=False):
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    e, old = q.stop_price, q.entry_price
    ys = [f.l.min(), f.h.max(), old, e, opp_stop]
    if bb:
        ax.plot(x, f["mid"].values, color="#e08000", lw=1, zorder=1.5)
        for col in ("up", "dn"):
            ax.plot(x, f[col].values, color="#3060c0", lw=1, zorder=1.5)
        ys += [f.dn.min(), f.up.max()]
    lo, hi = np.nanmin(ys), np.nanmax(ys)
    pad = (hi - lo) * .07
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-n * .02 - 1, n * 1.22)
    enter = picture_gate.entry_label(sg, e, opp_stop, NO_TARGET)
    for val, color, style, text in (
            (old, "#777777", "-", f"元の入り {old:.3f}"),
            (e, "#0050d0", "-", f"掛かった損切り=反対向き {e:.3f}\n{enter}"),
            (opp_stop, "#d00000", "--", f"反対向きの損切り {opp_stop:.3f}")):
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.005, val, text, color=color, fontsize=9, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1, alpha=.85))
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(f"{title}   最後の 1 分足 {q.out_utc:%m-%d %H:%M}(そこで切る)", fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m = load()
    s = failed().iloc[::4]
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    key = []
    for num, q in enumerate(s.itertuples(index=False), 1):
        name = f"K{num:02d}"
        key.append(dict(name=name, row=q.row, N=q.N, attempt=int(q.attempt), side=q.side, entry_utc=q.entry_utc))
        if not a <= num <= b:
            continue
        cut = m.loc[q.out_utc - pd.Timedelta("20D"):q.out_utc]        # ここで切ってから足を作る
        assert cut.index.max() <= q.out_utc, ("future bar", q.row, q.N)
        sg, word, _, opp_stop, risk = levels(q, cut)
        opp = "BUY" if sg > 0 else "SELL"
        px = {p: cut[[p + c for c in ("Open", "High", "Low", "Close")]].set_axis(list("ohlc"), axis=1)
              for p in ("Bid", "Ask")}
        h1 = resample(px["Bid"], 60)
        mid, sd = h1.c.rolling(20).mean(), h1.c.rolling(20).std(ddof=0)
        h1["mid"], h1["up"], h1["dn"] = mid, mid + 2 * sd, mid - 2 * sd
        f60 = h1.iloc[-96:]
        f5 = resample(px[word], 5)
        f5 = f5[f5.index >= (q.entry_utc - 180 * mi).floor("5min")]
        f1 = px[word]
        f1 = f1[f1.index > q.out_utc - 60 * mi]
        assert max(f.index.max() for f in (f60, f5, f1)) <= q.out_utc
        assert picture_gate.check(sg, q.stop_price, opp_stop, NO_TARGET)[1] == risk
        fig = plt.figure(figsize=(16, 14), dpi=100)
        fig.text(.05, .98, f"{name}  反対向き {opp}({'買い' if sg > 0 else '売り'})   反対向きの損切りまで {risk:.1f} pips   "
                           f"入りから掛かるまで {int((q.out_utc - q.entry_utc) / mi)} 分", fontsize=16, va="center")
        fig.text(.05, .956, "利確は未定(2 倍あるか確かめられないので「入る」とは描かない)", fontsize=14, va="center",
                 color="#d00000")
        fig.text(.05, .934, f"実験 / 売買未使用   元の入り {q.side} {q.entry_utc:%Y-%m-%d %H:%M} UTC   損切りに掛かった "
                            f"{q.out_utc:%m-%d %H:%M}(絵はここまで。先は描いていない)", fontsize=10, va="center")
        boxes = ((.675, .23), (.365, .265), (.04, .28))
        axes = [fig.add_axes([.055, y, .93, ht]) for y, ht in boxes]
        for ax, f, title, bb in ((axes[0], f60, "60分足 Bid + ボリンジャー(20, 2σ)", True),
                                 (axes[1], f5, f"5分足 {word}  元の入りの 3 時間前から", False),
                                 (axes[2], f1, f"1分足 {word}  最後の 60 分", False)):
            panel(ax, f, q, sg, opp_stop, title, bb)
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "dride39_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at fail_utc. Every 4th (offset 0) failed distinct "
                 "entry (side+entry_utc+stop_price, entry_utc order).\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("pics", len(s), "drawn", a, b, "pngs", len(list(DOC.glob("K*.png"))))


if __name__ == "__main__":
    main()
