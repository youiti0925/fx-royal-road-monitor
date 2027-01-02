"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは PREREG_dride104.md。
dride104 の G001〜G048 の後の動きまで描いた絵(作業用の場所だけ。docs には置かない)。先の答え 48 行のコミット後に作る。勝ち負け・pips は計算しない。
  python -B research_pdca/v9_maride/code/dride104_reveal_pics.py 最初 最後"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride104b_pics as g  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

p104 = g.p104
p, sc, p93, picture_gate = p104.p, p104.sc, p104.p93, p104.picture_gate
RED, LOOSE, BLUE, DOT = p104.RED, p104.LOOSE, p104.BLUE, p104.DOT
OUT = p104.SCRATCH / "dride104_reveal"


def draw(q, r, a, b_, one):
    """dride104_pics.draw と同じ作り。5分足と1分足を、入ってから(抜けた場面は決まってから)4時間後まで描く。"""
    T, lo, hi, H, M = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.H, sc.M
    sg = 1 if q.side == "買い" else -1
    E = a["entry_utc"] if a else r["end_utc"]
    Z = E + 4 * H
    h1 = one[(one.index >= E - 40 * 24 * H) & (one.index < E)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= E].iloc[-96:]
    f5 = one[(one.index >= T - 4 * H) & (one.index < Z)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < Z)]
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
    for ax, title in zip(axes, (f"1時間足 {len(h1)}本({'形A が入る' if a else '入らないと決まった'}時刻より前に閉じた足まで)", "5分足 前4時間〜" + ("入って" if a else "決まって") + "から4時間(点線 = 触れた足の手前)", "1分足 触れる60分前〜" + ("入って" if a else "決まって") + "から4時間(点線 = 触れた分の手前)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    fig.text(.03, .978, f"{q['name']}  {q.side}   触れた時刻 {T + 9 * H:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   帯の幅 {q.width_pips} pips   触れた深さ {r['depth_pips']} pips", fontsize=13)
    fig.text(.03, .958, "後の動きまで描いた絵  帯は 15分足   赤の線 = 形A、青の線 = 形B(損切りは帯の外まで)", fontsize=13, color="#a00000")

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


def scenes(m1, one):
    """表(コミット済み)の触れた時刻・帯から、入る所までの絵と同じ計算をし直す。表の値と合わなければ止まる。"""
    t = pd.read_csv(sc.TAB / g.NAME, comment="#", parse_dates=["touch_utc"])
    u = g.s.b.scenes()
    for _, row in t.iterrows():
        x = u[(u.touch_utc == row.touch_utc) & (u.wave == row.wave) & (u.side == row.side)]
        assert len(x) >= 1
        x = x[(x.band_lo - row.band_lo).abs() < 1e-9].iloc[0].copy()
        x["name"] = row["name"]
        yield x, row


def main():
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    m1, one, _hours = g.s.b.data()
    OUT.mkdir(parents=True, exist_ok=True)
    for x, row in list(scenes(m1, one))[lo:hi]:
        r, a, _E = g.s.work(x, m1, one)
        v = p104.form_b(x, one, a)
        assert r["result"] == row.A_result
        if a is not None:
            assert (a["entry"], a["stop"], v["stop"]) == (row.A_entry, row.A_stop, row.B_stop), x["name"]
        (OUT / f"{x['name']}.png").write_bytes(draw(x, r, a, v, one))
    files = list(OUT.glob("G*.png"))
    print("pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
