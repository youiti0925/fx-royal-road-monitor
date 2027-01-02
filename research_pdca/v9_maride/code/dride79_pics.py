"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride79 の be3_armed=1 の場面を描く(a の終わりと be3 の降りた所まで)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride79_pics.py [最初 最後]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride74_pics as p74  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image = p74.sc, p74.plt, p74.Image
DOC = sc.ROOT / "docs/research/v9_maride/dride79"
M = sc.M


def draw(q, one):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, price = q.in_utc, q.in_price
    px = one[q.side]
    f5 = px.resample("5min").agg(sc.AGG).dropna()
    i = f5.index.searchsorted(t)
    end = f5.index.searchsorted(q.a_out_utc, side="right") - 1 + 13
    cut5 = end > i + 300
    f5 = f5.iloc[max(i - 60, 0):min(end, i + 300)]
    f1 = px.iloc[px.index.searchsorted(t - 15 * M):px.index.searchsorted(min(t + 180 * M, q.a_out_utc + 11 * M))]
    levels = [(price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, price, q.stop, q.t2)} {price:.3f}"),
              (q.stop, "#d00000", "--", 1.3, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}")]
    fig = plt.figure(figsize=(15, 11), dpi=90)
    spec = ((f5, 5, f"5分足 {s}。入る60本前から、aの終わりの12本後まで" + ("(長いので入った後300本まで)" if cut5 else "")),
            (f1, 1, f"1分足 {s}。入る15分前から、入った後180分 か aの終わりの10分後の早い方まで"))
    for (f, n, title), pos in zip(spec, ([.06, .50, .80, .35], [.06, .055, .80, .39])):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        at = lambda when: f.index.searchsorted(when, side="right") - 1  # when を含む足
        ax.plot(at(t - M), price, marker="o", ms=11, mfc="none", mec="black", mew=2, ls="", zorder=9)
        j = at(t + 14 * M)
        notes = []
        if j < len(f) and f1.index[-1] >= t + 14 * M:
            ax.axvline(j, color="#00699c", lw=1.2, ls=":", zorder=2)
            lo, hi = ax.get_ylim()
            used = [(v[0] - lo) / (hi - lo) for v in levels]
            y = next(y for y in np.arange(.95, .04, -.01) if all(abs(y - u) > .04 for u in used))
            ax.annotate(f"15分後 {q.prog15_pips:+.1f} pips", (j, y), xycoords=("data", "axes fraction"), xytext=(5, 0),
                        textcoords="offset points", va="center", fontsize=10, color="#00699c", zorder=10)
        last = f.index[-1] + n * M
        if q.be3_reason == "be":
            if q.be3_out_utc < last:
                ax.plot(at(q.be3_out_utc), price, marker="x", ms=13, mew=3, color="#0050ff", ls="", zorder=11)
            else:
                notes.append("be3の降りた所は範囲の外(右)")
        if q.a_out_utc < last:
            level = {"stop": q.stop, "target": q.t2}.get(q.a_reason, price + sg * q.a_pips * sc.PIP)
            x = at(q.a_out_utc)
            ax.plot(x, level, marker="s", ms=9, color="black", ls="", zorder=10)
            lo, hi = ax.get_ylim()
            up = (level - lo) / (hi - lo) < .5
            ax.annotate(q.a_reason, (x, level), xytext=(0, 13 if up else -13), textcoords="offset points", ha="center", va="center",
                        fontsize=10, zorder=12, bbox=dict(fc="white", ec="none", alpha=.85, pad=1))
        else:
            notes.append(f"aの終わり({q.a_reason})は範囲の外(右)")
        ax.set_title(title + ("  ※" + "・".join(notes) if notes else ""), fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    _, risk, gain, _ = picture_gate.check(sg, price, q.stop, q.t2)
    fig.text(.06, .965, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入った {t:%Y-%m-%d %H:%M} UTC   損切り {risk} pips / 利確 {gain} pips", fontsize=15)
    fig.text(.06, .935, f"15分後 {q.prog15_pips:+.1f} pips   a の結果 {q.a_pips:+.1f} pips({q.a_reason})   "
             f"be3 の結果 {q.be3_pips:+.1f} pips({q.be3_reason})", fontsize=13)
    fig.text(.06, .907, f"{picture_gate.headline(sg, price, q.stop, q.t2)}。丸 = 入った所、青の× = be3で降りた所、黒の■ = aの終わり", fontsize=11)
    path = DOC / f"{q['name']}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    r = pd.read_csv(sc.TAB / "dride79_result.csv", comment="#", parse_dates=["in_utc", "a_out_utc", "be3_out_utc"])
    d = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["in_utc"])
    p = r[r.be3_armed == 1].merge(d[["side", "in_utc", "in_price", "stop", "t2"]], on=["side", "in_utc"]).sort_values("name").reset_index(drop=True)
    a, z = (int(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1, _ = sc.load()
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a, min(z, len(p))):
        draw(p.iloc[i], one)
    print("to draw", len(p), "| pictures", len(list(DOC.glob("*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("*.png")) // 1000)
    print(" ".join(p.name))


if __name__ == "__main__":
    main()
