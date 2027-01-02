"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride87 の a(短い箱)を入った後まで描く(結果が見える絵)。番号は dride87 の B 番号と同じ。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride88_pics.py 最初 最後"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride82_pics as p82  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE, p74 = p82.sc, p82.plt, p82.Image, p82.PURPLE, p82.p74
PIP, M, H = sc.PIP, sc.M, sc.H
DOC = sc.ROOT / "docs/research/v9_maride/dride88"
WORD = {"stop": "負け(損切り)", "target": "勝ち(利確)", "time": "時間切れ", "data_end": "データの終わり"}


def rows():
    a = pd.read_csv(sc.TAB / "dride87_a.csv", comment="#", parse_dates=["in_utc"])
    a.insert(0, "no", [f"A{i + 1:03d}" for i in range(len(a))])
    a = a[a.state == "置ける"]
    r = pd.read_csv(sc.TAB / "dride87_result.csv", comment="#")
    c = pd.read_csv(sc.TAB / "dride88_cols.csv", comment="#", dtype={"set": str})
    x = a.merge(r[r.form == "a"][["name", "r_reason", "r_pips", "r_minutes", "r_mfe_pips"]], on="name", validate="one_to_one")
    x = x.merge(c[c.set == "87"][["name", "ext120", "ext72", "round_dist_pips"]], on="name", validate="one_to_one")
    assert len(x) == 47
    return x


def draw(q, one, h1, f5):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, price = q.in_utc, q.in_price
    out = t + int(q.r_minutes) * M
    exit_bar = out - M
    exit_price = price + sg * q.r_pips * PIP
    level = price + sg * q.round_dist_pips * PIP
    _, risk, gain, _ = picture_gate.check(sg, price, q.stop, q.t2)
    levels = [(price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, price, q.stop, q.t2)} {price:.3f}"),
              (q.stop, "#d00000", ":", 1.8, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}"),
              (q.line, PURPLE, "-", 1.2, f"箱の端 {q.line:.3f}"),
              (q.ext120, "#e08000", "--", 1.4, f"120本の端 {q.ext120:.3f}"),
              (level, "#8a6d3b", "-.", 1.2, f"次の大台 {level:.3f}")]
    i_in = h1.index.searchsorted(t - M, side="right") - 1
    i_out = h1.index.searchsorted(exit_bar, side="right") - 1
    hh = h1.iloc[max(i_in - 71, 0):i_out + 25]
    z = f5.index.searchsorted(out + H)
    a = f5.index.searchsorted(t - 3 * H)
    cut = z - a > 288
    ff = f5.iloc[z - 288 if cut else a:z]
    spec = ((hh, H, f"60分足 {s} 入る72本前から終わった後24本まで"),
            (ff, sc.FIVE, f"5分足 {s} " + ("長いので終わりの1時間後までの288本だけ(入る所は図の外)" if cut else "入る3時間前から終わった後1時間まで")))
    fig = plt.figure(figsize=(15, 12), dpi=90)
    for i, ((f, step_, title), pos) in enumerate(zip(spec, ([.06, .50, .80, .37], [.06, .05, .80, .39]))):
        ax = fig.add_axes(pos)
        lv = levels + [(q.ext72, "#999999", "-", .8, f"72本の端 {q.ext72:.3f}")] if i == 0 else levels  # 72 本の端は 60 分足だけ
        p74.panel(ax, f, lv)
        p82.relabel(ax, lv)
        at = lambda when: f.index.searchsorted(when, side="right") - 1
        if t - M >= f.index[0]:
            ax.plot(at(t - M), price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=10)
            ax.axvline(at(t - M) + .5, color="#888888", lw=.8, ls="--", zorder=1.5)
        mk = dict(stop=("x", 13, "#0050ff"), target=("o", 12, "#0050ff")).get(q.r_reason, ("s", 10, "#0050ff"))
        ax.plot(at(exit_bar), exit_price, marker=mk[0], ms=mk[1], mew=3, mfc="none", color=mk[2], ls="", zorder=11)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    fig.text(.06, .972, f"{q.no}({q['name']})  {'買い' if sg > 0 else '売り'}   入る {price:.3f}({t:%Y-%m-%d %H:%M} UTC)   損切り幅 {risk} pips / 利確幅 {gain} pips   短い箱({q.box}本)", fontsize=14)
    fig.text(.06, .945, f"{WORD[q.r_reason]} {q.r_pips:+.1f} pips、{int(q.r_minutes)} 分後   最大で進んだ {q.r_mfe_pips:.1f} pips(損切り幅の {q.r_mfe_pips / risk:.2f} 倍)", fontsize=14)
    fig.text(.06, .918, picture_gate.headline(sg, price, q.stop, q.t2) + "   ▲▼ = 入る所、青× = 損切り / 青○ = 利確で終わった所", fontsize=11)
    path = DOC / f"{q.no}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    x = rows()
    with open(sc.TAB / "dride88_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only. A number = dride87 B number (scenes skipped as too narrow have no picture).\n")
        x[["no", "name"]].to_csv(fh, index=False)
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    bars = {}
    for side in ("BUY", "SELL"):
        one = sc.side_px(m1, side)
        bars[side] = (one, one.resample("60min").agg(sc.AGG).dropna(), one.resample("5min").agg(sc.AGG).dropna())
    a, z = int(sys.argv[1]), int(sys.argv[2])
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a, min(z, len(x))):
        draw(x.iloc[i], *bars[x.side.iat[i]])
    files = list(DOC.glob("A*.png"))
    print("planned", len(x), "| files", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
