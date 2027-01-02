"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride83 の入り直し 91 回を、入った後まで描く。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride84_pics.py 最初 最後"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride82_pics as p82  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402
from dride84_after import load_trades  # noqa: E402

sc, plt, Image, PURPLE, p74 = p82.sc, p82.plt, p82.Image, p82.PURPLE, p82.p74
PIP, M, H = sc.PIP, sc.M, sc.H
DOC = sc.ROOT / "docs/research/v9_maride/dride84"
WORD = {"stop": "損切り", "target": "利確", "time": "時間切れ", "data_end": "データの終わり"}


def draw(q, one, f5, h1):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, price = q.r_in_utc, q.r_in_price
    exit_bar = t + (int(q.r_minutes) - 1) * M
    exit_price = price + sg * q.r_pips * PIP
    result = f"{WORD[q.r_reason]}・{int(q.r_minutes)}分後・{q.r_pips:+.1f}pips"
    _, risk, gain, _ = picture_gate.check(sg, price, q.r_stop, q.r_t2)
    levels = [(price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, price, q.r_stop, q.r_t2)} {price:.3f}"),
              (q.r_stop, "#d00000", ":", 1.8, f"今回の損切り {q.r_stop:.3f}"),
              (q.r_t2, "#008a2e", "-", 1.3, f"利確2倍 {q.r_t2:.3f}"),
              (q.a_in_price, "#666666", "--", 1.0, f"aの入った値段 {q.a_in_price:.3f}")]
    if pd.notna(q.old_r_stop):
        levels.append((q.old_r_stop, "#999999", ":", 1.6, f"dride82の損切り {q.old_r_stop:.3f}"))
    for n in (1, 2):
        v = getattr(q, f"swing{n}")
        if pd.notna(v):
            levels.append((v, PURPLE, "-", .7, f"山谷{n} {v:.3f}"))
    h_in = h1.index.searchsorted(t - M, side="right") - 1
    five_in = f5.index.searchsorted(t - M, side="right") - 1
    stop5 = min(exit_bar + M + 2 * H, t + 12 * H)
    one_in = one.index.searchsorted(t) - 1
    spec = ((h1.iloc[max(h_in - 71, 0):h_in + 49], H, f"60分足 {s} 入る72本前から入って48本後まで"),
            (f5.iloc[f5.index.searchsorted(t - 6 * H):max(f5.index.searchsorted(stop5), five_in + 1)], sc.FIVE, f"5分足 {s} 入る6時間前から、終わって2時間後まで(長い時は入って12時間まで)"),
            (one.iloc[max(one_in - 59, 0):one.index.searchsorted(t + 120 * M)], M, f"1分足 {s} 入る60分前から入って120分後まで"))
    fig = plt.figure(figsize=(15, 14), dpi=90)
    for i, ((f, step_, title), pos) in enumerate(zip(spec, ([.06, .655, .78, .235], [.06, .355, .78, .25], [.06, .045, .78, .26]))):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        p82.relabel(ax, levels)
        at = lambda when: f.index.searchsorted(when, side="right") - 1
        notes = []
        ax.plot(at(t - M), price, marker="o", ms=10, color="#e07800", ls="", zorder=10)
        ax.axvline(at(t - M) + .5, color="#888888", lw=.8, ls="--", zorder=1.5)
        if exit_bar < f.index[-1] + step_:
            x = at(exit_bar)
            ax.plot(x, exit_price, marker="x", ms=12, mew=3, color="#0050ff", ls="", zorder=11)
            lo, hi = ax.get_ylim()
            # 結果の札は ● や値動きに被りにくい上端か下端に置く
            ax.annotate(result, (x, exit_price), xycoords="data", xytext=(min(max(x / (len(f) * 1.16), .1), .8), .07 if (exit_price - lo) / (hi - lo) >= .5 else .93), textcoords="axes fraction",
                        ha="center", va="center", fontsize=11, color="#0050ff", bbox=dict(fc="white", ec="#0050ff", alpha=.85, pad=2),
                        arrowprops=dict(arrowstyle="-", color="#0050ff", lw=.8), zorder=12)
        else:
            notes.append("終わりは図の外")
        if i != 1 and len(f) - 1 - at(t - M) < (48 if i == 0 else 100) and f.index[-1] > sc.END - 3 * 24 * H:
            notes.append("データの終わりで切れている")
        ax.set_title(title + ("  ※" + "・".join(notes) if notes else ""), fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    fig.text(.06, .972, f"{q.z} = {q.no}({q['name']})  {'買い' if sg > 0 else '売り'}   入り直し {q.k}回目   損切り幅 {risk} pips / 利確幅 {gain} pips   先に書いた答え: {q.enter}", fontsize=15)
    fig.text(.06, .947, f"結果: {result}   入る {price:.3f}({t:%Y-%m-%d %H:%M} UTC)", fontsize=13)
    fig.text(.06, .922, picture_gate.headline(sg, price, q.r_stop, q.r_t2) + "   橙● = 入る所、青× = 終わった所、紫の細線 = 直前6時間の山谷", fontsize=11)
    path = DOC / f"{q.z}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    d = load_trades()
    d.insert(0, "z", [f"Z{i + 1:02d}" for i in range(len(d))])
    a = pd.read_csv(sc.TAB / "dride84_after.csv", comment="#")
    d = d.merge(a[["no", "swing1", "swing2"]], on="no", how="left", validate="one_to_one")
    assert list(d.z) == [f"Z{i + 1:02d}" for i in range(91)]
    with open(sc.TAB / "dride84_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only. picture number <-> trade (order of dride83_trades.csv)\n")
        d[["z", "no", "name", "src", "k"]].to_csv(fh, index=False)
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    bars = {}
    for side in ("BUY", "SELL"):
        one = sc.side_px(m1, side)
        bars[side] = (one, one.resample("5min").agg(sc.AGG).dropna(), one.resample("60min").agg(sc.AGG).dropna())
    DOC.mkdir(parents=True, exist_ok=True)
    a0, z = int(sys.argv[1]), int(sys.argv[2])
    for i in range(a0, min(z, len(d))):
        draw(d.iloc[i], *bars[d.side.iat[i]])
    files = list(DOC.glob("Z*.png"))
    print("drawn now", len(d.z[a0:z]), "| files", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
