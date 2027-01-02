"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride95_scenes_bid の確かめる組から 24 場面(空きの直後と、見た絵の場面の前後 8 時間を除き、時刻順に等間隔)。
絵 A は入る足の終わりまでしか描かない。絵 B(結果つき)は別の場所に保存し、開かない。結果は計算しない。
  python -B research_pdca/v9_maride/code/dride97_pics.py 最初 最後"""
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
import dride93_pics as p93  # noqa: E402
import dride96_pics as p96  # noqa: E402

sys.path.insert(0, str(sc.ROOT / "scripts"))
import picture_gate  # noqa: E402

DOC = sc.ROOT / "docs/research/v9_maride/dride97"
REVEAL = Path("/tmp/claude-0/s/297670254253/scratchpad/dride97_reveal")


def seen_times():
    a = pd.read_csv(sc.TAB / "dride95_scenes.csv", comment="#", parse_dates=["touch_utc"])
    b = pd.read_csv(sc.TAB / "dride95_scenes_bid.csv", comment="#", parse_dates=["touch_utc", "gone_utc"])
    u = pd.read_csv(sc.TAB / "dride96_entries.csv", comment="#", parse_dates=["touch_utc"])
    v = a[a["name"].notna()]
    key = ["side", "band_lo", "band_hi"]
    again = b.merge(v[key + ["gone_utc"]].assign(gone_utc=pd.to_datetime(v.gone_utc)), on=key + ["gone_utc"])
    return sorted(set(v.touch_utc) | set(u.touch_utc) | set(again.touch_utc)), b


def pick():
    seen, b = seen_times()
    base = b[(b.group == "確かめる組") & b.after_gap.isna()]
    near = base.touch_utc.apply(lambda t: any(abs(t - s) <= 8 * sc.H for s in seen))
    pool = base[~near].sort_values(["touch_utc", "wave"])
    q = pool.iloc[np.round(np.linspace(0, len(pool) - 1, 24)).astype(int)].reset_index(drop=True)
    q["name"] = [f"B{i + 1:03d}" for i in range(len(q))]
    return q, seen, (int((b.group == "確かめる組").sum()), len(base), len(pool))


def work(q, m1, one):
    r = p96.work(q, m1, one)
    T = q.touch_utc
    r.setdefault("end_utc", T + 120 * sc.M)  # 合図なし
    return r


def extra(q, r, one):
    """入る前に分かる列だけ。"""
    T, E, lo, hi, H = q.touch_utc, r["end_utc"], float(q.band_lo), float(q.band_hi), sc.H
    sg = 1 if q.side == "買い" else -1
    closes = one[one.index < E].Close.resample("60min").last().dropna()
    sma = closes[closes.index + H <= E].rolling(20).mean()
    slope = round((sma.iat[-1] - sma.iat[-6]) * 100, 1)
    before = one[(one.index >= T - 60 * sc.M) & (one.index < T)]
    inside = one[(one.index >= T) & (one.index < E)].Close
    return dict(sma20_slope_pips=slope, slope_with="○" if sg * slope > 0 else "×", sma20=round(float(sma.iat[-1]), 3),
                entry_side_of_sma="" if r["result"] != "入る" else "上" if r["entry"] > sma.iat[-1] else "下",
                range60_pips=round((before.High.max() - before.Low.min()) * 100, 1),
                minutes_in_band=int(((inside >= lo - sc.EPS) & (inside <= hi + sc.EPS)).sum()))


def draw(q, r, data, blind, folder):
    """blind=True は data が入る足の終わりまでで切れている(後の足は渡さない)。"""
    one = data
    T, lo, hi, H, M = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.H, sc.M
    sg = 1 if q.side == "買い" else -1
    entry_on = r["result"] == "入る"
    E = r["end_utc"]
    h1 = one[(one.index >= E - 40 * 24 * H) & (one.index < E)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= E].iloc[-96:]
    f5 = one[(one.index >= T - 4 * H) & (one.index < T + 4 * H)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < T + 120 * M)]
    fig, axes = plt.subplots(3, 1, figsize=(15, 14), dpi=90)
    fig.subplots_adjust(left=.03, right=.86, top=.88, bottom=.04, hspace=.22)
    p93.candles(axes[0], h1, None, lo, hi, 12, "%m/%d %H:%M")
    p93.candles(axes[1], f5, T.floor("5min"), lo, hi, 12, "%H:%M")
    p93.candles(axes[2], f1, T, lo, hi, 15, "%H:%M")
    if blind:
        assert one.index.max() < E and max(f5.index.max() + 5 * M, f1.index.max() + M, h1.index.max() + H) <= E
        closes = one.Close.resample("60min").last().dropna()
        sma = closes[closes.index + H <= E].rolling(20).mean().reindex(h1.index)
        axes[0].plot(np.arange(len(h1)), sma.to_numpy(), color="#e07b00", lw=1.4, zorder=4)
    lines = []
    if entry_on:
        e = r["entry"]
        lines = [(e, "black", "-", 1.2, f"{'入る' if pd.isna(r['peak']) else picture_gate.entry_label(sg, e, r['stop'], r['peak'])} {e:.3f}"),
                 (r["stop"], "#d40000", "-", 1.3, f"損切り {r['stop']:.3f}"), (r["two_r"], "#1a8f3c", ":", 1.1, f"2倍の所 {r['two_r']:.3f}")]
        if pd.notna(r["peak"]):
            lines.append((r["peak"], "#6a3fb5", "--", 1.3, f"1時間足の{'山' if sg > 0 else '谷'} {r['peak']:.3f}"))
    for i, (ax, f, step) in enumerate(zip(axes, (h1, f5, f1), (None, "5min", "1min"))):
        show = lines if i else [v for v in lines if v[1] == "#6a3fb5"]
        if not show:
            continue
        y0, y1 = ax.get_ylim()
        y0, y1 = min([y0] + [v[0] for v in show]), max([y1] + [v[0] for v in show])
        y0, y1 = y0 - (y1 - y0) * .04, y1 + (y1 - y0) * .04
        ax.set_ylim(y0, y1)
        last = -1
        for val, color, ls, lw, text in sorted(show):
            ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
            last = max((val - y0) / (y1 - y0), last + .075)
            ax.text(1.045, last, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
        if i and entry_on:
            bar = (E - (5 * M if i == 1 else M)).floor(step)  # 入る値段になった足(終わり = 入る時刻)
            ax.plot(f.index.searchsorted(bar), r["entry"], "^" if sg > 0 else "v", color="black", ms=11, zorder=6)
    for ax, title in zip(axes, (f"1時間足 {len(h1)}本({'入る時刻' if entry_on else '決まった時刻'}より前に閉じた足まで)" + ("  橙の線 = 20本平均" if blind else ""), "5分足 (点線 = 触れた足の手前)" if blind else "5分足 前4時間〜後4時間(点線 = 触れた足の手前)", "1分足 触れる60分前から(点線 = 触れた分の手前)" if blind else "1分足 前60分〜後120分(点線 = 触れた分の手前)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    jst = T + 9 * H
    fig.text(.03, .968, f"{q['name']}  {q.side}   触れた時刻 {jst:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   帯へ入った深さ {r['depth_pips']} pips", fontsize=14)
    fig.text(.03, .946, "入る所まで(結果は見えない)  確かめる組" if blind else "後の動きまで描いた絵(確かめる組)", fontsize=13, color="#a00000")
    if not entry_on:
        word = "抜けた・入らない" if r["result"] == "抜けた" else "合図なし・入らない(触れてから120分)"
        fig.text(.03, .915, word, fontsize=20, color="#d40000")
    else:
        head = f"入る {(E + 9 * H):%H:%M}(触れて {r['minutes']} 分)  Bid {r['entry_bid']:.3f} / Ask {r['entry_ask']:.3f}({'買いは Ask' if sg > 0 else '売りは Bid'} で入る)  損切り幅 {r['R_pips']} pips"
        fig.text(.03, .924, head, fontsize=13)
        if pd.isna(r["peak"]):
            fig.text(.03, .900, "目標なし(離れた一番遠い所までに、越えられていない1時間足の山谷が無い)", fontsize=15, color="#d40000")
        else:
            text = picture_gate.headline(sg, r["entry"], r["stop"], r["peak"])
            fig.text(.03, .900, f"山谷まで {r['peak_pips']} pips = 損切り幅の {r['ratio']} 倍   {text}", fontsize=15, color="#d40000" if r["judge"] == "見送り" else "black")
    buf = io.BytesIO()
    fig.savefig(buf)
    plt.close(fig)
    path = folder / f"{q['name']}.png"
    for n in (256, 128, 64, 32):
        buf.seek(0)
        Image.open(buf).convert("RGB").quantize(n).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    m1, _ = sc.load()  # 2022-02-11 より前と 2024-02-01 以降は持たない
    assert m1.index.max() < sc.END
    one = sc.side_px(m1, "BUY")  # Bid
    assert float((one.Close - m1.BidClose).abs().max()) == 0.0
    q, seen, counts = pick()
    rows, cut_ok = [], 0
    for _, x in q.iterrows():
        r = work(x, m1, one)
        E = r["end_utc"]
        again = work(x, m1[m1.index < E], one[one.index < E])  # 後の足を消しても同じか
        cut_ok += repr(sorted(again.items())) == repr(sorted(r.items()))
        rows.append(r)
    t = pd.DataFrame([{**r, **extra(x, r, one)} for (_, x), r in zip(q.iterrows(), rows)])
    t = t.drop(columns="end_utc")
    t.insert(5, "decided_utc", [r["end_utc"] for r in rows])
    if "minutes" in t:
        t["minutes"] = t["minutes"].astype("Int64")
    with open(sc.TAB / "dride97_entries.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. 24 scenes from the check group (Bid). Only values known by the decision time. No outcome columns.\n")
        t.to_csv(fh, index=False)
    DOC.mkdir(parents=True, exist_ok=True)
    REVEAL.mkdir(parents=True, exist_ok=True)
    for i in range(int(sys.argv[1]), min(int(sys.argv[2]), len(q))):
        x, r = q.iloc[i], rows[i]
        E = r["end_utc"]
        draw(x, r, one[one.index < E], True, DOC)
        draw(x, r, one, False, REVEAL)
    # 時刻の重なり(結果は見ない): 後の場面の絵の 1時間足に、前の場面の後の値動きが写るか
    hours = one.Close.resample("60min").last().dropna().index
    def start(E2):
        return hours[max(hours.searchsorted(E2) - 96, 0)]
    ends = [r["end_utc"] for r in rows]
    among = sum(any(e2 > e and start(e2) < e + 4 * sc.H for e2 in ends) for e in ends)
    from_seen = sum(any(s > e and start(s) < e + 4 * sc.H for s in seen) for e in ends)
    print("check group / no gap / after 8h filter", counts, "| cut test same", cut_ok, "/", len(rows))
    print(t.result.value_counts().to_dict(), "|", t.judge.value_counts().to_dict(), "| side", t.side.value_counts().to_dict(), "| slope_with", t.slope_with.value_counts().to_dict())
    print("visible in a later A picture", among, "| visible in a picture already opened", from_seen,
          "| pictures A", len(list(DOC.glob("B*.png"))), "B", len(list(REVEAL.glob("B*.png"))), "| max KB", max(f.stat().st_size for f in DOC.glob("B*.png")) // 1000)


if __name__ == "__main__":
    main()
