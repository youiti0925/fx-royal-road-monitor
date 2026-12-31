"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは PREREG_dride105(直し 2)。AI の仮の決め方。
K001〜K072 の結果つきの絵(作業用の場所)と 1 場面 1 行の表。先の答え(dride105_blind)が書いてある時だけ動く。合計・勝率は計算しない。
形 A・B は入ってから 240 分、形 C は触れてから 300 分で時間切れ。買いは Ask で入り Bid で出る。売りは Bid で入り Ask で出る。同じ 1 分は損切りが先。
表の pips は往復のコスト 0.5 pips を引いた値。pips_raw は引く前(dride104_results.csv はこちらと同じ計算)。
  python -B research_pdca/v9_maride/code/dride105k_reveal_pics.py table
  python -B research_pdca/v9_maride/code/dride105k_reveal_pics.py pics K001 K011   / または pics 1 36"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride105k_pics as k  # noqa: E402  (見送りの倍率を小数 2 桁にする差し替えもここで入る)
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

g, sc = k.g, k.sc
p93, picture_gate = g.p93, g.picture_gate  # picture_gate.headline は小数 2 桁の方
sys.path.insert(0, str(sc.ROOT / "research_pdca/v8_timing116/code"))
import pic_first  # noqa: E402

OUT = g.SCRATCH / "dride105k_reveal"
CSV = "dride105k_results.csv"
H, M, COST = sc.H, sc.M, 0.5
COLOR = {"A": "#d62020", "B": "#1f5fbf", "C": "#107a30"}
STYLE = {"A": ("-", (0, (1, 3))), "B": ((0, (2, 3)), (0, (9, 5))), "C": ("-", (0, (1, 3)))}  # 損切り, 2倍
MARK = {"2倍": "*", "損切り": "X", "時間切れ": "s"}


def outcome(m1, buy, t0, tend, entry, stop, two):
    """t0 から tend までの 1 分足を順に見る。"""
    w = m1[(m1.index >= t0) & (m1.index < tend)]
    assert len(w)
    hi, lo = (w.BidHigh, w.BidLow) if buy else (w.AskHigh, w.AskLow)
    hit_stop = (lo <= stop) if buy else (hi >= stop)
    hit_two = (hi >= two) if buy else (lo <= two)
    any_ = hit_stop | hit_two
    if any_.any():
        t = any_.idxmax()
        end, price = ("損切り", stop) if hit_stop.loc[t] else ("2倍", two)
    else:
        t, end = w.index[-1], "時間切れ"
        price = float(w.BidClose.iat[-1] if buy else w.AskClose.iat[-1])
    raw = round(float((price - entry) if buy else (entry - price)) * 100, 1)
    held = w[w.index <= t]
    best = float((held.BidHigh.max() - entry) if buy else (entry - held.AskLow.min())) * 100
    worst = float((held.BidLow.min() - entry) if buy else (entry - held.AskHigh.max())) * 100
    later, kind = "", ""
    if end == "損切り":  # dride104_count.loss_kind と同じ分け方
        post = w[w.index > t]
        hit = bool(len(post) and ((post.BidHigh.max() >= two) if buy else (post.AskLow.min() <= two)))
        later = "○" if hit else "×"
        fav = ((held.BidHigh.max() - entry) if buy else (entry - held.AskLow.min())) * 100
        risk = round(abs(entry - stop) * 100, 1)
        mins = int((t - t0).total_seconds() // 60)
        kind = "切られた後に 2 倍の所へ届いた" if hit else ("損切りの幅以上進んでから戻された" if fav >= risk else ("30 分以内にそのまま切られた" if mins <= 30 else "横ばいの後で切られた"))
    cut = "○" if tend > m1.index[-1] + M and end == "時間切れ" else "×"  # データの終わりで打ち切った
    return dict(end=end, end_utc=t, price=round(float(price), 3), minutes=int((t - t0).total_seconds() // 60), pips=round(raw - COST, 1), pips_raw=raw,
                best_pips=round(best, 1), worst_pips=round(worst, 1), two_after_stop=later, loss_kind=kind, data_cut=cut)


def scene(row, q, m1, one):
    x = q[q["name"] == row.j_name].iloc[0].copy()
    assert pd.Timestamp(row.touch_utc) == x.touch_utc and row.side == x.side
    x["name"] = row.name
    r, a, b, c = g.one_scene(x, m1, one)
    assert row.A_result == r["result"] and (a is None or (a["entry"], a["stop"]) == (row.A_entry, row.A_stop))
    assert c is None or (c["entry"], c["stop"]) == (float(row.C_entry), float(row.C_stop))
    buy = x.side == "買い"
    forms = {"A": a, "B": b, "C": c}
    res = {f: None if v is None else outcome(m1, buy, v["entry_utc"], x.touch_utc + 300 * M if f == "C" else v["entry_utc"] + 240 * M, v["entry"], v["stop"], v["two_r"])
           for f, v in forms.items()}
    return x, r, forms, res


def table_row(row, x, forms, res):
    o = dict(name=row.name, j_name=row.j_name, side=row.side, touch_utc=row.touch_utc, band_lo=row.band_lo, band_hi=row.band_hi, swing_with=row.swing_with,
             entry_from_edge=row.entry_from_edge_pips, sees_prev=row.sees_prev, near_used=row.near_used, A_result=row.A_result,
             miokuri_shown="".join(f for f in "ABC" if forms[f] is not None and forms[f]["judge"] == "見送り"))
    for f in "ABC":
        v, z = forms[f], res[f]
        o[f"{f}_judge"] = "" if v is None else v["judge"]
        for name, key in (("entry_utc", "entry_utc"), ("entry", "entry"), ("stop", "stop"), ("two_r", "two_r"), ("stop_pips", "R_pips")):
            o[f"{f}_{name}"] = "" if v is None else v[key]
        o[f"{f}_end"] = "入らない" if v is None else z["end"]
        for key in ("end_utc", "minutes", "pips", "pips_raw", "best_pips", "worst_pips", "two_after_stop", "loss_kind", "data_cut"):
            o[f"{f}_{key}"] = "" if v is None else z[key]
    return o


def draw(x, r, forms, res, one):
    T, lo, hi, buy = x.touch_utc, float(x.band_lo), float(x.band_hi), x.side == "買い"
    sg = 1 if buy else -1
    a, c = forms["A"], forms["C"]
    E = a["entry_utc"] if a else c["entry_utc"] if c else r["end_utc"]
    before = one[(one.index >= E - 40 * 24 * H) & (one.index < E)].resample("60min").agg(sc.AGG).dropna()
    before = before[before.index + H <= E].iloc[-96:]
    after = one[(one.index >= E.floor("60min")) & (one.index < E + 5 * 24 * H)].resample("60min").agg(sc.AGG).dropna().iloc[:24]
    h1 = pd.concat([before, after])
    f5 = one[(one.index >= T - 4 * H) & (one.index < E + 300 * M)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < E + 120 * M)]
    fig, axes = plt.subplots(3, 1, figsize=(15, 15), dpi=90)
    fig.subplots_adjust(left=.03, right=.80, top=.835, bottom=.035, hspace=.2)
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
        lines.append((v["stop"], COLOR[f], STYLE[f][0], 2.2 if f == "B" else 1.3, f"{f} 損切り {v['stop']:.3f}{same}"))
        lines.append((v["two_r"], COLOR[f], STYLE[f][1], 1.4, f"{f} 2倍 {v['two_r']:.3f}{same}"))
    ref = a or c
    if ref and not pd.isna(ref["peak"]):
        lines.append((ref["peak"], "#6a3fb5", "--", 1.2, f"1時間足の{'山' if sg > 0 else '谷'} {ref['peak']:.3f}"))

    for i, (ax, f, unit) in enumerate(zip(axes, (h1, f5, f1), (H, 5 * M, M))):
        def at(t):
            return f.index.searchsorted(t, side="right") - 1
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
        for n, letter in enumerate("ABC"):
            v, z = forms[letter], res[letter]
            if v is None:
                continue
            color = COLOR[letter]
            if letter != "B":  # 入る所(A と B は同じ所)
                ax.plot(at(v["entry_utc"] - M), v["entry"], "^" if buy else "v", color="black" if letter == "A" else color, ms=10, zorder=6)
            if i and z["end_utc"] <= f.index[-1] + unit - M:
                px = at(z["end_utc"])
                ax.plot(px, z["price"], MARK[z["end"]], color=color, ms=16 if z["end"] == "2倍" else 11, mec="white", zorder=7)
                ax.annotate(f"{letter} {z['end']} {z['pips']:+.1f}", (px, z["price"]), xytext=(8, (16, -18, 16)[n]), textcoords="offset points", color=color, fontsize=10, zorder=8,
                            ha="right" if px > len(f) * .85 else "left", bbox=dict(facecolor="white", alpha=.85, edgecolor=color), arrowprops=dict(arrowstyle="-", color=color))
    titles = (f"1時間足 前96本 + 入った後24本まで(点線 = {'入った' if a or c else '決まった'}時刻を含む足の手前)",
              f"5分足 触れる4時間前〜{'入って' if a or c else '決まって'}から300分(点線 = 触れた足の手前)",
              f"1分足 触れる60分前〜{'入って' if a or c else '決まって'}から120分(点線 = 触れた分の手前)")
    for ax, title in zip(axes, titles):
        ax.set_title(title + "  日本時間・Bid(売りの損切り・2倍は Ask で判定)", fontsize=11, loc="left")
    fig.text(.03, .98, f"{x['name']}  {x.side}   触れた時刻 {T + 9 * H:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   帯の幅 {x.width_pips} pips   触れた深さ {r['depth_pips']} pips", fontsize=13)
    note = "後の動きまで描いた絵。pips は往復コスト 0.5 を引いた値。A・B は入ってから240分、C は触れてから300分で時間切れ。"
    fig.text(.03, .962, note, fontsize=11, color="#a00000")
    if E + 300 * M > one.index[-1] + M:
        end = one.index[-1] + M + 9 * H
        fig.text(.03, .946, f"データは 2024-01-31(UTC)の終わりまで。絵は {end:%m/%d %H:%M}(日本時間)で切れている。", fontsize=12, color="#a00000", bbox=dict(facecolor="#fff2b0", edgecolor="#a00000"))
    for n, letter in enumerate("ABC"):
        v, z = forms[letter], res[letter]
        y = .925 - .022 * n
        if v is None:
            why = "抜けた" if r["result"] == "抜けた" else "合図なし" if r["result"] != "入る" else "形Aが抜けた場面ではない"
            if letter == "C" and r["result"] == "抜けた":
                why = "抜けた後60分に合図なし"
            fig.text(.03, y, f"形{letter}:入らない({why})", fontsize=12, color=COLOR[letter])
            continue
        judge = "目標なし" if pd.isna(v["peak"]) else picture_gate.headline(sg, v["entry"], v["stop"], v["peak"])
        bad = v["judge"] == "見送り"
        stopped = f"  切られた後に2倍へ{'届いた' if z['two_after_stop'] == '○' else '届かず'}" if z["end"] == "損切り" else ""
        text = f"形{letter}:{v['entry_utc'] + 9 * H:%H:%M} 入る → {z['end']} {z['pips']:+.1f} pips({z['end_utc'] + 9 * H:%H:%M}){stopped}  |  {judge}"
        fig.text(.03, y, text, fontsize=11.5, color=COLOR[letter], bbox=dict(facecolor="#ffe3e3", edgecolor="#d00000") if bad else None)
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
    pic_first.require("dride105_blind")
    g.load()  # 2024-02-01 以降の行は持たない
    q, m1, one = g.DATA["q"], g.DATA["m1"], g.DATA["one"]
    assert m1.index.max() < sc.END
    pick = k.read(k.NAME)
    if sys.argv[1] == "table":
        out = []
        for row in pick.itertuples():
            x, _r, forms, res = scene(row, q, m1, one)
            out.append(table_row(row, x, forms, res))
        with open(sc.TAB / CSV, "w", encoding="utf-8", newline="") as fh:
            pd.DataFrame(out).to_csv(fh, index=False)
        print("rows", len(out), "columns", len(out[0]))
        return
    args = sys.argv[2:]
    names = args if args[0].startswith("K") else [f"K{i:03d}" for i in range(int(args[0]), int(args[1]) + 1)]
    OUT.mkdir(parents=True, exist_ok=True)
    for row in pick[pick["name"].isin(names)].itertuples():
        x, r, forms, res = scene(row, q, m1, one)
        (OUT / f"{row.name}.png").write_bytes(draw(x, r, forms, res, one))
    files = list(OUT.glob("K*.png"))
    print("pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
