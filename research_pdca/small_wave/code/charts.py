"""小さい波の版の見本の絵。この調査のコード(run.py が数える入り)から描く。どの絵も判断の時まで。成績は計算しない。
    python charts.py [--pool ../data/pool.csv] [--n 8]
入りは「波の端」の版の一覧から、決まった種で引く(良い例を選ばない)。1つの入りに2枚:
  eNN_a.png: 左上=波の足(波・戻り帯・根拠A)、右上=入る足(形=根拠B・首・抜けた足・反転の足・入る所・損切り・利確)、
             下=線を見る足(斜めの線の端とタッチ・落とした線はうすく・役目が逆の線の3つの時点=根拠C)
  eNN_b.png: 週足・日足・4時間足・1時間足の山と谷(HH・HL・LH・LL)と分類
点検(コード): どの枠も、判断の時までに閉じた足だけで描く。charts/check_pictures.csv に残す。"""
import argparse
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

import candidates as C
import data
import rules
import run
import structure as S
import values as V

CHARTS = data.STUDY / "charts"
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, BLACK, GOLD, PURPLE, ORANGE, GREY = "#1457c8", "#d40000", "#0a8a2a", "#111111", "#ffcc33", "#7b1fa2", "#d9730d", "#777777"
SEED = 20261226
TFJA = dict(M1="1分足", M5="5分足", M15="15分足", M30="30分足", H1="1時間足", H4="4時間足", D="日足", W="週足")


class View:
    """判断の時 T までに閉じた足だけ。上の足の右端は、閉じた入る足から作ったできかけの足。"""

    def __init__(self, bars, entry, T):
        self.bars, self.T = bars, T
        e = bars[entry]
        self.e = e.iloc[:int(np.searchsorted(e.end.values, T, side="right"))]
        assert self.e.end.values[-1] <= T

    def tf(self, tf, forming=True):
        d = self.bars[tf]
        n = int(np.searchsorted(d.end.values, self.T, side="right"))
        d = d.iloc[:n][["t", "o", "h", "l", "c", "end"]]
        if forming and n:
            part = self.e[self.e.t.values >= d.end.values[-1]]
            if len(part):
                d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(), l=part.l.min(), c=part.c.iloc[-1],
                                                     end=part.end.iloc[-1])])])
        assert d.end.values.max() <= self.T
        return d.reset_index(drop=True)


def candles(ax, d):
    x = np.arange(len(d))
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.8, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.0006), bottom=np.minimum(d.o, d.c).values, width=0.7,
           color=np.where(d.c.values >= d.o.values, "#ffffff", "#b4b4b4"), edgecolor="#888888", lw=0.5, zorder=2)
    ax.set_xticks([])
    ax.tick_params(labelsize=9)


def at(d, time):
    """時刻 time を含む足の番号(d の中)。"""
    return int(np.searchsorted(d.t.values, np.datetime64(pd.Timestamp(time)), side="right")) - 1


def mark(ax, x, y, text, color, dy=12, size=10):
    ax.plot([x], [y], "o", color=color, ms=6, mec="white", mew=1, zorder=7)
    ax.annotate(text, (x, y), xytext=(0, dy), textcoords="offset points", ha="center", va="center", fontsize=size, color=color, zorder=9,
                bbox=dict(fc="white", ec=color, lw=0.8, pad=1.2), arrowprops=dict(arrowstyle="-", color=color, lw=0.8))


def swing_labels(ax, d, last=8):
    """確定した山と谷に HH・LH・HL・LL を付ける。戻り値: 分類。"""  # K13
    st, snaps = S.dow_states(d, V.whole("A12"))
    prev, out = {}, []
    for kind, i, price in snaps[-1]:
        name = {"H": "山", "L": "谷"}[kind]
        if kind in prev:
            name = ("HH" if price > prev[kind] else "LH") if kind == "H" else ("HL" if price > prev[kind] else "LL")
        prev[kind] = price
        out.append((int(i), float(price), name, kind))
    return st[-1], out[-last:]


def direction_picture(view, P, r, path, title):  # K13
    fig, grid = plt.subplots(2, 3, figsize=(22, 12), dpi=100)
    grid.flat[5].axis("off")
    fig.suptitle(title + "\n各足の山と谷(HH=高値更新 HL=安値切り上げ LH=高値切り下げ LL=安値更新)", fontsize=15)
    for ax, tf in zip(grid.flat, ("W", "D", "H4", "H1", P.entry)):                  # 5つ目は入る足(波の足は wave_panel)
        full = view.tf(tf, forming=False).iloc[-3000:].reset_index(drop=True)
        state, sw = swing_labels(ax, full)
        first = max(0, min(sw[0][0] - 4 if sw else len(full), len(full) - 60))
        d = full.iloc[first:].reset_index(drop=True)
        candles(ax, d)
        ax.plot([i - first for i, *_ in sw], [p for _, p, *_ in sw], color=BLUE, lw=1.4, zorder=4)
        for i, price, name, kind in sw:
            mark(ax, i - first, price, name, BLUE, dy=13 if kind == "H" else -13, size=9)
        ax.set_title(f"{TFJA[tf]}: 山谷の分類 = {run.STATE[state]}", fontsize=13)
        ax.margins(y=0.12)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def wave_panel(ax, view, P, r, near):  # K09 K31
    """波の足: 始まりから端、戻り帯(入る・見送るの帯)と根拠Aの帯、利確の線2つ。"""  # K24 K57
    d = view.tf(P.wave)
    D = P.D[r["s"]]
    i0, i1 = at(d, D.times[r["start_i"]]), at(d, D.times[r["end_i"]])
    first = max(0, min(i0 - 10, len(d) - 80))
    d = d.iloc[first:].reset_index(drop=True)
    candles(ax, d)
    start, end = r["wave_start"], r["wave_end"]
    lo, hi = V.num("A33"), V.num("A34")
    zone = sorted(end - k * (end - start) for k in (lo, hi))
    prime = sorted(end - k * (end - start) for k in V.nums("A126"))
    ax.axhspan(*zone, color=GOLD, alpha=0.20, lw=0, zorder=1)
    ax.axhspan(*prime, color=ORANGE, alpha=0.35, lw=0, zorder=1.2)
    ax.plot([i0 - first, i1 - first], [start, end], color=BLUE, lw=3, zorder=5)
    mark(ax, i0 - first, start, "波の始まり", BLUE, dy=-18 * r["s"])
    mark(ax, i1 - first, end, "波の端=利確(遠い線)", GREEN, dy=18 * r["s"])
    ax.axhline(end, color=GREEN, lw=1.2, ls="--", zorder=4)
    goal, name, when = near
    k = at(d, when)
    if name != "波の端":
        ax.plot([max(0, k), len(d) - 1], [goal, goal], color=GREEN, lw=2, zorder=4)
        mark(ax, max(0, k), goal, f"利確(近い線={name})", GREEN, dy=14 * r["s"])
    mark(ax, len(d) - 1, r["entry"], "ここ", BLACK, dy=-30 * r["s"])
    state, sw = swing_labels(ax, view.tf(P.wave, forming=False))
    for i, price, label, kind in sw:
        if i - first >= 0:
            ax.annotate(label, (i - first, price), xytext=(8, 6 if kind == "H" else -10), textcoords="offset points", fontsize=8, color=GREY, zorder=6)
    ax.set_title(f"波の足({TFJA[P.wave]}) 山谷の分類={run.STATE[state]}\n黄=戻り帯 {100 * lo:g}〜{100 * hi:g}%、橙=根拠A 50〜61.8%(戻り {100 * r['retrace']:.0f}%)", fontsize=12)
    ax.margins(x=0.06, y=0.10)


def entry_panel(ax, view, P, r, near):  # K29 K33 K53
    D, s = P.D[r["s"]], r["s"]
    t = r["i"]
    e = view.e.reset_index(drop=True)
    assert len(e) - 1 == t
    broke = r["break_i"] if r["etype"] == "戻り" else t - 1
    real = lambda i: e.l.iat[i] if s > 0 else e.h.iat[i]          # 買いの向きの「安値」
    top = lambda i: e.h.iat[i] if s > 0 else e.l.iat[i]
    pts, lines = [], []
    if r["form"] == "HS":
        p1, n1, n2, p2 = (r[k] for k in ("hs_p1", "hs_n1", "hs_n2", "hs_p2"))
        head = int(r["low_i"])
        pts = [(p1, real(p1), "左肩"), (n1, top(n1), "首1"), (head, real(head), "頭"), (n2, top(n2), "首2"), (p2, real(p2), "右肩")]
        lines = [(n1, top(n1), n2, top(n2), "首の線")]
    elif r["form"] == "SH":
        a, b, c1, c2 = (r[k] for k in ("s_i", "b_i", "c1_i", "c2_i"))
        pts = [(a, top(a), "線の点"), (b, top(b), ""), (c1, real(c1), "反対の線の点"), (c2, real(c2), "")]
        lines = [(a, top(a), b, top(b), "抜けた線"), (c1, real(c1), c2, real(c2), "反対の線")]
    else:
        L, a1 = r["low_i"], r["a1"]
        if r["form"] == "C3":
            pts = [(L, real(L), "底1" if s > 0 else "天井1"), (a1, top(a1), "首"), (r["low3_i"], real(r["low3_i"]), "底2" if s > 0 else "天井2")]
        else:
            x = rules.second_bottom(D, r)
            pts = ([(x, real(x), "手前の底" if s > 0 else "手前の天井")] if x is not None else []) + [(a1, top(a1), "首"), (L, real(L), "底" if s > 0 else "天井")]
        lines = [(a1, top(a1), t, top(a1), "首の線")]
    first = max(0, min(min(p[0] for p in pts) - 8, t - 50))
    d = e.iloc[first:].reset_index(drop=True)
    candles(ax, d)
    for x1, y1, x2, y2, label in lines:
        slope = (y2 - y1) / (x2 - x1) if x2 != x1 else 0
        end = max(broke, x2)
        ax.plot([x1 - first, end - first], [y1, y1 + slope * (end - x1)], color=PURPLE, lw=2, zorder=5)
        ax.annotate(label, (x1 - first, y1), xytext=(2, 3), textcoords="offset points", fontsize=9, color=PURPLE)
    for i, y, label in pts:
        word = (("B " if rules.axis_b(D, r) else "") + label).strip()                 # 根拠Bに数える形の時だけ「B」を付ける
        if word:
            mark(ax, i - first, y, word, BLUE, dy=(-15 if y <= d.c.iloc[i - first] else 15), size=9)
        else:
            ax.plot([i - first], [y], "o", color=BLUE, ms=6, mec="white", zorder=7)
    mark(ax, broke - first, e.c.iat[broke], "抜けた足", ORANGE, dy=26 * s)
    lo_i = int(r["ref_i"])
    ax.plot([lo_i - first, t - first + 3], [r["stop"]] * 2, color=RED, lw=2.4, zorder=6)
    ax.plot([t - first - 6, t - first + 3], [r["entry"]] * 2, color=BLACK, lw=2.4, zorder=6)
    mark(ax, t - first, r["entry"], "入る", BLACK, dy=34 * s)
    ax.annotate(f"損切り {r['stop']}: {r['stop_name']}(ATR×{V.num('A18'):g})", (lo_i - first, r["stop"]), xytext=(0, -13 * s), textcoords="offset points",
                fontsize=10, color=RED, zorder=9, bbox=dict(fc="white", ec=RED, lw=0.8, pad=1.2))
    rev = rules.reversal_bar(D, r)
    if rev and rev[0] >= first:
        i = rev[0]
        mark(ax, i - first, real(i), "反転", PURPLE, dy=-42 * s, size=9)
    lo, hi = min(d.l.min(), r["stop"]), max(d.h.max(), r["stop"])
    pad = (hi - lo) * 0.22
    ax.set_ylim(lo - pad, hi + pad)
    note = []
    for value, label in ((near[0], f"利確 近い線({near[1]})"), (r["wave_end"], "利確 波の端")):
        if lo - pad < value < hi + pad:
            ax.axhline(value, color=GREEN, lw=1.5, ls="--")
        note.append(f"{label} {value}")
    ax.set_xlim(-2, len(d) + 8)
    rev_name = rules.candle_names(D, rev[0], s) if rev else "無し"
    ax.set_title(f"入る足({TFJA[P.entry]}) {rules.shape_name(D, r)}・{'抜け' if r['etype'] == '抜け' else '戻り'}・判断の足の形={rules.candle_names(D, t, s)}\n"
                 + " / ".join(note) + f"\n反転の足={rev_name}", fontsize=11)


def line_tf(ctx, D, r, T):
    """絵に出す足: 役目が逆の線が形の所にある足。無ければ残した斜めの線がある足。無ければ最初の足。"""
    s, t = r["s"], r["i"]
    band = V.num("A61")
    lev, ref, a = s * r["level"], min(D.l[r["low_i"]], D.l[r["ref_i"]]), D.a[t]
    for tf in V.words("A64"):
        x = ctx.lines(s, tf, T)
        for z in rules.flip_moments(x["h"], x["l"], x["c"], x["a"], x["hs"]):
            if z["lo"] <= lev + band * a and z["hi"] >= ref - band * a:
                return tf, z
    for tf in V.words("A64"):
        if ctx.lines(s, tf, T)["sup"]:
            return tf, None
    return V.words("A64")[0], None


def lines_panel(ax, view, ctx, P, r, T):  # K17 K18 K22 K36
    """線を見る足: 所有者の決まりの斜めの線(端の2点とタッチに印)、落とした線はうすく、役目が逆の線の帯と3つの時点。"""
    s, D = r["s"], P.D[r["s"]]
    tf, flip = line_tf(ctx, D, r, T)
    x = ctx.lines(s, tf, T)
    full = view.tf(tf, forming=False)
    n = len(x["h"])
    d = full.iloc[-n:].reset_index(drop=True)
    candles(ax, d)
    real_lo = d.l.values if s > 0 else d.h.values
    real_hi = d.h.values if s > 0 else d.l.values
    words = []
    for role, col in (("support", BLUE), ("resistance", PURPLE)):
        cands = rules.slanted_all(x["h"], x["l"], x["a"], x["hs"], x["ls"], role)
        best = rules.steepest(cands)
        name = "支え" if (role == "support") == (s > 0) else "抑え"
        for ln in cands:
            y = lambda i: s * (ln["ya"] + ln["slope"] * (i - ln["a"]))
            top = n - 1 if ln is best else ln["b"]
            ax.plot([ln["a"], top], [y(ln["a"]), y(top)], color=col, lw=2.2 if ln is best else 0.8, alpha=1 if ln is best else 0.3, zorder=5 if ln is best else 3)
        if best is not None:
            price = real_lo if role == "support" else real_hi
            for i, label in ((best["a"], "端"), (best["b"], "端"), *((j, "触") for j in best["touches"])):
                mark(ax, i, price[i], label, col, dy=-12 if (role == "support") == (s > 0) else 12, size=8)
            o, c = x["o"] if "o" in x else None, x["c"]
            body_o = (d.o.values if s > 0 else -d.o.values)
            yy = best["ya"] + best["slope"] * (np.arange(n) - best["a"])
            cross = bool(((np.minimum(body_o, c) < yy) & (yy < np.maximum(body_o, c)))[best["a"] + 1:].any())
            words.append(f"{name}: {len(cands)}本中1本(タッチ{len(best['touches'])}、実体を{'横切る' if cross else '横切らない'})")
        else:
            words.append(f"{name}: 無し")
    if flip:
        band = sorted((s * flip["lo"], s * flip["hi"]))
        mid = sum(band) / 2
        ax.fill_between([flip["a"], n - 1], *band, color=ORANGE, alpha=0.45, lw=0, zorder=4)
        for key, label in (("a", "①"), ("b", "①"), ("m", "②"), ("r", "③")):
            mark(ax, flip[key], mid, "C " + label, ORANGE, dy=18 * s if key != "r" else -18 * s, size=9)
    ax.axhline(r["entry"], color=BLACK, lw=1, ls=":")
    ax.annotate("入る値段", (0, r["entry"]), fontsize=9)
    ax.set_title(f"線を見る足({TFJA[tf]}、直近{n}本) " + " / ".join(words) + ("" if flip else " / 役目が逆の線(根拠C): 無し") + ("\n橙=根拠C の帯(①2回抑え → ②強い突破 → ③逆の役目)" if flip else ""), fontsize=12)
    ax.margins(x=0.02, y=0.10)


def axes_words(ctx, P, r, T):
    """3つの根拠の有る無し(数え方は rules.judge と同じ)と、資料どおりのトリプルか。"""  # K29
    D = P.D[r["s"]]
    flip = rules.line_support(ctx, D, r, T)[0]
    a, b = r["retrace"] >= V.num("A76"), rules.axis_b(D, r)
    lo, hi = V.nums("A126")
    strict = lo <= r["retrace"] <= hi and r["form"] != "SH" and b and flip
    yn = lambda v: "○" if v else "×"
    return f"根拠 A(半分より深い戻り){yn(a)} B(反転の形){yn(b)} C(役目が逆の線){yn(flip)} / 資料どおりのトリプル{yn(strict)}"


def entry_picture(view, ctx, P, r, T, path, title):  # K29 K57
    fig = plt.figure(figsize=(16, 12), dpi=100)
    g = fig.add_gridspec(2, 2)
    near = C.near_line(P, r)
    wave_panel(fig.add_subplot(g[0, 0]), view, P, r, near)
    entry_panel(fig.add_subplot(g[0, 1]), view, P, r, near)
    lines_panel(fig.add_subplot(g[1, :]), view, ctx, P, r, T)
    fig.suptitle(title + "\n" + axes_words(ctx, P, r, T), fontsize=14)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default=str(data.STUDY / "data/pool.csv"))
    ap.add_argument("--n", type=int, default=8)
    a = ap.parse_args()
    pool = pd.read_csv(a.pool, encoding="utf-8-sig")
    pool = pool[pool.target == "far"].reset_index(drop=True)
    picks = sorted(random.Random(SEED).sample(range(len(pool)), min(a.n, len(pool))))
    bars = data.load_bars()
    ctx, pairs, got = rules.Ctx(bars), {}, {}
    CHARTS.mkdir(exist_ok=True)
    for old in CHARTS.glob("e*.png"):
        old.unlink()
    log = []
    flags = [i for i in range(len(pool)) if pool.form.iat[i] == "SH" and i not in picks]     # 旗・三角の絵が必ず1枚あるように、別に1つ引く
    if flags and not (pool.form.iloc[picks] == "SH").any():
        picks = picks + [random.Random(SEED).choice(flags)]
    for n, k in enumerate(picks, 1):
        row = pool.iloc[k]
        if row.ladder not in got:
            got[row.ladder] = run.evaluate(bars, ctx, row.ladder, pairs)[0]["far"]
        found = [x for x in got[row.ladder] if (x["time"], x["side"], x["etype"], x["form"]) == (row.time, row.side, row.etype, row.form)]
        assert len(found) == 1, (row.time, len(found))
        r, P = found[0], pairs[row.ladder]
        T = np.datetime64(pd.Timestamp(r["time"]))
        view = View(bars, P.entry, T)
        title = (f"{n}番(一覧の{k + 1}/{len(pool)}番目) {row.ladder} {TFJA[P.wave]}の波→{TFJA[P.entry]} {'買い' if r['s'] > 0 else '売り'} "
                 f"判断の時 {r['time'][:16]}(世界標準時)")
        entry_picture(view, ctx, P, r, T, CHARTS / f"e{n:02d}_a.png", title)
        direction_picture(view, P, r, CHARTS / f"e{n:02d}_b.png", title)
        log.append(dict(no=n, pool_index=int(k + 1), pool_size=len(pool), ladder=row.ladder, side=r["side"], etype=r["etype"], form=r["form"], decision_utc=r["time"],
                        last_bar_closed_utc=str(view.e.end.iloc[-1]), later_bar=bool(view.e.end.values[-1] > T)))
        print(n, row.ladder, r["time"], r["form"], r["etype"], flush=True)
    pd.DataFrame(log).to_csv(CHARTS / "check_pictures.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
