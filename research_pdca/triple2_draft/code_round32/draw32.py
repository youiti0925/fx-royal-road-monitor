"""round32 の絵とページ。1場面 = 3段の絵1枚。どの絵も判断の足まで(1分足と突き合わせて確かめる)。成績は計算しない。
python draw32.py draw | verify | page
"""
import base64
import io
import sys
sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

import s32 as Z

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
PNG = Z.OUT / "pictures"
RED, GREEN, BLUE, PURPLE, BAND = "#d40000", "#0a8a2a", "#1457c8", "#7b1fa2", "#ffcc33"
NAME = {"M5": "5分足", "M15": "15分足", "M30": "30分足", "H1": "1時間足"}
FORM = {"C3": "安値が上がって戻りの山を越えた", "C2": "小さい山を越えた"}
FORM_S = {"C3": "高値が下がって戻りの谷を割った", "C2": "小さい谷を割った"}


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


def words(r):
    if r.form == "SH":
        n = Z.S.NAMES[r.shape_kind]
        if r.side == "short":
            n = n.replace("上が平らな三角", "下が平らな三角")
        return n + "を抜けた"
    return (FORM if r.side == "long" else FORM_S)[r.form]


def view(bars, entry_tf, tf, t):
    """判断の足 t が閉じた時までの tf の足(できかけの足は入る足から作る)。"""
    base = bars[entry_tf]
    close = base.end.values[t]
    if tf == entry_tf:
        return base.iloc[max(0, t - 1500):t + 1][["t", "o", "h", "l", "c"]].reset_index(drop=True), max(0, t - 1500)
    n = int(np.searchsorted(bars[tf].end.values, close, side="right"))
    first = max(0, n - 2000)
    d = bars[tf].iloc[first:n][["t", "o", "h", "l", "c"]]
    s = int(np.searchsorted(base.t.values, bars[tf].end.values[n - 1]))
    part = base.iloc[s:t + 1]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(), l=part.l.min(),
                                             c=part.c.iloc[-1])])])
    return d.reset_index(drop=True), first


def no_future(bars, d, T):
    """描く足の高値・安値・終値が、判断の時より前の1分足だけから作った値と全部同じか。"""
    m = bars["M1"]
    mt = m.t.values
    stop = int(np.searchsorted(mt, np.datetime64(pd.Timestamp(T))))
    a = np.searchsorted(mt[:stop], d.t.values)
    assert (d.t.values < np.datetime64(pd.Timestamp(T))).all() and (np.diff(a) > 0).all() and a[-1] < stop
    assert np.allclose(np.maximum.reduceat(m.h.values[:stop], a), d.h.values)
    assert np.allclose(np.minimum.reduceat(m.l.values[:stop], a), d.l.values)
    assert abs(m.c.values[stop - 1] - d.c.values[-1]) < 1e-9
    return pd.Timestamp(mt[stop - 1])


def candles(ax, d):
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    ax.vlines(x, d.l.values, d.h.values, color="#888888", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values, width=0.72,
           color=np.where(up, "#ffffff", "#8a8a8a"), edgecolor="#777777", lw=0.5, zorder=2)


def decorate(ax, d, title, fmt):
    ax.set_title(title, fontsize=16)
    ax.set_yticks([])
    pos = [int((len(d) - 1) * f) for f in (0.08, 0.5, 0.92)]
    ax.set_xticks(pos, [jst(d.t.iloc[i]).strftime(fmt) for i in pos], fontsize=11, color="#666666")
    ax.tick_params(length=0)


def band(ax, r):
    a, b = sorted(r.wave_end - f * (r.wave_end - r.wave_start) for f in (0.382, 0.618))
    ax.axhspan(a, b, color=BAND, alpha=.35, lw=0, zorder=1)
    return a, b


def tag(ax, x, y, text, color, ha="right", fs=14):
    ax.text(x, y, text, color=color, fontsize=fs, ha=ha, va="center", zorder=12, bbox=dict(fc="white", ec=color, lw=1.5, pad=2))


def limits(ax, lo, hi, pad=0.1):
    ax.set_ylim(lo - (hi - lo) * pad, hi + (hi - lo) * pad)


def draw_one(bars, r, path):
    wave, entry, _, mid = Z.B.LADDERS[r.ladder]
    t, T, long = int(r.i), pd.Timestamp(r.time), r.side == "long"
    base = bars[entry]
    assert str(pd.Timestamp(base.end.iloc[t])) == r.time and abs(base.c.iloc[t] - r.entry) < 0.002
    side = "買い" if long else "売り"
    fig, axes = plt.subplots(3, 1, figsize=(6, 18), dpi=100)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.945, bottom=0.02, hspace=0.14)
    head = f"{int(r.number)}番 {side}  {jst(T):%Y-%m-%d %H:%M}\n{words(r)}"
    if r.data_hole:
        head += "\n※値段データの穴をまたぐ"
    fig.suptitle(head, fontsize=17, y=0.995)
    info = {}

    # ① 1時間足
    ax = axes[0]
    d, first = view(bars, entry, wave, t)
    start_t, end_t = base.t.values[int(r.start_i)], base.t.values[int(r.end_i)]
    x0 = int(np.searchsorted(d.t.values, start_t, side="right")) - 1
    x1 = int(np.searchsorted(d.t.values, end_t, side="right")) - 1
    cut = max(0, min(x0 - 30, len(d) - 90))
    d = d.iloc[cut:].reset_index(drop=True)
    x0, x1, last = x0 - cut, x1 - cut, len(d) - 1
    info["big"] = (len(d), no_future(bars, d, T))
    candles(ax, d)
    a0, a1_ = d.t.values[0], np.datetime64(T)
    if any(a0 < np.datetime64(y) and a1_ > np.datetime64(x) for x, y in Z.HOLES):
        ax.text(0.5, 0.03, "この図には値段データの抜けがあります", transform=ax.transAxes, ha="center", fontsize=13, color=RED)
    blo, bhi = band(ax, r)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "-o", color=BLUE, lw=4, ms=7, zorder=4)
    right = last + len(d) * 0.28
    ax.set_xlim(-2, right)
    limits(ax, min(d.l.min(), blo, r.wave_start), max(d.h.max(), bhi, r.wave_end))
    ax.hlines(r.target, x1, right, color=GREEN, lw=2)
    ax.plot([last], [r.entry], "o", color="black", ms=8, zorder=9)
    tag(ax, right - 1, r.entry, "いまここ", "black")
    decorate(ax, d, "① 大きく見た図(1時間足)", "%-m/%-d")

    # ② 中くらい
    ax = axes[1]
    d, _ = view(bars, entry, mid, t)
    d = d.iloc[-130:].reset_index(drop=True)
    last = len(d) - 1
    info["mid"] = (len(d), no_future(bars, d, T))
    candles(ax, d)
    blo, bhi = band(ax, r)
    right = last + len(d) * 0.28
    ax.set_xlim(-2, right)
    lo, hi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    limits(ax, lo, hi)
    ax.hlines(r.stop, last - 20, right, color=RED, lw=2)
    if ax.get_ylim()[0] < r.target < ax.get_ylim()[1]:
        ax.hlines(r.target, last - 40, right, color=GREEN, lw=2.5)
    ax.plot([last], [r.entry], "o", color="black", ms=8, zorder=9)
    tag(ax, right - 1, r.entry, "いまここ", "black")
    decorate(ax, d, f"② 中くらいの図({NAME[mid]})", "%-m/%-d %H時")

    # ③ 入る所
    ax = axes[2]
    lo_i, e5, ref = int(r.low_i), int(r.end_i), int(r.ref_i)
    begin = min(t - 55, e5 - 6, lo_i - 6)
    if r.form == "SH":
        begin = min(begin, int(r.s_i) - 6)
    elif int(r.a1) >= 0:
        begin = min(begin, int(r.a1) - 6)
    begin = max(0, t - 300, begin)
    d = base.iloc[begin:t + 1][["t", "o", "h", "l", "c"]].reset_index(drop=True)
    last = len(d) - 1
    info["entry"] = (len(d), no_future(bars, d, T))
    candles(ax, d)
    blo, bhi = band(ax, r)
    right = last + len(d) * 0.45
    ax.set_xlim(-2, right)
    lo, hi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = hi - lo
    near = lo - span * 0.8 <= r.target <= hi + span * 0.8
    if near:
        lo, hi = min(lo, r.target), max(hi, r.target)
    limits(ax, lo, hi, 0.14)
    ylo, yhi = ax.get_ylim()
    ext, opp = (base.l, base.h) if long else (base.h, base.l)
    dot = lambda i, price, text, up: (ax.plot([i - begin], [price], "o", color=PURPLE, ms=8, mec="white", zorder=8),
                                      ax.annotate(text, (i - begin, price), xytext=(0, 15 if up else -15), textcoords="offset points",
                                                  fontsize=13, color=PURPLE, ha="center", va="bottom" if up else "top", zorder=9))
    if r.form == "SH":
        s_i, b_i, c1, c2 = int(r.s_i), int(r.b_i), int(r.c1_i), int(r.c2_i)
        # 買い: s,b は高値の線、c1,c2 は安値の線。売りは上下が逆
        for i0, i1, col in ((s_i, b_i, opp), (c1, c2, ext)):
            y0, y1 = col.iloc[i0], col.iloc[i1]
            ye = y0 + (y1 - y0) / (i1 - i0) * (t - i0)
            ax.plot([i0 - begin, t - begin], [y0, ye], color=PURPLE, lw=2.2, zorder=6)
            ax.plot([i0 - begin, i1 - begin], [y0, y1], "o", color=PURPLE, ms=7, zorder=8)
    else:
        a1 = int(r.a1)
        ax.hlines(r.level, a1 - begin, last + 1.5, color=PURPLE, lw=2.2, linestyles=(0, (4, 2)), zorder=6)
        if r.form == "C2":
            dot(a1, opp.iloc[a1], "小さい山" if long else "小さい谷", long)
            dot(lo_i, ext.iloc[lo_i], "一番下" if long else "一番上", not long)
        else:
            a2 = int(r.low3_i)
            dot(lo_i, ext.iloc[lo_i], "①", not long)
            dot(a1, opp.iloc[a1], "②", long)
            dot(a2, ext.iloc[a2], "③", not long)
    ax.hlines(r.stop, last - len(d) * 0.12, right, color=RED, lw=3, zorder=6)
    xr = right - len(d) * 0.01
    gap = (yhi - ylo) * 0.05
    ys, yt = r.stop, r.target if near else (yhi - gap if long else ylo + gap)
    tag(ax, xr, ys, f"損切り {r.stop:.3f}", RED)
    if near:
        ax.hlines(r.target, last - len(d) * 0.12, right, color=GREEN, lw=3, zorder=6)
    tag(ax, xr, yt, f"利確 {r.target:.3f}" + ("" if near else (" ↑" if long else " ↓")), GREEN)
    ax.plot([last], [r.entry], "o", color="black", ms=8, zorder=10)
    dy = (1 if long else -1) * 46
    ax.annotate(f"ここで{side}\n{r.entry:.3f}", (last, r.entry), xytext=(62, dy), textcoords="offset points", fontsize=14,
                color="white", ha="center", va="center", zorder=13, bbox=dict(fc="black", ec="black", pad=3),
                arrowprops=dict(arrowstyle="->", color="black", lw=1.8, shrinkA=0, shrinkB=4))
    decorate(ax, d, f"③ 入る所({NAME[entry]}) 損切り{r.stop_pips:.1f} 利確{r.target_pips:.1f}pips", "%-d日%H:%M")

    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").save(path, "WEBP", quality=72, method=6)
    return info


def table(name):
    return table_from(Z.OUT / f"{name}.csv")


def table_from(path):
    d = pd.read_csv(path, encoding="utf-8-sig")
    if "shape" in d:
        d = d.rename(columns={"shape": "shape_kind"})
    else:
        d["shape_kind"] = ""
    return d


def every_kth(n, k=30):
    return list(range(n)) if n <= k else [int((i + .5) * n / k) for i in range(k)]


def plan():
    for prefix, name in (("m", "scenes_MAIN"), ("r", "scenes_REQUIRED")):
        d = table(name)
        for i in every_kth(len(d)):
            yield prefix, next(d.iloc[[i]].itertuples(index=False))


def draw():
    P, bars = Z.load()
    PNG.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.webp"):
        old.unlink()
    old25 = pd.read_csv(Z.ROOT / "round25/scenes_BASE25.csv", encoding="utf-8-sig")
    seen = set(zip(old25.time, old25.side))
    rows = []
    for prefix, r in plan():
        f = PNG / f"{prefix}{int(r.number):03d}.webp"
        info = draw_one(bars, r, f)
        group = "形(旗・三角・くさび)" if r.form == "SH" else ("前回もあった" if (r.time, r.side) in seen else "前は足切りで消えた")
        rows.append(dict(set=prefix, number=int(r.number), picture=f.name, decision_utc=r.time, side=r.side, form=r.form, group=group,
                         data_hole=r.data_hole, stop_pips=r.stop_pips, target_pips=r.target_pips,
                         **{f"{k}_last_minute_utc": str(v[1]) for k, v in info.items()}, **{f"{k}_candles": v[0] for k, v in info.items()}))
    o = pd.DataFrame(rows)
    o.to_csv(Z.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    print(len(o), o.groupby(["set", "group"]).size().to_dict(), "MB", round(sum(f.stat().st_size for f in PNG.glob("*.webp")) / 1e6, 2))


def verify():
    P, bars = Z.load()
    tmp = Z.SCR / "verify"
    tmp.mkdir(parents=True, exist_ok=True)
    out = []
    for prefix, r in plan():
        f = tmp / f"{prefix}{int(r.number):03d}.webp"
        info = draw_one(bars, r, f)
        out.append(dict(picture=f.name, decision_utc=r.time, bar_after_decision=any(v[1] >= pd.Timestamp(r.time) for v in info.values()),
                        redraw_same=f.read_bytes() == (PNG / f.name).read_bytes(),
                        in_page=base64.b64encode((PNG / f.name).read_bytes()).decode() in Z.PAGE.read_text(encoding="utf-8")))
    o = pd.DataFrame(out)
    o.to_csv(Z.OUT / "check_pictures.csv", index=False, encoding="utf-8-sig")
    print(len(o), "after", int(o.bar_after_decision.sum()), "same", int(o.redraw_same.sum()), "in_page", int(o.in_page.sum()))


def page():
    pics = pd.read_csv(Z.OUT / "pictures.csv", encoding="utf-8-sig")
    st = pd.read_csv(Z.OUT / "steps.csv", encoding="utf-8-sig").set_index("step")
    get = lambda k: st.loc[k]
    rows = ""
    for label, k in (("前回のまま", "25回目そのまま"), ("私たちの足切りを外した", "BASE32(抜けの幅ATR×0.3)"),
                     ("旗・三角・くさびも足した", "BASE32 + 形(3点) ←主"), ("資料の必須も全部入れた", "主 + 必須を全部")):
        a = get(k)
        rows += f"<tr><td>{label}</td><td>{int(a.scenes)}</td><td>{a.per_month:.1f}</td><td>{int(a.zero_months)}</td></tr>"
    img = lambda f: f'<img loading="lazy" alt="{f}" src="data:image/webp;base64,{base64.b64encode((PNG / f).read_bytes()).decode()}">'
    body = ("<p>ドル円、2022年1月〜2025年6月(42か月)。数えただけで、勝ったか負けたかは見ていません。</p>"
            "<table><tr><th></th><th>場面</th><th>月に何回</th><th>1回も無い月</th></tr>" + rows + "</table>"
            "<p>絵は1場面で3段です。上から 大きい流れ → 中くらい → 入る所。黄色は戻りの帯。赤は損切り、緑は利確。"
            "どの絵も、入ると決めた足より後は描いていません。番号ごとに ○ か × をください。</p>")
    for prefix, title in (("r", "A. 資料の必須も全部入れた場面(全部)"), ("m", "B. 足切りを外して形も足した場面(一部を等間隔で)")):
        sub = pics[pics.set == prefix]
        body += f"<h2>{title} {len(sub)}場面</h2>"
        for r in sub.itertuples():
            body += f'<section><p><b>{"A" if prefix == "r" else "B"}{r.number}番</b>({r.group})</p>{img(r.picture)}</section>'
    css = ("body{margin:0 auto;max-width:640px;padding:8px;font-family:sans-serif;font-size:16px;line-height:1.6;background:#f2f2f2;color:#111}"
           ".tag{background:#111;color:#fff;padding:8px;font-weight:bold;text-align:center}section{background:#fff;margin:14px 0;padding:6px}"
           "img{width:100%;height:auto;aspect-ratio:1/3;display:block}table{border-collapse:collapse;width:100%;background:#fff}"
           "td,th{border:1px solid #bbb;padding:4px;text-align:center;font-size:14px}h2{font-size:18px}p{margin:6px 4px}")
    Z.PAGE.parent.mkdir(parents=True, exist_ok=True)
    Z.PAGE.write_text('<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                      f"<title>小さい版 32回目</title><style>{css}</style></head><body>\n"
                      '<div class="tag">観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>\n' + body + "\n</body></html>\n",
                      encoding="utf-8")
    print("page MB", round(Z.PAGE.stat().st_size / 1e6, 2))


if __name__ == "__main__":
    {"draw": draw, "verify": verify, "page": page}[sys.argv[1]]()
