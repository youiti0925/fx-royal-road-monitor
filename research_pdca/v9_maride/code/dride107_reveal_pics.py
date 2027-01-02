"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは PREREG_dride107。AI の仮の決め方。
M001〜M144 の「入った後」まで描いた絵と、場面×形の表。先の答え(dride107_blind)が書いてある時だけ動く。合計・勝率・勝ち負けの数は出さない。
形 A・B・C は dride105k_reveal_pics.py の計算のまま。pips は Ask/Bid の差だけを引いた値(往復 0.5 は引かない)。絵の判定は scripts/picture_gate。
T30(AI 仮の読み方):入って 30 分の時点(入った分から 30 本目の 1 分足の終値。買いは Bid、売りは Ask)でまだ持っていて、入った値段より良くなければその値段で降りる。ほかは形 A と同じ。
絵の右端:降りた足(形の中で一番後)の 30 分後。どの形も入らない場面は、決まった時刻から 270 分後。
  python -B research_pdca/v9_maride/code/dride107_reveal_pics.py table
  python -B research_pdca/v9_maride/code/dride107_reveal_pics.py pics 1 6"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride105k_reveal_pics as rv  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

k, g, sc, H, M, p93 = rv.k, rv.g, rv.sc, rv.H, rv.M, rv.p93
picture_gate, pic_first = rv.picture_gate, rv.pic_first
NAME, CSV = "dride107_pick.csv", "dride107_result.csv"
DOC = sc.ROOT / "docs/research/v9_maride/dride107r"
FORMS = ("A", "B", "C", "T30")
COLOR = dict(rv.COLOR, T30="#e07b00")
MARK = {"利確": "*", "損切り": "X", "時間切れ": "s", "T30": "D"}


def scene(row, q, m1, one):
    x, r, forms, res = rv.scene(row, q, m1, one)
    for z in res.values():
        if z is not None and z["end"] == "2倍":
            z["end"] = "利確"
    forms["T30"], res["T30"] = forms["A"], None
    a = forms["A"]
    if a:
        buy, t0 = x.side == "買い", a["entry_utc"]
        z = dict(res["A"])
        w = m1[(m1.index >= t0) & (m1.index < t0 + 30 * M)]
        if z["end_utc"] >= t0 + 30 * M or (z["end"] == "時間切れ" and z["end_utc"] > w.index[-1]):
            price = float(w.BidClose.iat[-1] if buy else w.AskClose.iat[-1])
            if not ((price > a["entry"] + 1e-9) if buy else (price < a["entry"] - 1e-9)):
                z.update(end="T30", end_utc=w.index[-1], price=round(price, 3), pips_raw=round(float(price - a["entry"] if buy else a["entry"] - price) * 100, 1))
        res["T30"] = z
    return x, r, forms, res


def right_end(r, res):
    ends = [z["end_utc"] for z in res.values() if z is not None]
    return max(ends) + 31 * M if ends else r["end_utc"] + 270 * M


def rows_of(row, x, forms, res):
    sg = 1 if x.side == "買い" else -1
    edge = float(x.band_hi) if sg > 0 else float(x.band_lo)
    out = []
    for f in FORMS:
        v, z = forms[f], res[f]
        o = dict(name=row.name, j_name=row.j_name, side=row.side, touch_utc=row.touch_utc, A_result=row.A_result, form=f)
        if v is None:
            o.update(judge="", entry_utc="", entry="", stop="", target_2R="", peak="", end_utc="", exit_price="", reason="入らない", pips="", band_gap_pips="", stop_pips="")
        else:
            o.update(judge=v["judge"], entry_utc=v["entry_utc"], entry=v["entry"], stop=v["stop"], target_2R=v["two_r"], peak="" if pd.isna(v["peak"]) else v["peak"],
                     end_utc=z["end_utc"], exit_price=z["price"], reason=z["end"], pips=z["pips_raw"], band_gap_pips=round(float(sg * (v["entry"] - edge)) * 100, 1), stop_pips=v["R_pips"])
        o.update(swing_with=row.swing_with, entry_from_edge=row.entry_from_edge_pips, approach30=row.approach30, range24=row.range24, trend72=row.trend72, event_min=row.event_min)
        out.append(o)
    return out


def draw(x, r, forms, res, one):
    T, lo, hi, buy = x.touch_utc, float(x.band_lo), float(x.band_hi), x.side == "買い"
    sg = 1 if buy else -1
    a, c = forms["A"], forms["C"]
    E = a["entry_utc"] if a else c["entry_utc"] if c else r["end_utc"]
    X = right_end(r, res)
    seen = one[one.index < X]
    before = seen[(seen.index >= E - 40 * 24 * H) & (seen.index < E)].resample("60min").agg(sc.AGG).dropna()
    before = before[before.index + H <= E].iloc[-96:]
    after = seen[seen.index >= E.floor("60min")].resample("60min").agg(sc.AGG).dropna()
    h1 = pd.concat([before, after])
    f5 = seen[seen.index >= T - 4 * H].resample("5min").agg(sc.AGG).dropna()
    f1 = seen[seen.index >= T - 60 * M]
    fig, axes = plt.subplots(3, 1, figsize=(15, 15), dpi=90)
    fig.subplots_adjust(left=.03, right=.80, top=.83, bottom=.035, hspace=.2)
    p93.candles(axes[0], h1, E.floor("60min"), lo, hi, 12, "%m/%d %H:%M")
    p93.candles(axes[1], f5, T.floor("5min"), lo, hi, 12, "%H:%M")
    p93.candles(axes[2], f1, T, lo, hi, 30, "%H:%M")

    lines = []
    if a:
        lines.append((a["entry"], "black", "-", 1.1, f"入る値段 {a['entry']:.3f}"))
    if c:
        lines.append((c["entry"], "black", "-", 1.1, f"C 入る値段 {c['entry']:.3f}"))
    for f in "ABC":
        v = forms[f]
        if v is None:
            continue
        same = "(Aと同じ)" if f == "B" and v["stop"] == a["stop"] else ""
        lines.append((v["stop"], COLOR[f], rv.STYLE[f][0], 2.2 if f == "B" else 1.3, f"{f} 損切り {v['stop']:.3f}{same}"))
        lines.append((v["two_r"], COLOR[f], rv.STYLE[f][1], 1.4, f"{f} 利確2倍 {v['two_r']:.3f}{same}"))
    ref = a or c
    if ref and not pd.isna(ref["peak"]):
        lines.append((ref["peak"], "#6a3fb5", "--", 1.2, f"1時間足の{'山' if sg > 0 else '谷'} {ref['peak']:.3f}"))

    for i, (ax, f, unit) in enumerate(zip(axes, (h1, f5, f1), (H, 5 * M, M))):
        if i and lines:
            y0, y1 = ax.get_ylim()
            y0, y1 = min([y0] + [v[0] for v in lines]), max([y1] + [v[0] for v in lines])
            y0, y1 = y0 - (y1 - y0) * .04, y1 + (y1 - y0) * .04
            ax.set_ylim(y0, y1)
            show = sorted(lines, key=lambda v: v[0])
            pos = []
            for v in show:
                pos.append(max((v[0] - y0) / (y1 - y0), (pos[-1] if pos else -1) + .065))
            top = .98
            for n in range(len(pos) - 1, -1, -1):
                pos[n] = min(pos[n], top)
                top = pos[n] - .065
            for (val, color, ls, lw, text), y in zip(show, pos):
                ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
                ax.text(1.058, y, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
        for n, letter in enumerate(FORMS):
            v, z = forms[letter], res[letter]
            if v is None or (letter == "T30" and z["end"] != "T30"):  # T30 が A と同じ時は印を重ねない
                continue
            color = COLOR[letter]
            if letter in "AC":
                ax.plot(f.index.searchsorted(v["entry_utc"] - M, side="right") - 1, v["entry"], "^" if buy else "v", color="black" if letter == "A" else color, ms=10, zorder=6)
            if i:
                px = f.index.searchsorted(z["end_utc"], side="right") - 1
                ax.plot(px, z["price"], MARK[z["end"]], color=color, ms=16 if z["end"] == "利確" else 10, mec="white", zorder=9)
                label = "T30で降りた" if letter == "T30" else f"{letter} {z['end']}"
                ax.annotate(f"{label} {z['pips_raw']:+.1f}", (px, z["price"]), xytext=(8, (18, -20, 18, -38)[n]), textcoords="offset points", color=color, fontsize=10, zorder=8,
                            ha="right" if px > len(f) * .82 else "left", bbox=dict(facecolor="white", alpha=.85, edgecolor=color), arrowprops=dict(arrowstyle="-", color=color))
    titles = (f"1時間足 前96本 + その後(点線 = {'入った' if a or c else '決まった'}時刻を含む足の手前)",
              "5分足 触れる4時間前〜右端(点線 = 触れた足の手前)", "1分足 触れる60分前〜右端(点線 = 触れた分の手前)")
    for ax, title in zip(axes, titles):
        ax.set_title(title + "  日本時間・Bid(売りの損切り・利確は Ask で判定)", fontsize=11, loc="left")
    fig.text(.03, .98, f"{x['name']}  {x.side}   触れた時刻 {T + 9 * H:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   帯の幅 {x.width_pips} pips   触れた深さ {r['depth_pips']} pips", fontsize=13)
    rule = "右端は一番後に降りた足の30分後。" if a or c else "どの形も入らない。決まった時刻の270分後まで。"
    fig.text(.03, .964, f"入った後まで描いた絵。pips は Ask/Bid の差だけを引いた値。{rule}", fontsize=11, color="#a00000")
    if X > one.index[-1] + M:
        fig.text(.6, .964, f"データの終わり({one.index[-1] + M + 9 * H:%m/%d %H:%M} 日本時間)で切れている。", fontsize=11, color="#a00000")
    for n, letter in enumerate(FORMS):
        v, z = forms[letter], res[letter]
        y = .943 - .021 * n
        if v is None:
            why = "抜けた" if r["result"] == "抜けた" else "合図なし" if r["result"] != "入る" else "形Aが抜けた場面ではない"
            if letter == "C" and r["result"] == "抜けた":
                why = "抜けた後60分に合図なし"
            fig.text(.03, y, f"形{letter}:入らない({why})", fontsize=11.5, color=COLOR[letter])
            continue
        judge = "目標なし" if pd.isna(v["peak"]) else picture_gate.headline(sg, v["entry"], v["stop"], v["peak"])
        same = "(30分より前に降りた、または30分で得していたので A と同じ)" if letter == "T30" and z["end"] != "T30" else ""
        reason = "T30で降りた" if z["end"] == "T30" else z["end"]
        text = f"形{letter}:{v['entry_utc'] + 9 * H:%H:%M} 入る → {reason} {z['pips_raw']:+.1f} pips({z['end_utc'] + 9 * H:%H:%M}){same}  |  {judge}"
        fig.text(.03, y, text, fontsize=11, color=COLOR[letter], bbox=dict(facecolor="#ffe3e3", edgecolor="#d00000") if v["judge"] == "見送り" else None)
    buf = io.BytesIO()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    over = [t.get_text() for t in list(fig.texts) + [t for ax in axes for t in ax.texts] if t.get_window_extent(rend).x1 > fig.bbox.x1 - 2]
    assert not over, f"字が右にはみ出る: {x['name']} {over}"
    fig.savefig(buf)
    plt.close(fig)
    for n in (256, 128, 64, 32):
        buf.seek(0)
        small = io.BytesIO()
        Image.open(buf).convert("RGB").quantize(n).save(small, format="PNG", optimize=True)
        if len(small.getvalue()) <= 300_000:
            break
    assert len(small.getvalue()) <= 300_000
    return small.getvalue()


def main():
    pic_first.require("dride107_blind")
    g.load()  # 2024-02-01 以降の行は持たない
    q, m1, one = g.DATA["q"], g.DATA["m1"], g.DATA["one"]
    assert m1.index.max() < sc.END
    pick = k.read(NAME)
    assert len(pick) == 144
    if sys.argv[1] == "table":
        out = []
        for row in pick.itertuples():
            x, _r, forms, res = scene(row, q, m1, one)
            out += rows_of(row, x, forms, res)
        with open(sc.TAB / CSV, "w", encoding="utf-8", newline="") as fh:
            pd.DataFrame(out).to_csv(fh, index=False)
        print("rows", len(out), "columns", len(out[0]))
        return
    first, last = int(sys.argv[2]), int(sys.argv[3])
    DOC.mkdir(parents=True, exist_ok=True)
    for row in pick.iloc[first - 1:last].itertuples():
        x, r, forms, res = scene(row, q, m1, one)
        (DOC / f"{row.name}.png").write_bytes(draw(x, r, forms, res, one))
    files = list(DOC.glob("M*.png"))
    print("pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
