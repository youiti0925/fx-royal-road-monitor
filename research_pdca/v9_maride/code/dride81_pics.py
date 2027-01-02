"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
2023-01-01〜2024-01-31 に入った回(dride72 の 77 と dride80 の 75 のうち)を、抜けた後まで描き、1 回ずつの値だけを key に書く。合計・勝率は出さない。
損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride81_pics.py [最初 最後]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride74_pics as p74  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE = p74.sc, p74.plt, p74.Image, p74.PURPLE
PIP, M, H = sc.PIP, sc.M, sc.H
DOC = sc.ROOT / "docs/research/v9_maride/dride81"
NOTE = """# experiment only / not traded / AI-assumed. One row per trade, no totals. Entries 2023-01-01..2024-01-31 (dride72 77 -> a_ of dride79_result; dride80 -> dride80_result). BUY Bid, SELL Ask. "+" = entry direction.
# mfe_pips / mfe_minutes: furthest favourable move until a ended (stop bar not counted; a target exit = the target). back_in_box_minutes: first 5m close back over the line, up to the a exit. opp_side_minutes: first 5m close beyond the other box edge within 72 clock hours.
# after_stop_24h_*: a=stop only, 1m bars after the exit bar for 24 clock hours, both measured from the stop price: against = further against the entry, back = toward the entry direction. Blank = none / not applicable."""


def rows():
    d = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    k = pd.read_csv(sc.TAB / "dride77_key.csv", comment="#", parse_dates=["in_utc"])
    a = pd.read_csv(sc.TAB / "dride79_result.csv", comment="#", parse_dates=["in_utc"])
    t = d.merge(k, on=["side", "in_utc"], validate="one_to_one").merge(a[["side", "in_utc", "a_reason", "a_pips", "a_minutes"]], on=["side", "in_utc"], validate="one_to_one")
    v = pd.read_csv(sc.TAB / "dride80_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    b = pd.read_csv(sc.TAB / "dride80_result.csv", comment="#", parse_dates=["in_utc"])
    v = v.merge(b[["name", "side", "in_utc", "a_reason", "a_pips", "a_minutes"]], on=["name", "side", "in_utc"], validate="one_to_one")
    assert len(t) == 77 and len(v) == 75
    cols = ["name", "side", "signal_utc", "in_utc", "in_price", "stop", "t2", "R_pips", "line", "box_top", "box_bot", "a_reason", "a_pips", "a_minutes"]
    x = pd.concat([t[cols], v[cols]])
    x = x[(x.in_utc >= "2023-01-01") & (x.in_utc < "2024-02-01")].sort_values(["in_utc", "side", "name"]).reset_index(drop=True)
    x.insert(0, "no", [f"W{i + 1:02d}" for i in range(len(x))])
    x["a_pips"] = x.a_pips.astype(float)
    x["a_minutes"] = x.a_minutes.astype(int)
    return x


def measure(q, px, f5):
    sg = 1 if q.side == "BUY" else -1
    t, price = q.in_utc, q.in_price
    out = t + q.a_minutes * M
    w = px.iloc[px.index.searchsorted(t):px.index.searchsorted(out)]
    fav = sg * ((w.High if sg > 0 else w.Low).to_numpy() - price) / PIP
    if q.a_reason == "stop":
        fav = fav[:-1]
    elif q.a_reason == "target":
        fav = np.minimum(fav, sg * (q.t2 - price) / PIP)
    best = float(fav.max()) if len(fav) else 0.0
    mfe = round(max(best, 0.0), 1) + 0.0
    mfe_min = int((w.index[int(np.argmax(fav))] + M - t) / M) if best > 0 else ""

    def first(f, level):
        hit = np.flatnonzero(sg * (f.Close.to_numpy() - level) < -sc.EPS)
        return int((f.index[hit[0]] + sc.FIVE - t) / M) if len(hit) else ""

    after = f5.iloc[f5.index.searchsorted(t):]
    back = first(after[after.index + sc.FIVE <= out], q.line)
    opp = first(after[after.index + sc.FIVE <= t + 72 * H], q.box_bot if sg > 0 else q.box_top)
    against = ret = ""
    if q.a_reason == "stop":
        z = px.iloc[px.index.searchsorted(out):px.index.searchsorted(out + 24 * H)]
        if len(z):
            lo, hi = (z.Low, z.High) if sg > 0 else (z.High, z.Low)  # 逆側の端, 入る側の端
            against = round(max(float((sg * (q.stop - lo)).max() / PIP), 0.0), 1) + 0.0
            ret = round(max(float((sg * (hi - q.stop)).max() / PIP), 0.0), 1) + 0.0
    return dict(mfe_pips=mfe, mfe_minutes=mfe_min, back_in_box_minutes=back, opp_side_minutes=opp,
                after_stop_24h_against_pips=against, after_stop_24h_back_pips=ret)


def draw(q, px, f1all, f5, h1, sma):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, price = q.in_utc, q.in_price
    exit_bar = t + q.a_minutes * M - M
    levels = [(price, "black", "-", 1.1, f"{picture_gate.entry_label(sg, price, q.stop, q.t2)} {price:.3f}"),
              (q.stop, "#d00000", ":", 1.8, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}"),
              (q.line, PURPLE, "-", 1.5, f"線 {q.line:.3f}")]
    x_level = {"stop": q.stop, "target": q.t2}.get(q.a_reason, price + sg * q.a_pips * PIP)
    fig = plt.figure(figsize=(15, 14), dpi=90)
    mk = "^" if sg > 0 else "v"
    spec = ((h1, H, 72, 72, f"60分足 {s} 入る前72本+後72本(約3日ずつ)。黄色 = 箱、青緑 = 日足の20本平均、×= aが終わった所"),
            (f5, sc.FIVE, 36, 108, f"5分足 {s} 入る前3時間+後9時間"),
            (f1all, M, 30, 90, f"1分足 {s} 入る前30分+後90分"))
    for i, ((f, step_, nb, na, title), pos) in enumerate(zip(spec, ([.06, .655, .80, .235], [.06, .355, .80, .25], [.06, .045, .80, .26]))):
        j = f.index.searchsorted(t - M, side="right") - 1  # 入る直前の 1 分を含む足
        g = f.iloc[max(j - nb + 1, 0):j + 1 + na]
        ax = fig.add_axes(pos)
        p74.panel(ax, g, levels)
        at = lambda when: g.index.searchsorted(when, side="right") - 1
        notes = []
        if i == 0:
            v = sma.reindex(g.index).to_numpy()
            lo, hi = ax.get_ylim()
            span = hi - lo
            if v.min() > lo - span * .6 and v.max() < hi + span * .6:
                ax.set_ylim(min(lo, v.min() - span * .05), max(hi, v.max() + span * .05))
                lo, hi = ax.get_ylim()
                last = -1
                for txt, lv in zip(sorted(ax.texts, key=lambda a: a.get_position()[1]), sorted(levels, key=lambda z: z[0])):
                    last = max(min((lv[0] - lo) / (hi - lo), .95), last + .075)
                    txt.set_position((1.004, last))
            else:
                notes.append(f"日足の平均は図の外(入る時 {sma.loc[g.index[at(t - M)]]:.3f})")
            keep = ax.get_ylim()
            ax.plot(np.arange(len(g)), v, color="#008b8b", lw=1.6, zorder=2.5)
            ax.set_ylim(keep)
            before = g.index[g.index < q.signal_utc - H]
            box = h1[h1.index < q.signal_utc - H]
            n = next(n for n in (4, 6, 8, 12) if abs(box.High.iloc[-n:].max() - q.box_top) < 1e-4 and abs(box.Low.iloc[-n:].min() - q.box_bot) < 1e-4)
            ax.fill_between([len(before) - n - .5, len(before) - .5], q.box_bot, q.box_top, color="#ffd000", alpha=.35, zorder=1)
        else:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.2, zorder=1)
        ax.plot(at(t - M), price, marker=mk, ms=11, color="black", ls="", zorder=8)
        ax.axvline(at(t - M) + .5, color="#888888", lw=.8, ls="--", zorder=1.5)
        if len(g) and exit_bar < g.index[-1] + step_:
            ax.plot(at(exit_bar), x_level, marker="x", ms=12, mew=3, color="#0050ff", ls="", zorder=11)
        else:
            notes.append("aの終わりは右の図の外")
        if len(g) - 1 - at(t - M) < na:
            notes.append("データの終わりで切れている")
        ax.set_title(title + ("  ※" + "・".join(notes) if notes else ""), fontsize=11, loc="left")
        step = max(len(g) // 10, 1)
        ax.set_xticks(range(0, len(g), step), [f"{x:%m/%d %H:%M}" for x in g.index[::step]], fontsize=8)
    _, risk, gain, _ = picture_gate.check(sg, price, q.stop, q.t2)
    past = sg * (price - q.line) / PIP
    fig.text(.06, .972, f"{q.no}({q['name']})  {'買い' if sg > 0 else '売り'}   入る {price:.3f}({t:%Y-%m-%d %H:%M} UTC)   損切り {risk} pips / 利確 {gain} pips", fontsize=15)
    word = {"target": "勝ち(利確)", "stop": "負け(損切り)", "time": "時間切れ"}[q.a_reason]
    fig.text(.06, .945, f"a の結果: {word} {q.a_pips:+.1f} pips、{q.a_minutes} 分後   入った値段は線から {past:+.1f} pips", fontsize=13)
    fig.text(.06, .922, picture_gate.headline(sg, price, q.stop, q.t2), fontsize=11)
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
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    bars = {}
    for side in ("BUY", "SELL"):
        px = sc.side_px(m1, side)
        f5 = px.resample("5min").agg(sc.AGG).dropna()
        h1 = px.resample("60min").agg(sc.AGG).dropna()
        long = pd.concat([sc.side_px(old, side), px])
        day = long.Close.groupby(sc.ny_day(long.index)).last()
        day = day[day.index.dayofweek < 5]
        dsma = day.rolling(20).mean()
        sma = pd.Series(dsma.to_numpy()[dsma.index.searchsorted(sc.ny_day(h1.index)) - 1], index=h1.index)
        bars[side] = (px, f5, h1, sma)
    key = []
    for q in x.to_dict("records"):
        s = pd.Series(q)
        px, f5, h1, _ = bars[s.side]
        sg = 1 if s.side == "BUY" else -1
        key.append(dict(no=s.no, name=s["name"], side=s.side, in_utc=s.in_utc, R_pips=s.R_pips, past_line_pips=round(sg * (s.in_price - s.line) / PIP, 1) + 0.0,
                        a_reason=s.a_reason, a_pips=s.a_pips, a_minutes=s.a_minutes, **measure(s, px, f5)))
    with open(sc.TAB / "dride81_key.csv", "w", encoding="utf-8") as fh:
        fh.write(NOTE + "\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    a, z = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(x))
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a, min(z, len(x))):
        q = x.iloc[i]
        px, f5, h1, sma = bars[q.side]
        draw(q, px, px, f5, h1, sma)
    print("rows", len(x), "| from 77:", int(x["name"].str.startswith("T").sum()), "from dride80:", int(x["name"].str.startswith("V").sum()),
          "| pictures", len(list(DOC.glob("W*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("W*.png")) // 1000)


if __name__ == "__main__":
    main()
