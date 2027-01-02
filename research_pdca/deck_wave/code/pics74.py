"""docs/research/round74/: 所有者に聞く絵(1枚に1つの問い。本筋の実際のチャート。番号で答える)。
どの絵も判断の足より後は描かない。勝ち負けは計算しない。言葉は数字と普通の日本語だけ。
README.md(問い・決まりの番号・影響する件数・答えごとの回数)も同じ所に書く。

使い方: python pics74.py 5分→1分の出力(core_rows_lists.pkl と mainline2_lists.pkl がある所)"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import pandas as pd
from PIL import Image

import core_rows as C
import data as D
import mainline as ML
import pics70 as Q
import signs as G

OUT = HERE.parents[2] / "docs" / "research" / "round74"
plt, M, BLUE, RED, GREEN = Q.plt, Q.M, "#1457c8", "#c62828", Q.M.GREEN
WALL, MARK = "#8e24aa", "#ffd54f"
PIP = 0.01
KS = (2, 5, 10)


# ---------------------------------------------------------------- 描く

def clip(xs, ys, a):
    """線の始まりが絵の左端より前なら、左端の所の値にして描く(線を消さない)。"""
    pts = list(zip(xs, ys))
    out = [(u, v) for u, v in pts if u >= a]
    for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
        if u0 < a <= u1:
            out.insert(0, (a, v0 + (v1 - v0) * (a - u0) / (u1 - u0)))
    return out


def panel(mk, r, title, a, span, *, walls=(), mark=None, note="", lines=True, target=True, extend=False, dot=None):
    """入る足の時間足 a..判断の足。縦の幅 span(値段)は6枚で同じ考え方にする。"""
    L, e = mk.bars(r.ladder.split(">")[1]), int(r.i)
    fig = plt.figure(figsize=(M.W, 3.6), dpi=M.DPI)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.86])
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#cccccc")
    x = np.arange(a, e + 1)
    o, h, l, c = (y[a:e + 1] for y in (L.o, L.h, L.l, L.c))
    width = float(np.clip(190 / (len(x) * 1.4), 0.8, 7.0))
    ax.vlines(x, l, h, color="#999999", lw=max(width * 0.22, 0.6))
    ax.vlines(x, np.minimum(o, c), np.maximum(o, c), color="#555555", lw=width)
    seen = [l.min(), h.max(), r.entry, r.stop, *walls]
    mid = (min(seen) + max(seen)) / 2 - (0.045 * span if note else 0)       # 下の説明の分をあける
    lo, hi = mid - span / 2, mid + span / 2
    ax.set_ylim(lo, hi)
    n = e - a
    ax.set_xlim(a - n * 0.02, e + n * 0.3)
    if lines:
        for xs, ys in Q.shape_lines(mk, r)[0]:
            keep = clip(xs, ys, a)
            if keep:
                ax.plot(*zip(*keep), color=BLUE, lw=2.6, zorder=4)
                if extend and len(xs) == 2 and xs[1] < e:           # 抜けた後は点線で先まで
                    g = (ys[1] - ys[0]) / (xs[1] - xs[0])
                    ax.plot([xs[1], e], [ys[1], ys[1] + g * (e - xs[1])], color=BLUE, lw=2.0, ls=(0, (3, 2)), zorder=4)
    if dot is not None:
        ax.plot([dot[0]], [dot[1]], "o", color="#ef6c00", ms=9, zorder=9)
    if mark is not None:
        u0, u1 = mark
        ax.axvspan(u0 - 0.5, u1 + 0.5, color=MARK, alpha=0.55, zorder=0)
    items = [(r.entry, "入る", "black"), (r.stop, "損切り", RED)]
    if target and r.target < hi - 0.05 * span and r.target > lo + 0.05 * span:
        items.append((r.target, "利確", GREEN))
    elif target:
        ax.text(e + n * 0.08, hi - 0.05 * span if r.target > r.entry else lo + 0.05 * span,
                "利確 ↑" if r.target > r.entry else "利確 ↓", color=GREEN, fontsize=11, va="center")
    for v in walls:
        ax.plot([a, e + n * 0.06], [v, v], color=WALL, lw=3.2, zorder=3)
        items.append((v, "大きい線", WALL))
    ys = M.spread([v for v, _, _ in items], 0.065 * span, lo, hi)
    for (v, word, col), y in zip(items, ys):
        if col != WALL:
            ax.plot([e - n * 0.25, e + n * 0.06], [v, v], color=col, ls=(0, (4, 2)), lw=1.5, zorder=5)
        ax.text(e + n * 0.08, y, word, fontsize=11, color=col, va="center")
    ax.plot([e], [r.entry], "o", color="black", ms=6, zorder=8)
    if note:
        ax.text(0.02, 0.03, note, transform=ax.transAxes, fontsize=12, weight="bold")
    fig.text(0.03, 0.975, title, fontsize=14, va="top", weight="bold")
    return M.png(fig)


def head(text, sub=""):
    fig = plt.figure(figsize=(M.W * 2, 1.0 if sub else 0.65), dpi=M.DPI)
    fig.text(0.02, 0.68 if sub else 0.5, text, fontsize=17, va="center", weight="bold")
    if sub:
        fig.text(0.02, 0.22, sub, fontsize=12, va="center")
    return M.png(fig)


def sheet(path, top, pngs, cols=2):
    ims = [Image.open(io.BytesIO(p)).convert("RGB") for p in pngs]
    top = Image.open(io.BytesIO(top)).convert("RGB")
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    W = w * cols + 20 * (cols - 1)
    pic = Image.new("RGB", (W, top.height + (h + 20) * rows), "#dddddd")
    pic.paste(Image.new("RGB", (W, top.height), "white"), (0, 0))
    pic.paste(top, (0, 0))
    for k, im in enumerate(ims):
        pic.paste(im, ((k % cols) * (w + 20), top.height + (k // cols) * (h + 20)))
    pic.save(path)


def title(n, r):
    return f"{n}番　" + ("買い" if r.side == "long" else "売り")


def pick(d, col, targets):
    """col が targets に一番近い物を順に1つずつ。同じ機会は使わない。同じ近さは時刻の早い方。"""
    d = d.sort_values(["time", "ladder"], kind="stable")
    used, out = set(), []
    for t in targets:
        x = d[~d.opp.isin(used)]
        r = x.loc[(x[col] - t).abs().idxmin()]
        used.add(r.opp)
        out.append(r)
    return out


def height(mk, rows, firsts, units):
    """6枚で同じ縮尺にする縦の幅(ふつうの足の何本ぶん)。一番大きい絵が切れない大きさ。"""
    out = []
    for r, a, u in zip(rows, firsts, units):
        L, e = mk.bars(r.ladder.split(">")[1]), int(r.i)
        top = max(L.h[a:e + 1].max(), r.entry, r.stop)
        low = min(L.l[a:e + 1].min(), r.entry, r.stop)
        out.append((top - low) / u)
    return max(out) * 1.2


# ---------------------------------------------------------------- 回数

def per(d, span):
    out = []
    for lads, size in ((C.BIG, "big"), (C.SMALL5, "small"), (C.SMALL1, "small")):
        out.append(ML.count(d[d.ladder.isin(lads)], span, size)["per_unit"])
    return out


def table(rows):
    s = ["| 答え | 残る入り | 大(週) 目標1 | 小5分(1日) 目標は数回 | 小1分(1日) 目標は数回 |", "|---|---:|---:|---:|---:|"]
    s += [f"| {name} | {n} | {a:.2f} | {b:.2f} | {c:.2f} |" for name, n, (a, b, c) in rows]
    return "\n".join(s)


# ---------------------------------------------------------------- Q2 手前の大きい線

class Walls:
    def __init__(self, mk):
        self.mk, self.mem = mk, {}

    def get(self, tf, s):
        if (tf, s) not in self.mem:
            b = D.mirror(self.mk.bars(tf), s)
            self.mem[tf, s] = (b, D.pivots(b.h, b.l, 5)[0])
        return self.mem[tf, s]

    def near(self, r):
        """入る値段の先で一番近い線(前の日・前の週の高値安値、4時間足の山谷で終値がまだ越えていない物)。
        戻り値: (距離pips、無ければ inf, 線の値段)。判断の時までに閉じた足だけ。"""
        s = 1 if r.side == "long" else -1
        T = self.mk.bars(r.ladder.split(">")[1]).end[int(r.i)]
        entry, found = s * r.entry, []
        low = self.get(r.ladder.split(">")[1], s)[0]
        e = int(r.i)

        def unbroken(v, since):                                   # その足が閉じた後、入る足の終値が越えていない
            x = int(np.searchsorted(low.end, since, side="right"))
            return not (low.c[x:e + 1] > v).any()
        for tf in ("D", "W"):
            b = self.get(tf, s)[0]
            n = int(np.searchsorted(b.end, T, side="right"))
            if n and b.h[n - 1] > entry and unbroken(b.h[n - 1], b.end[n - 1]):
                found.append(b.h[n - 1])
        b, ph = self.get("H4", s)
        n = int(np.searchsorted(b.end, T, side="right"))
        for i in ph[:np.searchsorted(ph, n - 6, side="right")][::-1][:200]:
            if b.h[i] > entry and not (b.c[i + 1:n] > b.h[i]).any() and unbroken(b.h[i], b.end[n - 1]):
                found.append(b.h[i])
        if not found:
            return np.inf, np.nan
        v = min(found)
        return (v - entry) / PIP, s * v


def q2(mk, all_, span):
    """大きい線 = まだ一度も終値で越えていない物(入る足の終値でも確かめる)。"""
    w = Walls(mk)
    got = [w.near(r) for r in all_.itertuples()]
    d = all_.assign(wall_pips=[g[0] for g in got], wall_at=[g[1] for g in got])
    L = mk.bars("M15")
    big = d[d.ladder.isin(C.BIG) & (d.side == "long") & np.isfinite(d.wall_pips)].copy()
    big["rng"] = [(L.h[max(0, int(i) - 60):int(i) + 1].max() - L.l[max(0, int(i) - 60):int(i) + 1].min()) / PIP
                  for i in big.i]
    big = big[big.rng.between(30, 75) & ((big.entry - big.stop) / PIP <= 45)]
    rows = pick(big, "wall_pips", (3, 8, 15, 25, 40, 60))
    pngs = [panel(mk, r, title(n, r), int(r.i) - 60, 110 * PIP, walls=(r.wall_at,), target=False,
                  note=f"線まで {r.wall_pips:.0f}pips") for n, r in enumerate(rows, 1)]
    sheet(OUT / "q2_wall.png", head("何番より近いと、入るのをやめますか？",
                                    "紫の太い線＝すぐ先の大きい線（前の日・週や4時間足の高値）。全部同じ縮尺"), pngs)
    ans = [(f"{n}番より近いとやめる({r.wall_pips:.0f}pips未満)", d[d.wall_pips >= r.wall_pips]) for n, r in enumerate(rows, 1)]
    ans.append(("線は気にしない", d))
    affected = int((d.wall_pips < rows[-1].wall_pips).sum())
    return ("q2_wall.png", "何番より近いと、入るのをやめますか", "K10", f"{affected}件(6番の距離より近い線がある入り)/{len(d)}件",
            [(k, len(x), per(x, span)) for k, x in ans],
            "資料 K10 は「ふつうの足の3本ぶん以内なら入らない」と書くが、どの足かは書いていない。キリのいい値段はこの絵に入れていない。")


# ---------------------------------------------------------------- Q3 入る足

def break_bar(mk, all_):
    """抜けの入り: 抜けた足の実体と反対のヒゲ(ふつうの足の何本ぶんか)。"""
    body, wick, after, mem = [], [], [], {}
    for r in all_.itertuples():
        if r.etype != "break":
            body.append(np.nan)
            wick.append(np.nan)
            after.append(np.nan)
            continue
        s, ltf = 1 if r.side == "long" else -1, r.ladder.split(">")[1]
        if (ltf, s) not in mem:
            mem[ltf, s] = D.mirror(mk.bars(ltf), s)
        L, b = mem[ltf, s], int(r.break_i)
        body.append((L.c[b] - L.o[b]) / L.a[b - 1])
        wick.append((L.h[b] - max(L.o[b], L.c[b])) / L.a[b - 1])
        after.append(abs(L.c[int(r.i)] - L.o[int(r.i)]) / L.a[b - 1])
    return all_.assign(body_x=body, wick_x=wick, next_x=after)


def q3(mk, d, span):
    every = d[(d.side == "long") & (d.etype == "break")]
    big = every[every.ladder.isin(C.BIG) & every.pattern.isin(C.PATTERNS)]
    out = []

    def draw(rows, name, col, label, text, sub, back):
        firsts = [int(r.break_i) - back for r in rows]
        units = [mk.bars(r.ladder.split(">")[1]).a[int(r.break_i) - 1] for r in rows]
        k = height(mk, rows, firsts, units)
        pngs = [panel(mk, r, title(n, r), a, k * u, mark=(int(r.break_i),) * 2, target=False, note=label(getattr(r, col)))
                for n, (r, a, u) in enumerate(zip(rows, firsts, units), 1)]
        sheet(OUT / name, head(text, sub), pngs)

    rows = pick(big[(big.wick_x <= 0.2) & (big.next_x <= 0.6)], "body_x", (0.15, 0.45, 0.75, 1.05, 1.6, 2.6))
    draw(rows, "q3_body.png", "body_x", lambda v: f"ふつうの足の{v:.1f}本ぶん",
         "黄色の足。何番より大きければ入りますか？", "1番＝小さい　6番＝大きい。青＝抜けた線", 16)
    ans = [(f"{n}番以上(ふつうの足の{r.body_x:.1f}本ぶん以上)", d[(d.etype != "break") | (d.body_x >= r.body_x)])
           for n, r in enumerate(rows, 1)]
    ans.append(("大きさは見ない", d))
    breaks = int((d.etype == "break").sum())
    out.append(("q3_body.png", "黄色の足。何番より大きければ入りますか", "K42(K40・K41 の一部)", f"抜けの入り {breaks}件/{len(d)}件",
                [(k, len(x), per(x, span)) for k, x in ans],
                "資料 K42 は「ふつうの足の1本ぶん以上」と書く。それと違う答えは資料からの変更になる。戻りの入りは変えていない。"))
    rows = pick(every[every.body_x.between(0.3, 2.0) & (every.next_x <= 0.8) & (every.entry > every.stop)], "wick_x",
                (0.0, 0.25, 0.5, 0.8, 1.2, 1.8))
    rows.sort(key=lambda r: r.wick_x)
    draw(rows, "q3_wick.png", "wick_x", lambda v: "ヒゲなし" if v < 0.05 else f"ヒゲ＝ふつうの足の{v:.1f}本ぶん",
         "黄色の足の上のヒゲ。何番より長いと見送りますか？", "1番＝ヒゲなし　6番＝長い（買いの場面。売りは下のヒゲ）", 7)
    ans = [(f"{n}番より長いと見送る(ふつうの足の{r.wick_x:.1f}本ぶん超)", d[(d.etype != "break") | (d.wick_x <= r.wick_x)])
           for n, r in enumerate(rows, 1)]
    ans.append(("ヒゲは見ない", d))
    out.append(("q3_wick.png", "黄色の足の上のヒゲ。何番より長いと見送りますか", "K42(逆の長いヒゲ)",
                f"抜けの入り {breaks}件/{len(d)}件", [(k, len(x), per(x, span)) for k, x in ans],
                "資料は「逆方向の長ヒゲは確認足とは扱わない」とだけ書き、長さは無い。戻りの入りは変えていない。"))
    return out


# ---------------------------------------------------------------- Q6 ため

def buildups(all_):
    """抜けの入り: 抜け前の値幅の比(後半÷前半)と、谷が切り上がったか。signs.py と同じ測り方。"""
    c, ratio, rising, start = G.Ctx(), [], [], []
    for r in all_.itertuples():
        if r.etype != "break":
            ratio.append(np.nan)
            rising.append("")
            start.append(-1)
            continue
        s, ltf = 1 if r.side == "long" else -1, r.ladder.split(">")[1]
        A = c.bars(ltf, s)[0]
        lower = None
        if r.source == ML.METHODS[0]:
            a, brk = int(r.p_A), int(r.break_i)
            line = G.through(r.p_N, A.h[int(r.p_N)], r.p_N2, A.h[int(r.p_N2)]) if r.pattern == "IHS" \
                else G.flat(A.h[int(r.p_N)])
        elif r.source == ML.METHODS[1]:
            a, brk = int(r.a_i), int(r.brk_i)
            line = G.through(r.a_i, s * r.y0, r.a_i + 1, s * (r.y0 + r.slope))
        else:
            a, brk = int(min(r.q_h1, r.q_l1)), int(r.brk_i)
            line = G.through(r.q_h1, A.h[int(r.q_h1)], r.q_h2, A.h[int(r.q_h2)])
            lower = G.through(r.q_l1, A.l[int(r.q_l1)], r.q_l2, A.l[int(r.q_l2)])
        m = G.measure(c, r.ladder, s, ltf, int(r.i), brk, a, line, lower, etype="break")
        ratio.append(m["range_second_over_first"])
        rising.append(m["k27_lows_toward_line"])
        start.append(max(0, min(a, brk - 1)))
    return all_.assign(tight=ratio, rising=rising, tight_from=start)


BEFORE = 8          # 抜ける直前の何本を見るか(AI)


def before_range(mk, d):
    """抜けの入り: 抜ける直前8本の値幅 ÷ その前の時点のふつうの足。小さいほど「ため」(幅が縮んでいる)。"""
    out, mem = [], {}
    for r in d.itertuples():
        if r.etype != "break":
            out.append(np.nan)
            continue
        ltf, b = r.ladder.split(">")[1], int(r.break_i)
        if ltf not in mem:
            mem[ltf] = mk.bars(ltf)
        L = mem[ltf]
        out.append((L.h[b - BEFORE:b].max() - L.l[b - BEFORE:b].min()) / L.a[b - BEFORE - 1])
    return d.assign(tight8=out)


def q6(mk, d, span):
    d = before_range(mk, d)
    big = d[d.ladder.isin(C.BIG) & (d.side == "long") & (d.etype == "break") & (d.entry > d.stop)]
    rows = pick(big, "tight8", (7.0, 5.5, 4.2, 3.0, 2.1, 1.2))
    rows.sort(key=lambda r: -r.tight8)
    L = mk.bars("M15")
    firsts = [int(r.break_i) - 24 for r in rows]
    units = [L.a[int(r.break_i) - BEFORE - 1] for r in rows]
    k = height(mk, rows, firsts, units)
    pngs = [panel(mk, r, title(n, r), a, k * u, mark=(int(r.break_i) - BEFORE, int(r.break_i) - 1), target=False,
                  note=f"黄色の幅＝ふつうの足の{r.tight8:.1f}本ぶん")
            for n, (r, a, u) in enumerate(zip(rows, firsts, units), 1)]
    sheet(OUT / "q6_buildup.png", head("何番からが「ためがある」ですか？",
                                       "黄色＝抜ける直前の8本。青＝抜けた線。全部同じ縮尺"), pngs)
    ans = [(f"{n}番から(直前8本の幅がふつうの足の{r.tight8:.1f}本ぶん以下)", d[(d.etype != "break") | (d.tight8 <= r.tight8)])
           for n, r in enumerate(rows, 1)]
    ans.append(("ためは要らない", d))
    return ("q6_buildup.png", "何番からが「ためがある」ですか", "K27(サインの1つ目)",
            f"抜けの入り {int((d.etype == 'break').sum())}件/{len(d)}件", [(k, len(x), per(x, span)) for k, x in ans],
            "この絵の測り方は「抜ける直前8本の値幅の狭さ」(AI)。今までの列の測り方(後ろ半分÷前半の値幅と谷の切り上がり)は、"
            "絵に並べても順が目で分からなかったので使っていない。戻りの入りは変えていない。")


# ---------------------------------------------------------------- Q6b 戻りの深さ

def depths(mk, d):
    """戻りの入り(etype=return): 抜けた後、線をどれだけ通り越して戻ったか(ふつうの足の何本ぶん。負=届く手前)。"""
    out, mem = [], {}
    for r in d.itertuples():
        if r.etype != "return":
            out.append((np.nan, np.nan))
            continue
        s, ltf = 1 if r.side == "long" else -1, r.ladder.split(">")[1]
        if (ltf, s) not in mem:
            mem[ltf, s] = D.mirror(mk.bars(ltf), s)
        L, b, e = mem[ltf, s], int(r.break_i), int(r.i)
        if r.pattern in C.PATTERNS:                               # 首の線
            n = int(r.p_N)
            g = (L.h[int(r.p_N2)] - L.h[n]) / (int(r.p_N2) - n) if r.pattern == "IHS" else 0.0
        else:                                                     # 三角の上の辺
            n = int(r.q_h1)
            g = (L.h[int(r.q_h2)] - L.h[n]) / (int(r.q_h2) - n)
        u = np.arange(b + 1, e + 1)
        v = float(np.max(L.h[n] + g * (u - n) - L.l[u]))
        out.append((v / L.a[b], v / PIP))
    return d.assign(back_x=[a for a, _ in out], back_pips=[b for _, b in out])


def q6b(mk, d, span):
    big = d[(d.side == "long") & (d.etype == "return") & d.pattern.isin(C.PATTERNS)].copy()
    big = big[(big.i - big.break_i).between(3, 14) & ((big.entry - big.stop) > 0)]
    rows = pick(big, "back_x", (-0.35, 0.0, 0.35, 0.7, 1.15, 1.9))
    rows.sort(key=lambda r: r.back_x)
    firsts = [int(r.break_i) - 8 for r in rows]
    units = [mk.bars(r.ladder.split(">")[1]).a[int(r.break_i)] for r in rows]
    k = height(mk, rows, firsts, units)
    pngs = []
    for n, r in enumerate(rows, 1):
        L = mk.bars(r.ladder.split(">")[1])
        b, e, m = int(r.break_i), int(r.i), int(r.p_N)
        g = (L.h[int(r.p_N2)] - L.h[m]) / (int(r.p_N2) - m) if r.pattern == "IHS" else 0.0
        u = np.arange(b + 1, e + 1)
        deep = int(u[np.argmax(L.h[m] + g * (u - m) - L.l[u])])
        note = "線の手前で止まった" if r.back_x < -0.05 else "線にちょうど触れた" if r.back_x <= 0.05 else \
            f"線より下へ ふつうの足の{r.back_x:.1f}本ぶん"
        pngs.append(panel(mk, r, title(n, r), b - 8, k * L.a[b], mark=(b + 1, e), target=False, note=note,
                          extend=True, dot=(deep, L.l[deep])))
    sheet(OUT / "q6b_retest.png", head("抜けて戻ってから入る形。何番の深さまで入りますか？",
                                       "橙の点＝戻りで一番下がった所。青の点線＝抜けた線の先。1番＝浅い　6番＝深い"), pngs)
    ans = [(f"{n}番の深さまで(線より下へふつうの足の{r.back_x:.1f}本ぶんまで。負は線の手前)", d[(d.etype != "return") | (d.back_x <= r.back_x)])
           for n, r in enumerate(rows, 1)]
    ans.append(("深さは見ない", d))
    return ("q6b_retest.png", "何番の深さまで入りますか", "K43", f"戻りの入り {int((d.etype == 'return').sum())}件/{len(d)}件",
            [(k, len(x), per(x, span)) for k, x in ans],
            "資料 K43 は「深さはふつうの足の0.3〜1.0本ぶん」と書くが、どこから測るかは無い。ここでは線を通り越した分(AI)。"
            "斜めの線・三角の戻り(touch1・touch2)は変えていない。")


# ---------------------------------------------------------------- Q8 日足の山谷の大きさ

def daily_dirs(mk, d, k):
    st = mk.state("D", k)[0]
    end = mk.bars("D").end
    T = np.array([mk.bars(l.split(">")[1]).end[int(i)] for l, i in zip(d.ladder, d.i)])
    n = np.searchsorted(end, T, side="right")
    return st[n - 1]


def swing_panel(mk, n, k, number):
    b = mk.bars("D")
    a = n - 110
    fig = plt.figure(figsize=(M.W * 2, 3.3), dpi=M.DPI)
    ax = fig.add_axes([0.02, 0.03, 0.96, 0.83])
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#cccccc")
    x = np.arange(a, n)
    ax.vlines(x, b.l[a:n], b.h[a:n], color="#999999", lw=1.0)
    ax.vlines(x, np.minimum(b.o[a:n], b.c[a:n]), np.maximum(b.o[a:n], b.c[a:n]), color="#555555", lw=3.6)
    ph, pl = D.pivots(b.h, b.l, k)
    ph, pl = ph[ph + k <= n - 1], pl[pl + k <= n - 1]
    for ids, v in ((ph, b.h), (pl, b.l)):
        m = ids[ids >= a]
        ax.plot(m, v[m], "o", color=BLUE, ms=6)
    st, since = mk.state("D", k)
    now, flip = int(st[n - 1]), int(since[n - 1])
    ids, v = (pl, b.l) if now > 0 else (ph, b.h)
    ext = flip + int(np.argmax(b.h[flip:n]) if now > 0 else np.argmin(b.l[flip:n]))
    j = ids[ids < ext]
    if now and len(j):
        j = int(j[-1])
        ax.plot([j, n + 3], [v[j]] * 2, color=BLUE, lw=2.6)
    word, col, y0, y1 = ("上", GREEN, 0.3, 0.75) if now > 0 else ("下", RED, 0.75, 0.3)
    ax.annotate("", xy=(0.955, y1), xytext=(0.955, y0), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>", color=col, lw=5, mutation_scale=28))
    ax.set_xlim(a - 1, n + 14)
    size = {2: "小さい山と谷", 5: "中くらいの山と谷", 10: "大きい山と谷"}[k]
    fig.text(0.02, 0.975, f"{number}番　{size}（左右{k}本）→ 日足は{word}向き", fontsize=15, va="top", weight="bold", color=col)
    return M.png(fig)


def q8(mk, lists, span):
    states = {k: mk.state("D", k)[0] for k in KS}
    days = np.arange(int(np.searchsorted(mk.bars("D").end, np.datetime64(ML.START))), len(mk.bars("D").c))
    cand = [int(i) for i in days if states[5][i] and len({int(states[k][i]) for k in KS}) == 2
            and states[2][i] != states[10][i]]
    n = cand[len(cand) // 2] + 1                                     # 向きが分かれた日の、時刻順の真ん中
    sheet(OUT / "q8_swing.png", head("日足の向きは、どの大きさの山と谷で見ますか？（1〜3）",
                                     "同じ日の同じチャート。青い線を終値で抜けるまで同じ向き"),
          [swing_panel(mk, n, k, i) for i, k in enumerate(KS, 1)], cols=1)
    d = ML.counted(pd.concat([lists[m] for m in ML.METHODS], ignore_index=True))
    d = d[d.dir_H4 == np.where(d.side == "long", "上", "下")]
    s = np.where(d.side == "long", 1, -1)
    kept = {k: d[daily_dirs(mk, d, k) == s] for k in KS}
    changed = int(len(set(zip(kept[5].ladder, kept[5].time, kept[5].side))
                      ^ set(zip(kept[2].ladder, kept[2].time, kept[2].side))
                      | set(zip(kept[5].ladder, kept[5].time, kept[5].side))
                      ^ set(zip(kept[10].ladder, kept[10].time, kept[10].side))))
    print("Q8 day", str(mk.bars("D").t[n - 1])[:10], {k: int(states[k][n - 1]) for k in KS})
    return ("q8_swing.png", "日足の向きは、どの大きさの山と谷で見ますか", "K16(日足の分)", f"{changed}件(大きさを変えると入るかどうかが変わる入り)",
            [(f"{i}番(左右{k}本)", len(kept[k]), per(kept[k], span)) for i, k in enumerate(KS, 1)],
            "決まっている事: M166 で4時間足の「左右5本・押し安値を終値で割るまで同じ向き」の絵に「あってる」。左右10本は4時間足で"
            "逆に見えたので取り下げた。日足の絵では聞いていない。4時間足はここでは聞き直さず、左右5本のままで数えた。")


# ----------------------------------------------------------------

def main(m51):
    mk = D.Market()
    OUT.mkdir(parents=True, exist_ok=True)
    got = pd.read_pickle(Path(m51) / "core_rows_lists.pkl")
    all_ = pd.concat(got.values(), ignore_index=True)
    span = ML.span(mk)
    d = depths(mk, buildups(break_bar(mk, all_)))
    items = [q2(mk, all_, span), *q3(mk, d, span), q6(mk, d, span), q6b(mk, d, span),
             q8(mk, pd.read_pickle(Path(m51) / "mainline2_lists.pkl"), span)]
    seen = {  # 開いて目で見た判定(絵を作り直したら見直す)
        "q2_wall.png": "順は目で分かる。出せる。",
        "q3_body.png": "順は目で分かる。出せる。",
        "q3_wick.png": "順は目で分かる(2番のヒゲは小さい)。出せる。",
        "q6_buildup.png": "1番と6番、間の大きな差は分かるが、2番と3番、4番と5番の差は目では分かりにくい。3番は幅が狭くても一方向に"
                          "上がっていて、幅の狭さだけが「ため」かは怪しい。答えの1〜4番は回数がほとんど変わらない。",
        "q6b_retest.png": "1〜4番の順は分かる。5番と6番はほとんど同じに見える。3番から先は回数がほとんど変わらないので、後回しでよい。",
        "q8_swing.png": "向きの違いは一目で分かる。出せる。"}
    items = [(n, q, c, a, rows, f"{note} 目で見た判定: {seen[n]}") for n, q, c, a, rows, note in items]
    base = per(all_, span)
    md = ["# 所有者に聞く絵(round74)", "",
          f"本筋の入り {len(all_)}件(2022-02-11から)。今のまま: 大 {base[0]:.2f}/週、小5分 {base[1]:.2f}/日、小1分 {base[2]:.2f}/日。"
          "目標は大が週1回(M202)、小が1日数回(M200)。",
          "回数は、その答えだけを当てた時の数。勝ち負けは計算していない。絵は買いの場面(売りは上下を逆にする)。"
          "絵の場面は大きい波の入りから、測った値が目安に一番近い物を選んだ(選び方は AI)。", ""]
    for i, (name, q, core, affected, rows, note) in enumerate(items, 1):
        md += [f"## {i}. {name}", f"- 問い: {q}？", f"- 決まる行: {core}", f"- 影響する入り: {affected}", f"- {note}", "",
               table(rows), ""]
    md += ["## 線の引き方(Q9)は絵を作っていない",
           "所有者は M039 で「端の間20本以上・端を除くタッチ2回」、M042〜M048 で作りを選んでいる。まだ開いているのは、期間の長さ(K17)、"
           "1本だけか片側3本か(K18。M047 の作りと資料の行がぶつかる)、実体を切る線を捨てるか(K21)、どの2本を収束と呼び、どこで"
           "抜けたとするか(K25・K26)。"]
    (OUT / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1])
