"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは research_pdca/v9_maride/PREREG_dride104.md(AI の仮の決め方)。
dride104 の表(G と H。形 A と形 B の列)と、H(作りの確かめ)の入る所までの絵。結果の絵と G の絵は作らない。勝ち負け・pips の結果は計算しない。
  python -B research_pdca/v9_maride/code/dride104_pics.py"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride104_scenes as s104  # noqa: E402
import dride103_pics as p  # noqa: E402  (matplotlib Agg はここで決まる)
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

sc, p93, p98, picture_gate = p.sc, p.p93, p.p98, p.picture_gate
RED, LOOSE, BLUE, DOT = p.RED, p.LOOSE, "#1f5fbf", (0, (2, 3))
DOC = sc.ROOT / "docs/research/v9_maride/dride104_build"
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad")


def draw(q, r, a, b_, one):
    """dride103_pics.draw に形 B の線を足した、入る所までの絵。one は入る(決まる)時刻より前で切れたもの。"""
    T, lo, hi, H, M = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.H, sc.M
    sg = 1 if q.side == "買い" else -1
    E = a["entry_utc"] if a else r["end_utc"]
    assert one.index.max() < E
    h1 = one[(one.index >= E - 40 * 24 * H) & (one.index < E)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= E].iloc[-96:]
    f5 = one[(one.index >= T - 4 * H) & (one.index < T + 4 * H)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < T + 240 * M)]
    fig, axes = plt.subplots(3, 1, figsize=(15, 15), dpi=90)
    fig.subplots_adjust(left=.03, right=.80, top=.845, bottom=.035, hspace=.2)
    p93.candles(axes[0], h1, None, lo, hi, 12, "%m/%d %H:%M")
    p93.candles(axes[1], f5, T.floor("5min"), lo, hi, 12, "%H:%M")
    p93.candles(axes[2], f1, T, lo, hi, 30, "%H:%M")
    lines, peak_line = [], []
    if a:
        lines = [(a["entry"], "black", "-", 1.1, f"入る値段 {a['entry']:.3f}"),
                 (a["stop"], RED, "-", 1.3, f"A 損切り {a['stop']:.3f}"), (a["two_r"], RED, LOOSE, 1.3, f"A 2倍 {a['two_r']:.3f}")]
        same = "(Aと同じ)" if b_["stop"] == a["stop"] else ""
        lines += [(b_["stop"], BLUE, DOT, 2.2, f"B 損切り {b_['stop']:.3f}{same}"), (b_["two_r"], BLUE, (0, (9, 5)), 1.6, f"B 2倍 {b_['two_r']:.3f}{same}")]
        if not pd.isna(a["peak"]):
            peak_line = [(a["peak"], "#6a3fb5", "--", 1.3, f"1時間足の{'山' if sg > 0 else '谷'} {a['peak']:.3f}")]
    for i, (ax, f, step) in enumerate(zip(axes, (h1, f5, f1), (None, "5min", "1min"))):
        show = (lines + peak_line) if i else peak_line
        if not show:
            continue
        y0, y1 = ax.get_ylim()
        y0, y1 = min([y0] + [v[0] for v in show]), max([y1] + [v[0] for v in show])
        y0, y1 = y0 - (y1 - y0) * .04, y1 + (y1 - y0) * .04
        ax.set_ylim(y0, y1)
        show = sorted(show, key=lambda v: v[0])
        pos = []
        for v in show:
            pos.append(max((v[0] - y0) / (y1 - y0), (pos[-1] if pos else -1) + .068))
        top = .98
        for k in range(len(pos) - 1, -1, -1):
            pos[k] = min(pos[k], top)
            top = pos[k] - .068
        for (val, color, ls, lw, text), y in zip(show, pos):
            ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
            ax.text(1.058, y, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
        if i and a:
            unit = 5 * M if i == 1 else M
            for p, color in [(a, "black")]:
                k = f.index.searchsorted((p["entry_utc"] - unit).floor(step))
                ax.plot(k, p["entry"], "^" if sg > 0 else "v", color=color, ms=11, zorder=6)
    for ax, title in zip(axes, (f"1時間足 {len(h1)}本({'形A が入る' if a else '入らないと決まった'}時刻より前に閉じた足まで)", "5分足 (点線 = 触れた足の手前)", "1分足 触れる60分前から(点線 = 触れた分の手前)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    fig.text(.03, .978, f"{q['name']}  {q.side}   触れた時刻 {T + 9 * H:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   帯の幅 {q.width_pips} pips   触れた深さ {r['depth_pips']} pips", fontsize=13)
    fig.text(.03, .958, "入る所まで(結果は見えない)  帯は 15分足   赤の線 = 形A、青の線 = 形B(損切りは帯の外まで)", fontsize=13, color="#a00000")

    def row(label, p):
        if pd.isna(p["peak"]):
            return f"{label}:{p['entry_utc'] + 9 * H:%H:%M} に入る  損切り幅 {p['R_pips']} pips  山谷まで:目標なし"
        return f"{label}:{p['entry_utc'] + 9 * H:%H:%M} に入る  損切り幅 {p['R_pips']} pips  {picture_gate.headline(sg, p['entry'], p['stop'], p['peak'])}"

    if a:
        for label, pl, y, color in (("形A(赤の線)", a, .928, "black"), ("形B(青の線)", b_, .901, BLUE)):
            bad = not pd.isna(pl["peak"]) and not picture_gate.check(sg, pl["entry"], pl["stop"], pl["peak"])[0]
            fig.text(.03, y, row(label, pl), fontsize=13 if bad else 12, color="#d00000" if bad else color, bbox=dict(facecolor="#ffe3e3", edgecolor="#d00000") if bad else None)
    else:
        word = "抜けた・入らない" if r["result"] == "抜けた" else "合図なし・入らない(触れてから120分)"
        fig.text(.03, .925, word, fontsize=18, color=RED)
    buf = io.BytesIO()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    texts = list(fig.texts) + [t for ax in axes for t in ax.texts]
    over = [t.get_text() for t in texts if t.get_window_extent(rend).x1 > fig.bbox.x1 - 2]
    assert not over, f"字が右にはみ出る: {q['name']} {over}"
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


def form_b(q, one, a):
    """形 B: 入る時刻と値段は A と同じ。損切り =「帯の向こうの端の 1 pip 先」と「触れてからの端の 1 pip 先(A)」の遠い方。"""
    if a is None:
        return None
    sg = 1 if q.side == "買い" else -1
    stop = min(q.band_lo - .01, a["stop"]) if sg > 0 else max(q.band_hi + .01, a["stop"])
    return p98.plan(q, one[one.index < a["entry_utc"]], a["entry_utc"], a["entry"], round(float(stop), 3), sg)


def table(q, done, bs, one, m1, name, note):
    real = sc.TAB
    sc.TAB = SCRATCH  # 同じ作りの表をいったん作業用の場所に出す
    try:
        p.table(q, done, one, m1)
        t = pd.read_csv(SCRATCH / "dride103_entries.csv", comment="#")
    finally:
        sc.TAB = real
    entry = t.A_result == "入る"
    d = np.where(t.side == "買い", t.A_entry - t.band_hi, t.band_lo - t.A_entry) * 100
    t["entry_from_edge_pips"] = pd.Series(d).round(1).where(entry)
    t["band_crossed_4d"] = (t.crossed_4d + t.crossed_against_4d).where(entry).astype("Int64")
    for f in ("stop", "R_pips", "two_r", "ratio", "judge"):
        t[f"B_{f}"] = ["" if v is None else v[f] for v in bs]
    for a, v in zip((d_[1] for d_ in done), bs):
        assert (a is None) == (v is None)
        if a is not None:
            assert v["entry"] == a["entry"] and v["entry_utc"] == a["entry_utc"] and v["R_pips"] >= a["R_pips"]
    with open(sc.TAB / name, "w", encoding="utf-8") as fh:
        fh.write(f"# experiment only / not traded / AI-assumed. PREREG_dride104. {note} No win/loss or pips columns.\n")
        t.to_csv(fh, index=False)
    e = t[entry]
    bR = e.B_R_pips.astype(float)
    print(name, len(t), "A", t.A_result.value_counts().to_dict(), "| side", t.side.value_counts().to_dict())
    print("  stop median A", e.A_R_pips.median(), "B", bR.median(), "| B>15", int((bR > 15).sum()), "| B==A", int((bR == e.A_R_pips).sum()),
          "| max A", e.A_R_pips.max(), "B", bR.max(), "| judge A", e.A_judge.value_counts().to_dict(), "B", e.B_judge.value_counts().to_dict())
    return t


def main():
    m1, one, hours, G, Hq = s104.scenes()
    out = {}
    for q, name, note in ((G, "dride104_entries.csv", "G: not visible in opened pictures nor each other. Do not open before the blind answers are written."),
                          (Hq, "dride104_build_entries.csv", "H: build check only, not counted.")):
        done = []
        for _, x in q.iterrows():
            r, a, _E = s104.work(x, m1, one)
            done.append((r, a, None, None))
        bs = [form_b(x, one, d[1]) for (_, x), d in zip(q.iterrows(), done)]
        table(q, done, bs, one, m1, name, note)
        out[name] = (q, done, bs)
    q, done, bs = out["dride104_build_entries.csv"]
    DOC.mkdir(parents=True, exist_ok=True)
    same = 0
    for (_, x), (r, a, _x, _y), v in zip(q.iterrows(), done, bs):
        E = a["entry_utc"] if a else r["end_utc"]
        cut_m1, cut_one = m1[m1.index < E], one[one.index < E]
        r2, a2, _E = s104.work(x, cut_m1, cut_one)  # 後の足を消して作り直す
        png = draw(x, r, a, v, cut_one)
        same += png == draw(x, r2, a2, form_b(x, cut_one, a2), cut_one) and p.norm(a) == p.norm(a2) and p.norm(v) == p.norm(form_b(x, cut_one, a2))
        (DOC / f"{x['name']}.png").write_bytes(png)
    print("cut test same", same, "/", len(q), "| pictures", len(list(DOC.glob("*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("*.png")) // 1000)


if __name__ == "__main__":
    main()
