"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride26_exits.csv のうち、有利に 1R 以上進んだ回から 36 回(乱数 26)の 5 分足の絵。どの降り方がどこで降りたか。合計は出さない。
  python -B research_pdca/v9_maride/code/dride26_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "scripts")]
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import picture_gate  # noqa: E402
from dride26_exits import R, V, RULES, load  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
DOC = Path(R) / "docs/research/v9_maride/dride26"
H = pd.Timedelta("1h")
STYLE = {"base": ("X", "#ff00ff", 15, "base 元のまま"), "be1": ("s", "#00bcd4", 12, "be1 建値へ"),
         "tr1": ("D", "#ffd000", 11, "tr1 1R 後ろを追う"), "ma5": ("o", "#1f4fd8", 10, "ma5 5分平均割れ"),
         "ma60": ("*", "#8b4513", 15, "ma60 60分平均割れ")}
WHY = {"stop": "損切り", "target": "利確", "life_end": "期限", "be": "建値", "trail": "追う損切り",
       "ma5": "5分平均", "ma60": "60分平均"}


def draw(q, name, five, sma5, sma60):
    sg = 1 if q.side == "BUY" else -1
    end = min(q.out_utc_base + 3 * H, q.in_utc + 48 * H)
    f = five[(five.index >= (q.in_utc - 3 * H).floor("5min")) & (five.index <= end)]
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    fig = plt.figure(figsize=(16, 9), dpi=100)
    ax = fig.add_axes([.055, .065, .83, .82])
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.7, zorder=3)
    ax.bar(x, np.where(np.abs(c - o) < .002, .002, np.abs(c - o)), .7, np.minimum(o, c), color=col, zorder=3)
    ax.plot(x, sma5.loc[f.index], color="orange", lw=1, zorder=2, label="5分 20本平均")
    # 60 分足の平均は、その 60 分足が終わってから見える値(階段)
    known = sma60.set_axis(sma60.index + H).reindex(f.index + pd.Timedelta("5min"), method="ffill")
    ax.step(x, known.to_numpy(), where="post", color="#3070ff", lw=1, zorder=2, label="60分 20本平均(確定分)")
    r = abs(q.in_price - q.stop_price)
    risk = picture_gate.check(sg, q.in_price, q.stop_price, q.target_price)[1]  # 題と線の pips をそろえる
    levels = [(q.in_price, "black", "-", 1.2, picture_gate.entry_label(sg, q.in_price, q.stop_price, q.target_price)),
              (q.stop_price, "#d00000", "--", 1.3, f"損切り {risk:.1f} p"),
              (q.in_price + sg * r, "grey", ":", 1.1, "+1R"),
              (q.in_price + sg * 2 * r, "grey", ":", 1.1, "+2R")]
    marks = [(rule, getattr(q, f"out_utc_{rule}"), getattr(q, f"out_price_{rule}"), getattr(q, f"reason_{rule}"))
             for rule in RULES]
    inside = lambda t: f.index[0] <= t < f.index[-1] + pd.Timedelta("5min")
    vals = [v[0] for v in levels] + [p for _, t, p, _ in marks if inside(t)]
    lo, hi = min([l.min()] + vals), max([h.max()] + vals)
    pad = (hi - lo) * .1
    lo, hi = lo - pad, hi + pad
    gain = sg * (q.target_price - q.in_price) * 100
    if lo < q.target_price < hi:
        levels.append((q.target_price, "#008a2e", "--", 1.3, f"利確 {gain:.1f} p"))
    else:
        ax.text(.5, .985 if sg > 0 else .02, f"利確 {q.target_price:.3f}({gain:.1f} p)は図の外", color="#008a2e",
                transform=ax.transAxes, ha="center", va="top" if sg > 0 else "bottom", fontsize=11)
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n + 1)
    used = []
    for val, color, ls, width, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=ls, lw=width, zorder=2)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .032 for u in used):
            y += .004
        used.append(y)
        ax.text(1.005, y, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    at = lambda t: max(f.index.searchsorted(t, side="right") - 1, 0)
    ax.axvline(at(q.in_utc), color="black", ls=":", lw=1, zorder=2)
    ax.plot(at(q.in_utc), q.in_price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=8, label="入る")
    off, seen = [], {}
    for rule, t, price, why in marks:
        marker, color, size, label = STYLE[rule]
        text = f"{label}:{WHY[why]} {round(sg * (price - q.in_price) * 100, 1) + 0.0:+.1f}"
        if not inside(t):
            off.append(f"{rule} {WHY[why]} {t:%m-%d %H:%M}")
            ax.plot([], [], marker=marker, color=color, mec="black", ls="", ms=size * .8, label=text + "(図の外)")
            continue
        xi = at(t)
        k = seen.get((xi, round(price, 3)), 0)  # 同じ所で降りた印は名前を縦に積む
        seen[(xi, round(price, 3))] = k + 1
        ax.plot(xi, price, marker=marker, ms=size + 6 - 3 * k, color=color, mec="black", ls="", zorder=8 + k, label=text)
        ax.annotate(rule, (xi, price), textcoords="offset points", xytext=(9, 8 + 11 * k), fontsize=9, zorder=20,
                    bbox=dict(facecolor="white", edgecolor=color, pad=1, alpha=.85))
    ax.legend(loc="best", fontsize=9, framealpha=.85)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    fig.text(.055, .965, f"{name}  {q.side}  {q.attempt} 回目  損切りまで(R){risk:.1f} pips / 利確まで {gain:.1f} pips",
             fontsize=15, va="center")
    ok = picture_gate.check(sg, q.in_price, q.stop_price, q.target_price)[0]
    fig.text(.055, .934, f"{picture_gate.headline(sg, q.in_price, q.stop_price, q.target_price)}   5分足 "
                         f"{'Bid' if sg > 0 else 'Ask'}   時刻は UTC" + ("   ※図の外: " + "、".join(off) if off else ""),
             fontsize=10, va="center", color="black" if ok else "#d00000")
    path = DOC / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        if path.stat().st_size <= 300_000:
            break
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
    assert path.stat().st_size <= 300_000, (name, path.stat().st_size)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(V + "dride26_exits.csv", comment="#",
                    parse_dates=["in_utc"] + [f"out_utc_{r}" for r in RULES])
    pool = t[t.mf_pips >= t.R_pips - 1e-9].reset_index(drop=True)
    p = pool.iloc[np.random.RandomState(26).permutation(len(pool))[:36]].copy()
    p.insert(0, "name", [f"X{i + 1:02d}" for i in range(len(p))])
    m1 = load().set_index("t")
    bars = {}
    for sg, s in ((1, "Bid"), (-1, "Ask")):
        for rule in ("5min", "60min"):
            b = m1.resample(rule).agg({s + "Open": "first", s + "High": "max", s + "Low": "min", s + "Close": "last"}).dropna()
            bars[sg, rule] = b.set_axis(["Open", "High", "Low", "Close"], axis=1)
    for q in p.itertuples():
        sg = 1 if q.side == "BUY" else -1
        five = bars[sg, "5min"]
        draw(q, q.name, five, five.Close.rolling(20).mean(), bars[sg, "60min"].Close.rolling(20).mean())
    p[["name", "row", "N", "attempt"]].to_csv(V + "dride26_key.csv", index=False)
    got = list(DOC.glob("X*.png"))
    print("pool", len(pool), "pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
