"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride95_scenes_bid の作る組から 6 場面。入り方と損切りの 3 つの形(A 今まで通り / B 入り直し / C 損切りを帯の向こう側)を 1 枚に並べる。
入るのを止める条件は足さない。勝ち負け・結果の pips は計算も記録もしない。
  python -B research_pdca/v9_maride/code/dride98_pics.py"""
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
import dride97_pics as p97  # noqa: E402

sys.path.insert(0, str(sc.ROOT / "scripts"))
import picture_gate  # noqa: E402

DOC = sc.ROOT / "docs/research/v9_maride/dride98"
BLUE, ORANGE, RED = "#1f5fbf", "#e08000", "#d40000"
LOOSE = (0, (1, 4))


def pick():
    seen, b = p97.seen_times()  # dride95 V と dride96 U
    for name, col in (("dride93_scenes.csv", "time_utc"), ("dride94_scenes.csv", "touch_utc"), ("dride97_entries.csv", "touch_utc")):
        d = pd.read_csv(sc.TAB / name, comment="#")
        if name != "dride97_entries.csv":
            d = d[d["name"].isin([f"{'Z' if '93' in name else 'W'}{i:03d}" for i in range(1, 7)])]
        assert len(d) == (24 if name == "dride97_entries.csv" else 6), (name, len(d))
        seen = list(seen) + list(pd.to_datetime(d[col]))
    base = b[(b.group == "作る組") & b.after_gap.isna()]
    bad = base.touch_utc.apply(lambda t: any(abs(t - s) <= 8 * sc.H or t < s <= t + 7 * 24 * sc.H for s in seen))
    pool = base[~bad].sort_values(["touch_utc", "wave"])
    q = pool.iloc[np.round(np.linspace(0, len(pool) - 1, 6)).astype(int)].reset_index(drop=True)
    q["name"] = [f"R{i + 1:03d}" for i in range(6)]
    return q, len(base), len(base) - len(pool), len(pool)


def pick_more(first):
    """最初の 6 と同じ除外に、R001〜R006 の前後 8 時間・後 7 日を足して、時刻順に等間隔で 24。"""
    seen, b = p97.seen_times()
    for name, col in (("dride93_scenes.csv", "time_utc"), ("dride94_scenes.csv", "touch_utc"), ("dride97_entries.csv", "touch_utc")):
        d = pd.read_csv(sc.TAB / name, comment="#")
        if name != "dride97_entries.csv":
            d = d[d["name"].isin([f"{'Z' if '93' in name else 'W'}{i:03d}" for i in range(1, 7)])]
        seen = list(seen) + list(pd.to_datetime(d[col]))
    seen = list(seen) + list(first.touch_utc)
    base = b[(b.group == "作る組") & b.after_gap.isna()]
    pool = base[~base.touch_utc.apply(lambda t: any(abs(t - s) <= 8 * sc.H or t < s <= t + 7 * 24 * sc.H for s in seen))].sort_values(["touch_utc", "wave"])
    q = pool.iloc[np.round(np.linspace(0, len(pool) - 1, 24)).astype(int)].reset_index(drop=True)
    q["name"] = [f"R{i + 7:03d}" for i in range(24)]
    return q, len(base), len(pool)


def peak_of(q, one, E, entry, sg):
    """dride96 と同じ山谷(入る時刻より前の 1時間足 96 本。左 5 本より高く、まだ越えられていない。離れた一番遠い所まで)。"""
    far = q.band_hi + q.far_pips / 100 if sg > 0 else q.band_lo - q.far_pips / 100
    h1 = one[(one.index >= E - 40 * 24 * sc.H) & (one.index < E)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + sc.H <= E].iloc[-96:]
    v = sg * (h1.High if sg > 0 else h1.Low).to_numpy()
    tail = one[(one.index >= h1.index[-1] + sc.H) & (one.index < E)]
    tail = sg * (tail.High if sg > 0 else tail.Low).to_numpy()
    out = [v[i] for i in range(p96.WING, len(v))
           if v[i] > v[i - p96.WING:i].max() and max(v[i + 1:].max() if i + 1 < len(v) else -np.inf, tail.max() if len(tail) else -np.inf) <= v[i] + sc.EPS
           and sg * entry < v[i] <= sg * far + 5e-4]
    return round(float(sg * min(out)), 3) if out else np.nan


def plan(q, one, E, entry, stop, sg):
    risk = round(100 * sg * (entry - stop), 1)
    peak = peak_of(q, one, E, entry, sg)
    out = dict(entry_utc=E, entry=round(float(entry), 3), stop=round(float(stop), 3), R_pips=risk, two_r=round(float(entry + sg * 2 * risk / 100), 3), peak=peak, ratio=np.nan, judge="目標なし")
    if not pd.isna(peak):
        ok, _, _, rr = picture_gate.check(sg, entry, stop, peak)
        out.update(ratio=round(rr, 2), judge="2倍以上" if ok else "見送り")
    return out


def reentries(q, m1, one, first, sg):
    """形B: 損切りに届いた後、端の外で閉じた 5分足の終わりで入り直す(3回目まで、触れてから240分まで、向こうの端の外で閉じたら終わり)。"""
    T, lo, hi, M = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.M
    f = one[(one.index >= T.floor("5min")) & (one.index < T + 240 * M)].resample("5min").agg(sc.AGG).dropna()
    f = f[f.index + 5 * M <= T + 240 * M]
    got, now, why = [], first, ""
    while len(got) < 2:
        after = m1[(m1.index >= now["entry_utc"]) & (m1.index < T + 240 * M)]
        hit = after[after.BidLow <= now["stop"] + sc.EPS] if sg > 0 else after[after.AskHigh >= now["stop"] - sc.EPS]
        if hit.empty:
            why = "直前の入りの損切りに、触れてから240分以内に届いていない"
            break
        h, nxt = hit.index[0], None
        for b in f[f.index + 5 * M > now["entry_utc"]].itertuples():
            if (b.Close < lo - sc.EPS) if sg > 0 else (b.Close > hi + sc.EPS):
                why = f"{b.Index + 9 * sc.H:%H:%M} の5分足が帯の向こうの端の外で閉じた(終値 {b.Close:.3f})"
                break
            E = b.Index + 5 * M
            if E > h and sg * (b.Close - b.Open) > 0 and ((b.Close > hi + sc.EPS) if sg > 0 else (b.Close < lo - sc.EPS)):
                span = m1[(m1.index >= T.floor("5min")) & (m1.index < E)]
                entry = float(span.AskClose.iat[-1]) if sg > 0 else float(b.Close)
                stop = float(span.BidLow.min()) - .01 if sg > 0 else float(span.AskHigh.max()) + .01
                nxt = plan(q, one, E, entry, stop, sg)
                break
        if nxt is None:
            why = why or "損切りに届いた後、触れてから240分以内に端の外で閉じる足が出ない"
            break
        got.append(nxt)
        now = nxt
    return got, why


def work(q, m1, one):
    sg = 1 if q.side == "買い" else -1
    r = p96.work(q, m1, one)
    r.setdefault("end_utc", q.touch_utc + 120 * sc.M)
    a = c = None
    again, why = [], ""
    if r["result"] == "入る":
        a = plan(q, one, r["entry_utc"], r["entry"], r["stop"], sg)
        assert (pd.isna(a["peak"]) and pd.isna(r["peak"])) or a["peak"] == r["peak"]
        c = plan(q, one, r["entry_utc"], r["entry"], q.band_lo - .01 if sg > 0 else q.band_hi + .01, sg)
        again, why = reentries(q, m1, one, a, sg)
    r["why"] = why
    return r, a, again, c


def draw(q, r, a, again, c, one):
    T, lo, hi, H, M = q.touch_utc, float(q.band_lo), float(q.band_hi), sc.H, sc.M
    sg = 1 if q.side == "買い" else -1
    E = a["entry_utc"] if a else T
    h1 = one[(one.index >= E - 40 * 24 * H) & (one.index < E)].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= E].iloc[-96:]
    f5 = one[(one.index >= T - 4 * H) & (one.index < T + 4 * H)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < T + 240 * M)]
    fig, axes = plt.subplots(3, 1, figsize=(15, 15), dpi=90)
    fig.subplots_adjust(left=.03, right=.86, top=.845, bottom=.035, hspace=.2)
    p93.candles(axes[0], h1, None, lo, hi, 12, "%m/%d %H:%M")
    p93.candles(axes[1], f5, T.floor("5min"), lo, hi, 12, "%H:%M")
    p93.candles(axes[2], f1, T, lo, hi, 30, "%H:%M")
    lines, peak_line = [], []
    if a:
        lines = [(a["entry"], "black", "-", 1.1, f"A {picture_gate.entry_label(sg, a['entry'], a['stop'], a['peak']) if not pd.isna(a['peak']) else '入る'} {a['entry']:.3f}"),
                 (a["stop"], RED, "-", 1.3, f"A 損切り {a['stop']:.3f}"), (a["two_r"], RED, LOOSE, 1.3, f"A 2倍 {a['two_r']:.3f}"),
                 (c["stop"], ORANGE, ":", 1.8, f"C 損切り {c['stop']:.3f}"), (c["two_r"], ORANGE, LOOSE, 1.6, f"C 2倍 {c['two_r']:.3f}")]
        for i, b in enumerate(again, 2):
            lines += [(b["stop"], BLUE, ":", 1.6, f"B{i} 損切り {b['stop']:.3f}"), (b["two_r"], BLUE, LOOSE, 1.3, f"B{i} 2倍 {b['two_r']:.3f}")]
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
            ax.text(1.042, y, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
        if i and a:
            unit = 5 * M if i == 1 else M
            for n, (p, color) in enumerate([(a, "black")] + [(b, BLUE) for b in again], 1):
                k = f.index.searchsorted((p["entry_utc"] - unit).floor(step))
                ax.plot(k, p["entry"], "^" if sg > 0 else "v", color=color, ms=11, zorder=6)
                if n > 1:
                    ax.annotate(str(n), (k, p["entry"]), xytext=(0, -18 if sg > 0 else 12), textcoords="offset points", ha="center", color=color, fontsize=13, zorder=7)
    for ax, title in zip(axes, (f"1時間足 {len(h1)}本({'形A が入る' if a else '触れた'}時刻より前に閉じた足まで)", "5分足 前4時間〜後4時間(点線 = 触れた足の手前)", "1分足 触れる60分前〜後4時間(点線 = 触れた分の手前)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    fig.text(.03, .978, f"{q['name']}  {q.side}   触れた時刻 {T + 9 * H:%Y-%m-%d %H:%M}(日本時間)   帯 {lo:.3f} 〜 {hi:.3f}(黄色)   帯の幅 {q.width_pips} pips   触れた深さ {r['depth_pips']} pips", fontsize=13)
    fig.text(.03, .958, "後の動きまで描いた絵(作る組)", fontsize=13, color="#a00000")

    def row(label, p):
        if pd.isna(p["peak"]):
            return f"{label}:{p['entry_utc'] + 9 * H:%H:%M} に入る  損切り幅 {p['R_pips']} pips  山谷まで:目標なし"
        return f"{label}:{p['entry_utc'] + 9 * H:%H:%M} に入る  損切り幅 {p['R_pips']} pips  {picture_gate.headline(sg, p['entry'], p['stop'], p['peak'])}"

    text = []
    if a:
        text = [("形A(黒▲▼・赤)" , a, "black")] + [(f"形B {i}回目(青)", b, BLUE) for i, b in enumerate(again, 2)] + [("形C(入る所はAと同じ・橙)", c, "#a85c00")]
        for n, (label, p, color) in enumerate(text):
            fig.text(.03, .936 - .019 * n, row(label, p), fontsize=12, color=color)
        if len(again) < 2:
            fig.text(.03, .936 - .019 * len(text), f"入り直し{'' if not again else ' 3回目'}:無し({r['why']})", fontsize=12, color=BLUE)
    else:
        word = "抜けた・入らない" if r["result"] == "抜けた" else "合図なし・入らない(触れてから120分)"
        fig.text(.03, .925, word, fontsize=18, color=RED)
    buf = io.BytesIO()
    fig.savefig(buf)
    plt.close(fig)
    path = DOC / f"{q['name']}.png"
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
    first, n_base, n_bad, n_pool = pick()
    more, _, n_pool2 = pick_more(first)
    q = pd.concat([first, more], ignore_index=True)
    DOC.mkdir(parents=True, exist_ok=True)
    out, ok, n = [], 0, 0
    for _, x in q.iterrows():
        r, a, again, c = work(x, m1, one)
        # 後の足の確かめ: それぞれの入る時刻より後を消しても同じ値か
        for k, p in enumerate(([a] if a else []) + again):
            cut_m1, cut_one = m1[m1.index < p["entry_utc"]], one[one.index < p["entry_utc"]]
            r2, a2, again2, _c = work(x, cut_m1, cut_one)
            n += 1
            ok += repr(sorted(([a2] + again2)[k].items())) == repr(sorted(p.items()))
        row = dict(name=x["name"], wave=x.wave, side=x.side, touch_utc=x.touch_utc, A_result=r["result"], depth_pips=r["depth_pips"], width_pips=x.width_pips, band_lo=x.band_lo, band_hi=x.band_hi)
        for key, p in (("A", a), ("B2", again[0] if again else None), ("B3", again[1] if len(again) > 1 else None), ("C", c)):
            for f in ("entry_utc", "entry", "stop", "R_pips", "two_r", "peak", "ratio", "judge"):
                row[f"{key}_{f}"] = "" if p is None else p[f]
        row.update(p97.extra(x, r, one))
        row["B_none_why"] = r["why"] if len(again) < 2 else ""
        out.append(row)
        draw(x, r, a, again, c, one)
    with open(sc.TAB / "dride98_entries.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. 30 make-group scenes (Bid; R001-R006 first, R007-R030 added). A = turn entry; B2/B3 = re-entry after the previous stop level was reached; C = A entry with stop beyond far band edge. No win/loss or pips columns.\n")
        pd.DataFrame(out).to_csv(fh, index=False)
    t = pd.DataFrame(out)
    w = q.width_pips
    print("make group no gap", n_base, "| removed (first)", n_bad, "left", n_pool, "| left for 24", n_pool2, "| cut test", ok, "/", n,
          "| pictures", len(list(DOC.glob("R*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("R*.png")) // 1000)
    has = t.B2_entry_utc.astype(str) != ""
    print("B shown", int(has.sum()), "| R001-6", int(has[:6].sum()), "R007-30", int(has[6:].sum()), "| A entries", int((t.A_result == "入る").sum()))
    print("width <10", int((w < 10).sum()), "10-20", int(((w >= 10) & (w < 20)).sum()), ">=20", int((w >= 20).sum()),
          "| 24 only:", int((more.width_pips < 10).sum()), int(((more.width_pips >= 10) & (more.width_pips < 20)).sum()), int((more.width_pips >= 20).sum()))


if __name__ == "__main__":
    main()
