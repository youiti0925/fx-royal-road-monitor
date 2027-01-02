"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride95 の作る組から 24 場面(空きの直後と dride95 の絵を除き、時刻順に等間隔)。触れた後、5分足(Bid)の切り替わりの足の終わりで入る形を描く。
後の動きまで描くが、勝ち負け・pips の結果は計算しない。利確の線は描かない(2倍の点線と 1時間足の山の線だけ)。
  python -B research_pdca/v9_maride/code/dride96_pics.py 最初 最後"""
import contextlib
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
import dride95_pics as p95  # noqa: E402

sys.path.insert(0, str(sc.ROOT / "scripts"))
import picture_gate  # noqa: E402

DOC = sc.ROOT / "docs/research/v9_maride/dride96"
WORK = p95.WORK
WING = 5  # 1時間足の山谷の左側の本数


def scenes_bid(one):
    """dride95 は Ask の列で触れを決めていた(間違い)。同じ決め方を Bid で作り直し、別の名前で残す(元の表は変えない)。"""
    real, p95.sc.TAB = sc.TAB, WORK
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            p95.scenes(one)
    finally:
        p95.sc.TAB = real
    text = (WORK / "dride95_scenes.csv").read_text(encoding="utf-8")
    (real / "dride95_scenes_bid.csv").write_text(text, encoding="utf-8")


def pick():
    key = ["side", "band_lo", "band_hi", "gone_utc"]
    seen = pd.read_csv(sc.TAB / "dride95_scenes.csv", comment="#", parse_dates=["gone_utc"])
    seen = set(map(tuple, seen[seen["name"].notna()][key].itertuples(index=False)))  # 前に絵にした 24 場面
    d = pd.read_csv(sc.TAB / "dride95_scenes_bid.csv", comment="#", parse_dates=["touch_utc", "gone_utc"])
    old = np.array([tuple(x) in seen for x in d[key].itertuples(index=False)])
    p = d[(d.group == "作る組") & d.after_gap.isna() & ~old].sort_values(["touch_utc", "wave"])
    q = p.iloc[np.round(np.linspace(0, len(p) - 1, 24)).astype(int)].reset_index(drop=True)
    q["name"] = [f"U{i + 1:03d}" for i in range(len(q))]
    return q, len(p)


def work(q, m1, one):
    """入る所・損切り・山。各時刻はその時刻までの足だけで決める。"""
    T, lo, hi, M, H = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.M, sc.H
    sg = 1 if q.side == "買い" else -1
    f = one[(one.index >= T.floor("5min")) & (one.index < T + 120 * M)].resample("5min").agg(sc.AGG).dropna()
    f = f[f.index + 5 * M <= T + 120 * M]
    r = dict(name=q["name"], wave=q.wave, side=q.side, touch_utc=T, result="合図なし")
    used = f
    for k, b in enumerate(f.itertuples()):
        if (b.Close < lo - sc.EPS) if sg > 0 else (b.Close > hi + sc.EPS):
            r.update(result="抜けた", end_utc=b.Index + 5 * M)
            used = f.iloc[:k + 1]
            break
        if sg * (b.Close - b.Open) > 0 and ((b.Close > hi + sc.EPS) if sg > 0 else (b.Close < lo - sc.EPS)):
            r.update(result="入る", end_utc=b.Index + 5 * M)
            used = f.iloc[:k + 1]
            break
    depth = (hi - used.Low.min()) if sg > 0 else (used.High.max() - lo)
    r["depth_pips"] = round(depth * 100, 1)
    before = one[(one.index >= T - 60 * M) & (one.index < T)].resample("5min").agg(sc.AGG).dropna()
    before = before[before.index + 5 * M <= T]
    dirs = np.sign(before.Close - before.Open).to_numpy()
    run = 0
    for x in dirs[::-1]:
        if x == 0 or x != dirs[-1]:
            break
        run += 1
    r["run60_bars"], r["run60_dir"] = run, "" if run == 0 else "上" if dirs[-1] > 0 else "下"
    r["range10_pips"] = q.range10_pips
    if r["result"] != "入る":
        return r
    E = r["end_utc"]
    last = m1[(m1.index >= used.index[-1]) & (m1.index < E)].iloc[-1]
    bid, ask = float(used.Close.iat[-1]), float(last.AskClose)
    entry = ask if sg > 0 else bid
    if sg > 0:
        stop = float(used.Low.min()) - .01  # Bid の安値の 1 pip 下
    else:
        stop = float(m1[(m1.index >= used.index[0]) & (m1.index < E)].AskHigh.max()) + .01  # 売りは Ask の高値の 1 pip 上
    risk = round(100 * sg * (entry - stop), 1)
    far = hi + q.far_pips / 100 if sg > 0 else lo - q.far_pips / 100
    h1 = one[(one.index >= E - 40 * 24 * H) & (one.index < E)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= E].iloc[-96:]
    v = sg * (h1.High if sg > 0 else h1.Low).to_numpy()
    tail = one[(one.index >= h1.index[-1] + H) & (one.index < E)]
    tail = sg * (tail.High if sg > 0 else tail.Low).to_numpy()
    peaks = []
    for i in range(WING, len(v)):  # 左 5 本より高く、そのあと入る時刻まで一度も越えられていない(右側の本数は求めない)
        later = max(v[i + 1:].max() if i + 1 < len(v) else -np.inf, tail.max() if len(tail) else -np.inf)
        if v[i] > v[i - WING:i].max() and later <= v[i] + sc.EPS:
            if sg * entry < v[i] <= sg * far + 5e-4:
                peaks.append(v[i])
    peak = round(float(sg * min(peaks)), 3) if peaks else np.nan
    r.update(entry_utc=E, minutes=int((E - T) / M), entry_bid=round(bid, 3), entry_ask=round(ask, 3), entry=round(entry, 3), stop=round(stop, 3),
             R_pips=risk, two_r=round(entry + sg * 2 * risk / 100, 3), peak=peak, peak_pips=np.nan, ratio=np.nan, judge="目標なし")
    if peaks:
        ok, _, gain, rr = picture_gate.check(sg, entry, stop, peak)
        r.update(peak_pips=gain, ratio=round(rr, 2), judge="2倍以上" if ok else "見送り")
    return r


def draw(q, r, one):
    T, lo, hi, H, M = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.H, sc.M
    sg = 1 if q.side == "買い" else -1
    entry_on = r["result"] == "入る"
    E = r["entry_utc"] if entry_on else T
    h1 = one[(one.index >= E - 40 * 24 * H) & (one.index < E)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= E].iloc[-96:]
    f5 = one[(one.index >= T - 4 * H) & (one.index < T + 4 * H)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < T + 120 * M)]
    fig, axes = plt.subplots(3, 1, figsize=(15, 14), dpi=90)
    fig.subplots_adjust(left=.03, right=.86, top=.88, bottom=.04, hspace=.22)
    p93.candles(axes[0], h1, None, lo, hi, 12, "%m/%d %H:%M")
    p93.candles(axes[1], f5, T.floor("5min"), lo, hi, 12, "%H:%M")
    p93.candles(axes[2], f1, T, lo, hi, 15, "%H:%M")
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
    for ax, title in zip(axes, (f"1時間足 {len(h1)}本({'入る' if entry_on else '触れた'}時刻より前に閉じた足まで)", "5分足 前4時間〜後4時間(点線 = 触れた足の手前)", "1分足 前60分〜後120分(点線 = 触れた分の手前)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    jst = T + 9 * H
    fig.text(.03, .968, f"{q['name']}  {q.side}   触れた時刻 {jst:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   帯へ入った深さ {r['depth_pips']} pips", fontsize=14)
    fig.text(.03, .946, "後の動きまで描いた絵(作る組)", fontsize=13, color="#a00000")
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
    path = DOC / f"{q['name']}.png"
    for n in (256, 128, 64, 32):
        buf.seek(0)
        Image.open(buf).convert("RGB").quantize(n).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break


def main():
    m1, _ = sc.load()  # 2022-02-11 より前は使わない
    assert m1.index.max() < sc.END
    one = sc.side_px(m1, "BUY")  # "BUY" = Bid の列(side_px は "BUY"/"SELL" を受け取る)
    assert float((one.Close - m1.BidClose).abs().max()) == 0.0
    scenes_bid(one)
    q, pool = pick()
    rows = [work(x, m1, one) for _, x in q.iterrows()]
    t = pd.DataFrame(rows).drop(columns="end_utc", errors="ignore")
    for c in ("minutes",):
        t[c] = t[c].astype("Int64")
    with open(sc.TAB / "dride96_entries.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. 24 scenes from the Bid rebuild of dride95 (dride95_scenes_bid.csv) make group. Turn entry: first 5m Bid candle in trade direction closing back outside the band within 120 min. No outcome columns.\n")
        t.to_csv(fh, index=False)
    print("pool", pool, "|", t.result.value_counts().to_dict(), "|", t.judge.value_counts().to_dict(), "| R median", float(t.R_pips.median()), "| min median", float(t.minutes.median()))
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(int(sys.argv[1]), min(int(sys.argv[2]), len(q))):
        draw(q.iloc[i], rows[i], one)
        print(q["name"].iat[i], rows[i]["result"], rows[i].get("judge", ""), rows[i].get("R_pips", ""), rows[i].get("ratio", ""))


if __name__ == "__main__":
    main()
