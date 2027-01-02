"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride85 の入り直しを入る所まで描く(右端 = 入る足。その後は描かない・結果の表は読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride85_pics.py 最初 最後"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride82_pics as p82  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402
import dride85_scenes as s85  # noqa: E402

sc, plt, Image, PURPLE, p74 = p82.sc, p82.plt, p82.Image, p82.PURPLE, p82.p74
PIP, M, H = sc.PIP, sc.M, sc.H
DOC = sc.ROOT / "docs/research/v9_maride/dride85"
COLOR = {"p5": "#e00000", "p10": "#8b1038"}
T2C = {"p5": "#00a040", "p10": "#005a20"}


def draw(q, a, main, prior):
    sg = 1 if q["side"] == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, e, a_in, a_out = q["r_in_utc"], q["r_in_price"], q["a_in_utc"], a.a_stop_utc
    past = main.iloc[:main.index.searchsorted(t)]
    assert past.index.max() < t
    one = sc.side_px(past, q["side"])
    h_all = one.resample("60min").agg(sc.AGG).dropna()
    h1 = h_all.iloc[max(h_all.index.searchsorted(a_in - M, side="right") - 72, 0):]
    f_all = one.resample("5min").agg(sc.AGG).dropna()
    long_wait = len(f_all) - f_all.index.searchsorted(a_in) + 36 > 180 or t - (a_in - 3 * H) > 15 * H
    f5 = f_all.iloc[-144:] if long_wait else f_all.iloc[max(f_all.index.searchsorted(a_in - M, side="right") - 36, 0):]
    f1 = one.iloc[one.index.searchsorted(t - 90 * M):]
    skip = q["state"] == "見送り40"
    forms = [f for f in ("p5", "p10") if q["form"] in (f, "both")]
    name = "見送り" if skip else picture_gate.entry_label(sg, e, q[f"stop_{forms[0]}"], q[f"t2_{forms[0]}"])
    levels = [(e, "black", "-", 1.2, f"{name} {e:.3f}"),
              (a.a_in_price, "#666666", "--", 1.0, f"aの入値 {a.a_in_price:.3f}"),
              (q["s0"], "#999999", "-", .7, f"元の損切りs0 {q['s0']:.3f}")]
    for f in forms:
        levels.append((q[f"stop_{f}"], COLOR[f], ":" if f == "p5" else "--", 1.7, f"損切り{f} {q[f'stop_{f}']:.3f}"))
        levels.append((q[f"t2_{f}"], T2C[f], "-" if f == "p5" else "-.", 1.2, f"利確{f} {q[f't2_{f}']:.3f}"))
    for n in (1, 2):
        if pd.notna(q[f"swing{n}"]):
            levels.append((q[f"swing{n}"], PURPLE, "-", .7, f"山谷{n} {q[f'swing{n}']:.3f}"))
    marks = {("aの入った所", a_in, a.a_in_price, "^" if sg > 0 else "v", 11, "black", -.7), ("aの損切り", a_out, a.a_stop, "x", 12, "#0050ff", .7)}
    for f in forms:  # この形の、前の回
        rows, ends = prior[(q["name"], q["src"], f)]
        for p in rows:
            if p["k"] >= q["k"] or "r_in_utc" not in p:
                continue
            if p["state"] == "見送り40":
                marks.add((f"{p['k']}回目の見送り", p["r_in_utc"], p["r_in_price"], "D", 7, "#999999", -.4))
            else:
                marks.add((f"{p['k']}回目の入り直し", p["r_in_utc"], p["r_in_price"], "o", 8, "#c9a06a", -.4))
                marks.add((f"{p['k']}回目の損切り({f})", ends[p["k"]], p["stop"], "x", 10, "#7a3db8" if f == "p5" else "#3d1a6e", .4))
    marks = sorted(marks, key=lambda m: (m[1], m[0])) + [("今回入る所", t, e, "o", 10, "#e07800", 0)]
    spec = ((h1, f"60分足 {s} aの入る72本前から入り直す足まで(最後は途中)"),
            (f5, f"5分足 {s} " + ("長いので入り直す足の前12時間" if long_wait else "aの入る3時間前から入り直す足まで")),
            (f1, f"1分足 {s} 入り直す足の90分前から"))
    fig = plt.figure(figsize=(15, 14), dpi=90)
    for i, ((f, title), pos) in enumerate(zip(spec, ([.06, .645, .78, .23], [.06, .35, .78, .245], [.06, .045, .78, .255]))):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        p82.relabel(ax, levels)
        at = lambda when: f.index.searchsorted(when, side="right") - 1
        missing = []
        for label, when, price, marker, size, color, dx in marks:
            if when - M >= f.index[0]:
                ax.plot(at(when - M) + (dx if i == 0 else 0), price, marker=marker, ms=size, mew=3 if marker == "x" else 1, color=color, ls="", zorder=10)
            else:
                missing.append(label)
        ax.set_title(title + ("  ※" + "・".join(missing) + "は左の図の外" if missing else ""), fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    if skip:
        fig.text(.06, .978, f"見送り(元の損切りが 40 pips 以上:{q['w0_pips']} pips)", fontsize=17, color="#d00000")
    fig.text(.06, .954, f"{q['no']}({q['name']})  {'買い' if sg > 0 else '売り'}   入り直し {q['k']}回目   形 {q['form']}   入る値段 {e:.3f}({t:%Y-%m-%d %H:%M} UTC)   元の幅 w0 {q['w0_pips']} pips", fontsize=13)
    y = .935
    for f in forms:
        _, risk, gain, _ = picture_gate.check(sg, e, q[f"stop_{f}"], q[f"t2_{f}"])
        fig.text(.06, y, f"{f}: 損切り幅 {risk} pips / 利確幅 {gain} pips   {picture_gate.headline(sg, e, q[f'stop_{f}'], q[f't2_{f}'])}" + ("(記録。入らない)" if skip else ""), fontsize=11, color=COLOR[f])
        y -= .017
    fig.text(.06, .9, "▲▼ = aの入った所、青× = aの損切り、橙● = 今回入る所、茶● 紫× = 前の入り直しと損切り、灰◆ = 前の見送り、紫の細線 = 直前6時間の山谷", fontsize=10)
    path = DOC / f"{q['no']}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    a, m1, _, merged, _, prior = s85.build()
    p = [dict(r) for r in merged if r["state"] != "戻らない"]
    p.sort(key=lambda r: (r["r_in_utc"], r["name"], r["src"], r["k"], r["form"]))
    for i, r in enumerate(p):
        r["no"] = f"P{i + 1:02d}" if len(p) < 100 else f"P{i + 1:03d}"
        for c in ("stop_p5", "stop_p10", "t2_p5", "t2_p10", "swing1", "swing2"):
            r.setdefault(c, None)
    with open(sc.TAB / "dride85_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only. picture number <-> re-entry. time order. no results.\n")
        pd.DataFrame(p)[["no", "name", "src", "k", "form", "state"]].to_csv(fh, index=False)
    a0, z = int(sys.argv[1]), int(sys.argv[2])
    DOC.mkdir(parents=True, exist_ok=True)
    for q in p[a0:z]:
        row = a[(a["name"] == q["name"]) & (a.src == q["src"])]
        assert len(row) == 1
        draw(q, row.iloc[0], m1, prior)
    files = list(DOC.glob("P*.png"))
    print("planned", len(p), "| drawn now", len(p[a0:z]), "| files", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
