"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。所有者 M693(対策は 1 つずつ、同じ絵で前後を見る)。
dride108t の 24 回で、損切りの置き方だけを変えた「前」と「後」。入る時刻・向き・値段は同じ。合計・勝率は出さない。線の判定は scripts/picture_gate。
前:損切り 20 pips・利確 40 pips。
後(AI の仮):T より前の 5 分足の直近の押し安値(買い)・戻り高値(売り)の 1 pip 外。利確は損切り幅の 2 倍。
 押し安値 = Bid の安値が前 2 本・後ろ 2 本のどれより低い足(後ろ 2 本も T までに閉じている)。戻り高値は Bid の高値で逆。
 値段は、買いはその足の Bid の安値 − 1 pip、売りはその足の Ask の高値 + 1 pip(判定する側に合わせる)。入る値段より不利な側にある物のうち一番新しい物。
 一度割られた足も除かない(表の pivot_broken に ○)。
判定:T から時計 24 時間の 1 分足。買いは Bid、売りは Ask。同じ足は負け。
  python -B research_pdca/v9_maride/code/dride109_pics.py table
  python -B research_pdca/v9_maride/code/dride109_pics.py pics 1 6"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride108_pics as d  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

g, sc, H, M, p93, picture_gate = d.g, d.sc, d.H, d.M, d.p93, d.picture_gate
NAME, CSV = "dride108t_pick.csv", "dride109_before_after.csv"
DOC = sc.ROOT / "docs/research/v9_maride/dride109"
RED, BLUE, GRAY = "#d62020", "#1f5fbf", "#808080"


def pivot(m1, T, sg, entry):
    """-> (足の始まり, 損切りの値段, 後で割られたか)。T より前の足だけ。"""
    past = m1[(m1.index >= T - 20 * 24 * H) & (m1.index < T)]
    f = past.resample("5min").agg(dict(BidHigh="max", BidLow="min", AskHigh="max")).dropna()
    f = f[f.index + 5 * M <= T]
    v = f.BidLow.to_numpy() if sg > 0 else -f.BidHigh.to_numpy()
    for i in range(len(f) - 3, 1, -1):
        if not (v[i] < min(v[i - 2], v[i - 1], v[i + 1], v[i + 2])):
            continue
        stop = round(float(f.BidLow.iat[i]) - .01 if sg > 0 else float(f.AskHigh.iat[i]) + .01, 3)
        level = float(f.BidLow.iat[i] if sg > 0 else f.AskHigh.iat[i])
        if sg * (entry - level) > 1e-9:
            broken = bool((f.BidLow.iloc[i + 1:].min() <= stop) if sg > 0 else (f.AskHigh.iloc[i + 1:].max() >= stop))
            return f.index[i], stop, broken
    raise ValueError(f"押し安値が無い {T}")


def outcome(m1, T, sg, stop, two):
    w = m1[(m1.index >= T) & (m1.index < T + 24 * H)]
    hi, lo = (w.BidHigh, w.BidLow) if sg > 0 else (w.AskHigh, w.AskLow)
    hs = (lo <= stop + 1e-8) if sg > 0 else (hi >= stop - 1e-8)
    ht = (hi >= two - 1e-8) if sg > 0 else (lo <= two + 1e-8)
    any_ = hs | ht
    if not any_.any():
        return "届かず", None, None
    t = any_.idxmax()
    return ("負け", t, stop) if hs.loc[t] else ("勝ち", t, two)


def plan(r, m1):
    sg = 1 if r.side == "買い" else -1
    b_stop, b_two = round(r.entry - sg * .20, 3), round(r.entry + sg * .40, 3)
    at, a_stop, broken = pivot(m1, r.time_utc, sg, r.entry)
    width = round(100 * sg * (r.entry - a_stop), 1)
    a_two = round(r.entry + 2 * (r.entry - a_stop), 3)
    before = (b_stop, b_two, *outcome(m1, r.time_utc, sg, b_stop, b_two))
    after = (a_stop, a_two, *outcome(m1, r.time_utc, sg, a_stop, a_two))
    return dict(sg=sg, pivot=at, broken=broken, width=width, before=before, after=after)


def mins(r, at):
    return "" if at is None else int((at - r.time_utc) / M)


def table(p, m1):
    out = []
    for r in p.itertuples():
        x = plan(r, m1)
        out.append(dict(name=r.name, side=r.side, entry=r.entry, before_result=x["before"][2], before_min=mins(r, x["before"][3]),
                        after_stop=x["after"][0], after_stop_pips=x["width"], pivot_time_utc=x["pivot"], after_result=x["after"][2], after_min=mins(r, x["after"][3]),
                        pivot_broken="○" if x["broken"] else "×"))
    o = pd.DataFrame(out)
    o.to_csv(sc.TAB / CSV, index=False)
    # 前の形は alldata の s20 と合うはず
    t = pd.read_csv(sc.TAB / "alldata_5m.csv.gz", usecols=["time_utc", "side", "s20_result", "s20_min"], parse_dates=["time_utc"])
    t = t[t.time_utc.isin(p.time_utc)].set_index(["time_utc", "side"])
    word = dict(win="勝ち", loss="負け", none="届かず")
    bad = [r.name for r, v in zip(p.itertuples(), out) if word[t.loc[(r.time_utc, r.side)].s20_result] != v["before_result"]
           or (v["before_min"] != "" and int(t.loc[(r.time_utc, r.side)].s20_min) != v["before_min"])]
    print("rows", len(o), "| before vs alldata s20 mismatches", len(bad), bad)
    print("width", sorted(o.after_stop_pips), "| broken", list(o["name"][o.pivot_broken == "○"]))
    print("pivot older than 4h", [v["name"] for r, v in zip(p.itertuples(), out) if v["pivot_time_utc"] < r.time_utc - 4 * H])


def draw(r, m1, one):
    T = r.time_utc
    x = plan(r, m1)
    sg, color = x["sg"], RED if x["sg"] > 0 else BLUE
    low_name = "押し安値" if sg > 0 else "戻り高値"
    start = min(T - 4 * H, x["pivot"] - 30 * M)
    f5 = one[(one.index >= start) & (one.index < T + 24 * H)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < T + 240 * M)]
    fig, axes = plt.subplots(2, 1, figsize=(15, 11), dpi=90)
    fig.subplots_adjust(left=.03, right=.80, top=.855, bottom=.04, hspace=.18)
    p93.candles(axes[0], f5, T, r.price_bid, r.price_bid, 24, "%m/%d %H:%M")
    p93.candles(axes[1], f1, T, r.price_bid, r.price_bid, 30, "%H:%M")
    lines = [(r.entry, "black", "-", 1.2, f"入る({'Ask' if sg > 0 else 'Bid'}){r.entry:.3f}")]
    for tag, key, c, lw in (("前", "before", GRAY, 1.3), ("後", "after", color, 1.6)):
        stop, two = x[key][0], x[key][1]
        lines += [(stop, c, (0, (5, 3)), lw, f"{tag} 損切り {stop:.3f}"), (two, c, (0, (1, 3)), lw + .3, f"{tag} 利確 {two:.3f}")]
    for i, (ax, f, unit) in enumerate(zip(axes, (f5, f1), (5 * M, M))):
        ax.patches[0].remove()  # 帯は無い
        y0, y1 = ax.get_ylim()
        y0, y1 = min([y0] + [v[0] for v in lines]), max([y1] + [v[0] for v in lines])
        y0, y1 = y0 - (y1 - y0) * .04, y1 + (y1 - y0) * .04
        if i == 0:  # 印の札が時刻の字に重ならないように、札の側を空ける
            y0, y1 = (y0 - (y1 - y0) * .14, y1) if sg > 0 else (y0, y1 + (y1 - y0) * .14)
        ax.set_ylim(y0, y1)
        show = sorted(lines, key=lambda v: v[0])
        pos = []
        for v in show:
            pos.append(max((v[0] - y0) / (y1 - y0), (pos[-1] if pos else -1) + .055))
        top = .98
        for n in range(len(pos) - 1, -1, -1):
            pos[n] = min(pos[n], top)
            top = pos[n] - .055
        for (val, c, ls, lw, text), y in zip(show, pos):
            ax.axhline(val, color=c, ls=ls, lw=lw, zorder=2)
            ax.text(1.058, y, text, color=c, fontsize=10, va="center", transform=ax.transAxes)
        if i == 0:
            px = f.index.searchsorted(x["pivot"])
            py = float(f.Low.iat[px] if sg > 0 else f.High.iat[px])
            ax.annotate(low_name, (px, py), xytext=(0, -34 if sg > 0 else 30), textcoords="offset points", color=color, fontsize=10.5, ha="center", zorder=9,
                        bbox=dict(facecolor="#fff2b0", edgecolor=color), arrowprops=dict(arrowstyle="->", color=color, lw=1.8))
        for tag, key, c, off in (("前", "before", GRAY, 16), ("後", "after", color, -22)):
            _stop, _two, kind, at, price = x[key]
            if at is None or at > f.index[-1] + unit - M:
                continue
            px = f.index.searchsorted(at, side="right") - 1
            if kind == "勝ち":
                ax.plot(px, price, "o", ms=14, mfc="none", mec=c, mew=2.6, zorder=8)
            else:
                ax.plot(px, price, "x", ms=13, color=c, mew=3, zorder=8)
            ax.annotate(f"{tag} {'利確' if kind == '勝ち' else '損切り'}", (px, price), xytext=(10, off), textcoords="offset points", color=c, fontsize=10, zorder=10,
                        ha="right" if px > len(f) * .88 else "left", bbox=dict(facecolor="white", alpha=.85, edgecolor=c))
    axes[0].set_title(f"5分足 T の前{'4時間' if start == T - 4 * H else f'(押し安値・戻り高値が入る所から)'} + 後24時間(点線 = T)  日本時間・Bid", fontsize=11, loc="left")
    axes[1].set_title("1分足 T の前60分 + 後240分(点線 = T。240分より後の印は上の段だけ)  日本時間・Bid", fontsize=11, loc="left")
    J = T + 9 * H
    say = lambda key: x[key][2] + ("(24時間)" if x[key][3] is None else f" {mins(r, x[key][3])} 分")
    fig.text(.03, .975, f"{r.name} {r.side} | 前:{say('before')} | 後:損切り {x['width']} pips・{say('after')}", fontsize=15)
    fig.text(.03, .953, f"T = {J:%Y-%m-%d %H:%M}(日本時間・{'月火水木金土日'[J.weekday()]})  灰色 = 前(損切り 20・利確 40)、{'赤' if sg > 0 else '青'} = 後({low_name}の 1 pip 外・利確 2 倍)。"
             + ("" if sg > 0 else "売りは Ask で判定(足は Bid)。"), fontsize=11, color="#a00000")
    fig.text(.03, .931, f"後の形({r.side}):" + picture_gate.headline(sg, r.entry, x["after"][0], x["after"][1]), fontsize=11.5, color=color)
    if x["broken"]:
        fig.text(.03, .91, f"この{low_name}は、T より前に一度こえられている。", fontsize=11, color="#a00000", bbox=dict(facecolor="#fff2b0", edgecolor="#a00000"))
    buf = io.BytesIO()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    over = [t.get_text() for t in list(fig.texts) + [t for ax in axes for t in ax.texts] if t.get_window_extent(rend).x1 > fig.bbox.x1 - 2]
    assert not over, f"字が右にはみ出る: {r.name} {over}"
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
    m1, one, _hours = g.s104.b.data()
    assert m1.index.max() < sc.END
    p = pd.read_csv(sc.TAB / NAME, comment="#", parse_dates=["time_utc"])
    if sys.argv[1] == "table":
        table(p, m1)
        return
    DOC.mkdir(parents=True, exist_ok=True)
    for r in p.iloc[int(sys.argv[2]) - 1:int(sys.argv[3])].itertuples():
        (DOC / f"{r.name}.png").write_bytes(draw(r, m1, one))
    files = list(DOC.glob("T*.png"))
    print("pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
