"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride77 の残り 53 場面を T25 から同じ形で描き(入った 15 分後まで。結果は描かない・読まない)、key に足す。特徴の表 dride77_features.csv(勝ち負けなし)も作る。
損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride77_pics_rest.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride77_pics as p77  # noqa: E402
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE, p74, DOC = p77.sc, p77.plt, p77.Image, p77.PURPLE, p77.p74, p77.DOC
PIP = sc.PIP


def free_y(ax, levels):
    """横の線に重ならない高さ(軸の割合)を上から探す。"""
    lo, hi = ax.get_ylim()
    used = [(v[0] - lo) / (hi - lo) for v in levels]
    return next(y for y in np.arange(.96, .05, -.01) if all(abs(y - u) > .035 for u in used))


def draw(q, main):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t = q.in_utc
    end = t + 15 * sc.M
    past = main.iloc[:main.index.searchsorted(end)]
    assert past.index.max() < end
    one = sc.side_px(past, q.side)
    h1 = one.iloc[:one.index.searchsorted(t)].resample("60min").agg(sc.AGG).dropna()
    h1["sma"] = h1.Close.rolling(20).mean()
    h1 = h1.iloc[-120:]
    f5 = one.resample("5min").agg(sc.AGG).dropna()
    f5 = f5.iloc[max(f5.index.searchsorted(t) - 60, 0):]
    f1 = one.iloc[one.index.searchsorted(t - 30 * sc.M):]
    levels = [(q.in_price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, q.in_price, q.stop, q.t2)} {q.in_price:.3f}"),
              (q.stop, "#d00000", "--", 1.2, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}"),
              (q.line, PURPLE, "-", 1.5, f"線 {q.line:.3f}")]
    spec = ((h1, f"60分足 {s} 120本(入る前まで)。黄色 = 抜けた6本の箱、紫 = 線、青緑 = 20本平均"),
            (f5, f"5分足 {s}。元の入る60本前から、入った15分後まで。黄色 = 箱、三角 = 入る所、点線 = 5分後と15分後(丸 = その時の値段)"),
            (f1, f"1分足 {s}。入る30分前から、入った15分後まで"))
    boxes = ([.06, .665, .80, .23], [.06, .36, .80, .25], [.06, .045, .80, .265])
    fig = plt.figure(figsize=(15, 14), dpi=90)
    mk = "^" if sg > 0 else "v"
    for i, ((f, title), pos) in enumerate(zip(spec, boxes)):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        if i == 0:
            lim = ax.get_ylim()
            ax.plot(np.arange(len(f)), f.sma.to_numpy(), color="#008b8b", lw=1.4, zorder=2.5)
            ax.set_ylim(lim)
            idx = np.flatnonzero(f.index < q.signal_utc - sc.H)[-6:]
            assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
            ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
            ax.plot(len(f) - 1, q.in_price, marker=mk, ms=10, color="black", ls="", zorder=8)
        else:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
            ax.plot(f.index.searchsorted(t) - 1, q.in_price, marker=mk, ms=11, color="black", ls="", zorder=8)
            y = free_y(ax, levels)
            for n, price, color in ((5, q.px5, "#e07800"), (15, q.px15, "#00699c")):
                j = f.index.searchsorted(t + n * sc.M - sc.M, side="right") - 1
                ax.axvline(j, color=color, lw=1, ls=":", zorder=2)
                ax.plot(j, price, marker="o", ms=10, mfc="none", mec=color, mew=2, ls="", zorder=9)
                ax.annotate(f"{n}分後", (j, y), xycoords=("data", "axes fraction"), xytext=(-4 if n == 5 else 4, 0), textcoords="offset points",
                            ha="right" if n == 5 else "left", va="center", fontsize=10, color=color, zorder=9)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    ok, risk, gain, rr = picture_gate.check(sg, q.in_price, q.stop, q.t2)
    fig.text(.06, .972, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {q.in_price:.3f}   損切り {risk} pips / 利確 {gain} pips / "
             f"5分後 {q.prog5_pips:+.1f} pips / 15分後 {q.prog15_pips:+.1f} pips", fontsize=15)
    fig.text(.06, .948, f"元の入り方: {picture_gate.headline(sg, q.in_price, q.stop, q.t2)}", fontsize=12)
    where = "箱の中" if q.line_out < 0 else "箱の外"
    fig.text(.06, .925, f"記録: 入った所は{where}(線から {abs(q.line_out):.1f} pips)・入る5分足の実体 {q.body5_pips:.1f} pips・入る前60分の幅 {q.range60_pips:.1f} pips", fontsize=12)
    path = DOC / f"{q['name']}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    d = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    a = pd.read_csv(sc.TAB / "dride76_after.csv", comment="#", parse_dates=["in_utc"])
    d = d.merge(a[["side", "in_utc", "body5_pips", "range60_pips"]], on=["side", "in_utc"]).sort_values(["in_utc", "side"]).reset_index(drop=True)
    assert len(d) == 77
    d["line_out"] = [round((1 if s == "BUY" else -1) * (p - ln) / PIP, 1) + 0.0 for s, p, ln in zip(d.side, d.in_price, d.line)]
    m1, _ = sc.load()
    one = {s: sc.side_px(m1, s) for s in ("BUY", "SELL")}
    f5 = {s: one[s].resample("5min").agg(sc.AGG).dropna() for s in one}
    feats = []
    for q in d.to_dict("records"):
        s, t = q["side"], q["in_utc"]
        sg = 1 if s == "BUY" else -1
        e = f5[s].loc[t - sc.FIVE]
        w = one[s].iloc[one[s].index.searchsorted(t):one[s].index.searchsorted(t + 15 * sc.M)]
        assert len(w) == 15
        feats.append(dict(side=s, in_utc=t, in_box=int(q["line_out"] < 0), line_to_entry_pips=q["line_out"], stop_pips=q["R_pips"], body5_pips=q["body5_pips"],
                          range5_pips=round((e.High - e.Low) / PIP, 1), range15_after_pips=round((w.High.max() - w.Low.min()) / PIP, 1),
                          better_bars15=int((sg * (w.Close - q["in_price"]) > sc.EPS).sum()), prog5_pips=q["prog5_pips"], prog15_pips=q["prog15_pips"]))
    with open(sc.TAB / "dride77_features.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. No outcome columns. line_to_entry + = outside the box (in_price incl. spread vs line). range5 = entry 5m bar high-low. "
                 "range15_after = 1m high-low of the 15 min after in_utc. better_bars15 = 1m closes (BUY Bid / SELL Ask) strictly better than in_price.\n")
        pd.DataFrame(feats).to_csv(fh, index=False)
    key = pd.read_csv(sc.TAB / "dride77_key.csv", comment="#", parse_dates=["in_utc"])
    seen = set(zip(key.side, key.in_utc))
    p = d[[(x, y) not in seen for x, y in zip(d.side, d.in_utc)]].reset_index(drop=True)
    assert len(key) == 24 and len(p) == 53
    p.insert(0, "name", [f"T{25 + i:02d}" for i in range(len(p))])
    for i in range(len(p)):
        draw(p.iloc[i], m1)
    with open(sc.TAB / "dride77_key.csv", "a", encoding="utf-8") as fh:
        p[["name", "side", "in_utc"]].to_csv(fh, index=False, header=False)
    print("added", len(p), "| key rows", len(pd.read_csv(sc.TAB / "dride77_key.csv", comment="#")), "| feature rows", len(feats),
          "| pictures", len(list(DOC.glob("T*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("T*.png")) // 1000)
    print("in box", p.name[p.line_out < 0].tolist(), "| stop<5", p.name[p.R_pips < 5].tolist(), "| stop>40", p.name[p.R_pips > 40].tolist())


if __name__ == "__main__":
    main()
