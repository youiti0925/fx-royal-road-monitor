"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは research_pdca/v9_maride/PREREG_dride103.md(AI の仮の決め方)。
dride101_pics を写して直した物。場面は 15分足の帯(dride103_scenes_bid.csv)。形 A だけ。
表(48 場面。dride102 の 11 列を含む)と、入る所までの絵(docs)と結果の絵(作業用の場所)。右の字が絵からはみ出たら止まる。勝ち負け・pips の結果は計算しない。
  python -B research_pdca/v9_maride/code/dride103_pics.py 最初 最後"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import dride60_scenes as sc  # noqa: E402
import dride102_cols as p102  # noqa: E402
import dride93_pics as p93  # noqa: E402
import dride97_pics as p97  # noqa: E402
import dride98_pics as p98  # noqa: E402

sys.path.insert(0, str(sc.ROOT / "scripts"))
import picture_gate  # noqa: E402

DOC = sc.ROOT / "docs/research/v9_maride/dride103"
REVEAL = Path("/tmp/claude-0/s/297670254253/scratchpad/dride103_reveal")
RED, LOOSE = p98.RED, p98.LOOSE


def seen_all():
    """dride93〜101 で開いた場面の時刻(番号と時刻だけ読む)。"""
    seen = list(p97.seen_times()[0])  # dride95 V と dride96 U
    for name, col, n in (("dride93_scenes.csv", "time_utc", 6), ("dride94_scenes.csv", "touch_utc", 6), ("dride97_entries.csv", "touch_utc", 24), ("dride98_entries.csv", "touch_utc", 30),
                         ("dride99_entries.csv", "touch_utc", 48), ("dride100_entries.csv", "touch_utc", 42), ("dride101_entries.csv", "touch_utc", 10)):
        d = pd.read_csv(sc.TAB / name, comment="#", usecols=lambda c: c in ("name", col))
        if n == 6:
            d = d[d["name"].isin([f"{'Z' if '93' in name else 'W'}{i:03d}" for i in range(1, 7)])]
        assert len(d) == n, (name, len(d))
        seen += list(pd.to_datetime(d[col]))
    return seen


def pick():
    """空きの直後を除いた全場面を時刻順に並べ、同じ間隔の 48。開いた場面や取った場面の前後 8 時間に入る物は、すぐ次の場面にする。"""
    b = pd.read_csv(sc.TAB / "dride103_scenes_bid.csv", comment="#", parse_dates=["touch_utc", "gone_utc"])
    base = b[b.state == "触れ"]
    pool = base[base.after_gap.isna()].sort_values(["touch_utc", "wave"]).reset_index(drop=True)
    seen = seen_all()
    got, skipped = [], 0
    for i in np.round(np.linspace(0, len(pool) - 1, 48)).astype(int):
        j = int(max(i, got[-1] + 1 if got else 0))
        def blocked(j):
            return j in got or any(abs(pool.touch_utc.iat[j] - t) <= 8 * sc.H for t in seen + [pool.touch_utc.iat[k] for k in got])
        while j < len(pool) and blocked(j):
            j += 1
            skipped += 1
        if j >= len(pool):  # 次の場面が無い(一番新しい所)。直前の空いている場面(私の決め)
            j = int(i)
            while blocked(j):
                j -= 1
            print("no later scene; took an earlier one for index", len(got) + 1)
        got.append(j)
    q = pool.iloc[got].reset_index(drop=True)
    q["name"] = [f"E{i + 1:03d}" for i in range(len(q))]
    return q, len(base), len(base) - len(pool), len(pool), skipped, len(seen)


def draw(q, r, a, one, blind):
    """blind=True の時は、one は形Aが入る(決まる)時刻より前で切れたものを渡す。戻り値は PNG のバイト列。"""
    T, lo, hi, H, M = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.H, sc.M
    sg = 1 if q.side == "買い" else -1
    E = a["entry_utc"] if a else r["end_utc"]
    if blind:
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
        lines = [(a["entry"], "black", "-", 1.1, f"A {picture_gate.entry_label(sg, a['entry'], a['stop'], a['peak']) if not pd.isna(a['peak']) else '入る'} {a['entry']:.3f}"),
                 (a["stop"], RED, "-", 1.3, f"A 損切り {a['stop']:.3f}"), (a["two_r"], RED, LOOSE, 1.3, f"A 2倍 {a['two_r']:.3f}")]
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
    for ax, title in zip(axes, (f"1時間足 {len(h1)}本({'形A が入る' if a else '入らないと決まった'}時刻より前に閉じた足まで)", "5分足 (点線 = 触れた足の手前)" if blind else "5分足 前4時間〜後4時間(点線 = 触れた足の手前)", "1分足 触れる60分前から(点線 = 触れた分の手前)" if blind else "1分足 触れる60分前〜後4時間(点線 = 触れた分の手前)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    fig.text(.03, .978, f"{q['name']}  {q.side}   触れた時刻 {T + 9 * H:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   帯の幅 {q.width_pips} pips   触れた深さ {r['depth_pips']} pips", fontsize=13)
    fig.text(.03, .958, "入る所まで(結果は見えない)  帯は 15分足" if blind else "後の動きまで描いた絵(帯は 15分足)", fontsize=13, color="#a00000")

    def row(label, p):
        if pd.isna(p["peak"]):
            return f"{label}:{p['entry_utc'] + 9 * H:%H:%M} に入る  損切り幅 {p['R_pips']} pips  山谷まで:目標なし"
        return f"{label}:{p['entry_utc'] + 9 * H:%H:%M} に入る  損切り幅 {p['R_pips']} pips  {picture_gate.headline(sg, p['entry'], p['stop'], p['peak'])}"

    if a:
        fig.text(.03, .917, row("形A(黒▲▼・赤)", a), fontsize=12, color="black")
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


def away(x, r, m1):
    """入る前(入らない場面も触れた分)までで分かる列。"""
    T, G = x.touch_utc, x.gone_utc
    buy = x.side == "買い"
    seg = m1[(m1.index >= G) & (m1.index < T)]
    far = np.nan if seg.empty else (seg.BidHigh.max() - x.band_hi if buy else x.band_lo - seg.BidLow.min())
    hour = m1[(m1.index >= T - 60 * sc.M) & (m1.index < T)].BidClose
    at = float(m1.BidClose.loc[T])
    moved = np.nan if hour.empty else ((hour.iat[0] - at) if buy else (at - hour.iat[0]))
    return dict(gone_utc=G, hours_away=round((T - G).total_seconds() / 3600, 2), away_pips=round(float(far) * 100, 1), approach60=round(float(moved) * 100, 1))


COLS = ("name wave side touch_utc A_result depth_pips width_pips band_lo band_hi A_entry_utc A_entry A_stop A_R_pips A_two_r A_peak A_ratio A_judge "
        "sma20_slope_pips slope_with sma20 entry_side_of_sma range60_pips minutes_in_band gone_utc hours_away away_pips approach60").split()


COLS11 = "edge_rejects_4d edge_rejects_1d crossed_4d crossed_against_4d break_move_pips hours_since_break touches_since_break h1_swing_dir swing_with pos_in_range_4d last5m_bar_pips".split()


def table(q, done, one, m1):
    out = []
    for (_, x), (r, a, _again, _c) in zip(q.iterrows(), done):
        row = dict(name=x["name"], wave=x.wave, side=x.side, touch_utc=x.touch_utc, A_result=r["result"], depth_pips=r["depth_pips"], width_pips=x.width_pips, band_lo=x.band_lo, band_hi=x.band_hi)
        for f in ("entry_utc", "entry", "stop", "R_pips", "two_r", "peak", "ratio", "judge"):
            row[f"A_{f}"] = "" if a is None else a[f]
        row.update(p97.extra(x, r, one))
        row.update(away(x, r, m1))
        extra11 = dict.fromkeys(COLS11, "")
        if a is not None:
            qq = pd.Series(dict(name=x["name"], src="dride103", side=x.side, touch_utc=x.touch_utc, band_lo=x.band_lo, band_hi=x.band_hi, A_entry_utc=a["entry_utc"], A_entry=a["entry"]))
            got = p102.measure(one, qq)
            assert p102.measure(one[one.index < a["entry_utc"]], qq) == got
            extra11.update({k: got[k] for k in COLS11})
        row.update(extra11)
        out.append(row)
    t = pd.DataFrame(out)[COLS + [c for c in COLS11 if c not in COLS]]
    with open(sc.TAB / "dride103_entries.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. PREREG_dride103. 48 scenes on 15-min-bar bands (Bid). Do not open before the blind answers are written. No win/loss or pips columns.\n")
        t.to_csv(fh, index=False)
    return t


def norm(d):
    """数の型の違い(float と np.float64)を無視して、値を比べる形にする。"""
    return repr(None if d is None else {k: float(v) if isinstance(v, (int, float, np.integer, np.floating)) else str(v) for k, v in d.items()})


def main():
    lo_i, hi_i = int(sys.argv[1]), int(sys.argv[2])
    m1, _ = sc.load()  # 2022-02-11 より前と 2024-02-01 以降は持たない
    assert m1.index.max() < sc.END
    one = sc.side_px(m1, "BUY")  # Bid
    assert float((one.Close - m1.BidClose).abs().max()) == 0.0
    q, n_base, n_gap, n_pool, n_skip, n_seen = pick()
    done = [p98.work(x, m1, one) for _, x in q.iterrows()]
    t = table(q, done, one, m1) if lo_i == 0 else None
    DOC.mkdir(parents=True, exist_ok=True)
    REVEAL.mkdir(parents=True, exist_ok=True)
    same = 0
    for i in range(lo_i, min(hi_i, len(q))):
        x, (r, a, again, c) = q.iloc[i], done[i]
        E = a["entry_utc"] if a else r["end_utc"]
        cut_m1, cut_one = m1[m1.index < E], one[one.index < E]
        r2, a2, _again, _c2 = p98.work(x, cut_m1, cut_one)  # 後の足を消して作り直す
        png = draw(x, r, a, cut_one, True)
        png2 = draw(x, r2, a2, cut_one, True)
        keys = ("result", "depth_pips", "end_utc")
        same += png == png2 and norm(a) == norm(a2) and norm(away(x, r, m1)) == norm(away(x, r2, m1[m1.index < max(E, x.touch_utc + sc.M)])) and all(r[k] == r2[k] for k in keys) and norm(p97.extra(x, r, one)) == norm(p97.extra(x, r2, cut_one))
        (DOC / f"{x['name']}.png").write_bytes(png)
        (REVEAL / f"{x['name']}.png").write_bytes(draw(x, r, a, one, False))
    # 絵どうしの重なり(結果は見ない): 後の場面の 1時間足に、前の場面の後 4 時間が写るか
    hours = one.Close.resample("60min").last().dropna().index
    ends = [a["entry_utc"] if a else r["end_utc"] for r, a, _b, _c in done]
    seen_by = [x for x, e in zip(q["name"], ends) if any(e2 > e and hours[max(hours.searchsorted(e2) - 96, 0)] < e + 4 * sc.H for e2 in ends)]
    old = seen_all()
    leak = [x for x, t_ in zip(q["name"], q.touch_utc) if any(s_ > t_ and hours[max(hours.searchsorted(s_) - 96, 0)] < t_ + 4 * sc.H for s_ in old)]
    print("aftermath may be inside 1h chart of an already opened picture", len(leak), "of", len(q), "| among E001-E006", [n_ for n_ in leak if n_ <= "E006"])
    w = q.width_pips
    print("touch scenes", n_base, "after gap", n_gap, "usable", n_pool, "picked", len(q), "skipped", n_skip, "seen", n_seen, "| cut test same", same, "/", min(hi_i, len(q)) - lo_i)
    if t is not None:
        e = t[t.A_result == "入る"]
        print("judge", e.A_judge.value_counts().to_dict(), "| side", t.side.value_counts().to_dict(), "| slope_with", t.slope_with.value_counts().to_dict())
        for c_ in ("hours_away", "away_pips", "approach60"):
            v = t[c_]
            print(c_, "min", v.min(), "median", round(float(v.median()), 2), "max", v.max(), "nan", int(v.isna().sum()), "neg", int((v < 0).sum()), [t["name"].iat[k] for k in np.flatnonzero((v <= 0).to_numpy())][:12])
        print("A R_pips", e.A_R_pips.astype(float).min(), float(e.A_R_pips.astype(float).median()), e.A_R_pips.astype(float).max(), "| entry far from band", int((((e.A_entry.astype(float) - e.band_hi).where(e.side == "買い", e.band_lo - e.A_entry.astype(float))) * 100 > 30).sum()))
    if t is not None:
        for cols in (["touch_utc", "side"], ["A_entry_utc", "side"]):
            x = t[(t[cols[0]].astype(str) != "") & t.duplicated(cols, keep=False)]
            print("same", cols[0], [(n_, str(v_), sd) for n_, v_, sd in zip(x["name"], x[cols[0]], x.side)])
    res = pd.Series([r["result"] for r, *_ in done]).value_counts().to_dict()
    print("A", res, "| width <10", int((w < 10).sum()), "10-20", int(((w >= 10) & (w < 20)).sum()), ">=20", int((w >= 20).sum()))
    print("visible in a later blind picture", len(seen_by), seen_by, "| min gap days", round(q.touch_utc.diff().min().total_seconds() / 86400, 2))
    print("pictures", len(list(DOC.glob("E*.png"))), "reveal", len(list(REVEAL.glob("E*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("E*.png")) // 1000)


if __name__ == "__main__":
    main()
