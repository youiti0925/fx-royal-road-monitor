"""python -B cards94.py : drawing only. 8 trades of the registered shape D (2025-07-01..2026-12-18), drawn at random
from the registered list confirm_2025/tables/D_trades.csv (main shape, main reading, 64 trades) with
numpy default_rng(94).choice(64, 8, replace=False); shown in entry-time order. No trade is chosen or dropped by hand.
The grounds are re-derived with zone_year2/check/own.py (file unchanged). own.direction / own.detect get only extra
record lines (in memory) so the swing used and the wave points can be drawn; their outputs are asserted identical.
Every listed close / stop / target / pips is asserted equal. No other rule or variant. study_gate.py not passed."""
import gzip, inspect, io, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
sys.path.insert(0, str(RP / "zone_year2/check"))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image
import own
from own import PIP

matplotlib.rcParams["font.family"] = "IPAGothic"
OUT = RP.parent / "docs/research/round94"
GREEN, RED, BLUE, ORANGE, PURPLE, GRAY = "#1b7f37", "#c62828", "#1457c8", "#c77700", "#7b1fa2", "#666666"
FOOT = "観測専用 / READY通知不可 / 売買未使用"
JST = pd.Timedelta("9h")
DPI, FW = 200, 12.0          # 2400 px wide
CIRC = "①②③④⑤⑥⑦⑧⑨"
TFNAME = {"D": "日足", "H4": "4時間足", "H1": "1時間足", "M15": "15分足"}


# ---------------------------------------------------------------- data (same window as run_D.py run)
def load():
    parts = []
    for y in (2022, 2023, 2024, 2025, 2026):
        with gzip.open(own.ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt", encoding="utf-8-sig") as f:
            parts.append(pd.read_csv(io.StringIO(f.read())))
    m = pd.concat(parts)
    m["t"] = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    return m.sort_values("t").reset_index(drop=True)


def recorded(fn, reps):
    src = inspect.getsource(fn)
    for old, new in reps:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    env = dict(own.__dict__)
    exec(src, env)
    return env


dir_env = recorded(own.direction, [
    ("    s = 0; ext = 0; fl = 0\n", "    s = 0; ext = 0; fl = 0\n    used, exts, highs_n = {}, [], []\n"),
    ("if highs and c[i] > h[highs[-1]]: s, ext, fl = 1, i, i", "if highs and c[i] > h[highs[-1]]: s, ext, fl = 1, i, i; used[i] = highs[-1]"),
    ("elif lows and c[i] < l[lows[-1]]: s, ext, fl = -1, i, i", "elif lows and c[i] < l[lows[-1]]: s, ext, fl = -1, i, i; used[i] = lows[-1]"),
    ("s, ext, fl = -1, ext + int(np.argmin(l[ext:i+1])), i", "s, ext, fl = -1, ext + int(np.argmin(l[ext:i+1])), i; used[i] = d"),
    ("s, ext, fl = 1, ext + int(np.argmax(h[ext:i+1])), i", "s, ext, fl = 1, ext + int(np.argmax(h[ext:i+1])), i; used[i] = d"),
    ("        snap.append(len(lows))\n", "        snap.append(len(lows)); exts.append(ext); highs_n.append(len(highs))\n"),
    ("return st, flip, lows, snap", "return st, flip, lows, snap, used, exts, highs, highs_n")])
det_env = recorded(own.detect, [
    ('vis["bars"].append(dict(u=u,', 'vis["bars"].append(dict(q=q, ti=ti, j=int(j), forming=bool(formh > H["h"][top_h]), u=u,')])

M1 = load()
end = (M1.t.iloc[-1] + pd.Timedelta("1min")).ceil("D")
own.CUT = end
own.YEARS = {1: (pd.Timestamp("2025-07-01"), end)}
D = own.Data(M1)
vis = [v for htf in ("H4", "H1") for s in (1, -1) for v in det_env["detect"](D, htf, s)]
plain = own.all_visits(D)
assert len(vis) == len(plain) and all(a["u"] == b["u"] and len(a["bars"]) == len(b["bars"]) for a, b in zip(vis, plain))
rows = own.rows_for(vis, "E2", "s786")
walk = own.Walk(D)
byid = {id(v): v for v in vis}

L_ = pd.read_csv(RP / "confirm_2025/tables/D_trades.csv", parse_dates=["time", "exit_time"])
L_ = L_[(L_.row == "main") & L_.reading.str.startswith("main")].sort_values("time", kind="stable").reset_index(drop=True)
assert len(L_) == 64 and len(rows) == 64
PICK = sorted(int(i) for i in np.random.default_rng(94).choice(len(L_), 8, replace=False))

_cache = {}


def dirinfo(tf, s):
    if (tf, s) not in _cache:
        b = own.mirror(D.B[tf], s)
        r = dir_env["direction"](b)
        o = own.direction(b)
        assert np.array_equal(r[0], o[0]) and np.array_equal(r[1], o[1])
        _cache[tf, s] = r
    return _cache[tf, s]


def grounds(tf, s, u):
    """direction of frame tf (side s) at the close of 15m bar u: swing broken, breaking bar, level watched now."""
    st, flip, lows, snap, used, exts, highs, highs_n = dirinfo(tf, s)
    j = int(np.searchsorted(D.B[tf]["end"], D.B["M15"]["end"][u], side="right") - 1)
    assert st[j] == 1
    f = int(flip[j]); p = int(used[f])
    assert s * D.B[tf]["c"][f] > s * D.B[tf]["h" if s > 0 else "l"][p]
    watch = next((q for q in reversed(lows[:snap[j]]) if q < exts[j]), None)
    return dict(j=j, f=f, p=p, watch=watch)


# ---------------------------------------------------------------- drawing helpers
def jst(t):
    return pd.Timestamp(t) + JST


def md(t):
    x = jst(t); return f"{x.month}/{x.day}"


def mdy(t):
    x = jst(t); return f"{x.year}/{x.month}/{x.day}"


def mdhm(t):
    x = jst(t); return f"{x.month}/{x.day} {x:%H:%M}"


def fp(v):
    return f"{v:.3f}"


def candles(ax, tf, i0, i1):
    b = D.B[tf]
    o, h, l, c = (b[k][i0:i1 + 1] for k in "ohlc")
    n = i1 - i0 + 1
    x = np.arange(i0, i1 + 1)
    width_pt = ax.get_position().width * FW * 72
    body = max(0.5, min(9.0, width_pt / (n * 1.04) * 0.65))
    col = np.where(c >= o, "#8a8a8a", "#222222")
    ax.vlines(x, l, h, color="#999999", lw=max(0.4, min(1.0, body * 0.3)), zorder=2)
    top = np.maximum(np.maximum(o, c), np.minimum(o, c) + 0.004)
    ax.vlines(x, np.minimum(o, c), top, color=col, lw=body, zorder=3)
    for sp in ax.spines.values():
        sp.set_color("#bbbbbb")
    ax.set_xlim(i0 - n * 0.01 - 0.5, i1 + n * 0.02 + 0.5)
    ax.tick_params(labelsize=10, colors=GRAY, length=0)
    ticks = [int(round(v)) for v in np.linspace(i0 + n * 0.02, i1 - n * 0.03, 6)]
    ax.set_xticks(ticks)
    ax.set_xticklabels([(mdy(b["end"][k]) if tf == "D" else md(b["start"][k]) if tf == "H4" else mdhm(b["start"][k]))
                        for k in ticks])
    # holes in the data (more than 4 calendar days without a bar)
    gaps = [k for k in range(i0 + 1, i1 + 1) if b["start"][k] - b["end"][k - 1] > np.timedelta64(4, "D")]
    for gi, k in enumerate(gaps):
        ax.axvline(k - 0.5, color=PURPLE, lw=1.4, ls=(0, (2, 2)), zorder=1)
        ax.text(k - 0.5, 0.015 + 0.065 * (len(gaps) - 1 - gi), f" データ欠け {md(b['end'][k-1])}〜{md(b['start'][k])}", transform=ax.get_xaxis_transform(),
                color=PURPLE, fontsize=10, ha="left", va="bottom", zorder=8,
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.85))
    return gaps


def ylim(ax, tf, i0, i1, extra, pad=0.09):
    b = D.B[tf]
    lo = min(b["l"][i0:i1 + 1].min(), *extra); hi = max(b["h"][i0:i1 + 1].max(), *extra)
    r = hi - lo
    ax.set_ylim(lo - r * pad, hi + r * pad)


def margin(ax, items):
    """items: (anchor_x, anchor_y, text, colour). Labels in the right margin, pushed apart so they never overlap."""
    if not items: return
    y0, y1 = ax.get_ylim()
    h_in = ax.get_position().height * ax.figure.get_figheight()
    line = (y1 - y0) / h_in * (12.5 / 72) * 1.18        # one text line in data units
    it = sorted(items, key=lambda k: k[1])
    hs = [line * (k[2].count("\n") + 1) + line * 0.35 for k in it]
    pos = [k[1] - h / 2 for k, h in zip(it, hs)]
    for _ in range(3):
        floor = y0
        for i in range(len(it)):
            pos[i] = max(pos[i], floor); floor = pos[i] + hs[i]
        ceil = y1
        for i in range(len(it) - 1, -1, -1):
            pos[i] = min(pos[i], ceil - hs[i]); ceil = pos[i]
    tr = ax.get_yaxis_transform()
    for (xa, ya, text, col), p, h in zip(it, pos, hs):
        yc = p + h / 2
        x0, x1 = ax.get_xlim()
        fa = (xa - x0) / (x1 - x0)
        ax.plot([fa, 1.0, 1.025], [ya, yc, yc], transform=tr, color=col, lw=0.8, alpha=0.75, clip_on=False, zorder=4)
        ax.text(1.03, yc, text, transform=tr, color=col, fontsize=12.5, va="center", ha="left", clip_on=False,
                linespacing=1.15)


def tag(ax, x, y, text, col, dy, dx=0):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", ha="center",
                va="bottom" if dy > 0 else "top", fontsize=13, color=col, zorder=9,
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=col, lw=1.0),
                arrowprops=dict(arrowstyle="-", color=col, lw=1.0))


def arrow_word(s):
    return "上向き" if s > 0 else "下向き"


def dir_marks(ax, tf, s, g, num, i1):
    """draw why frame tf points the way it does. returns margin items."""
    b = D.B[tf]
    hk, lk = ("h", "l") if s > 0 else ("l", "h")
    peak, trough = ("山", "谷") if s > 0 else ("谷", "山")
    over, under = ("越えた", "割った") if s > 0 else ("割った", "越えた")
    p, f, w = g["p"], g["f"], g["watch"]
    lv = b[hk][p]
    ax.hlines(lv, p, f, color=BLUE, lw=2.4, zorder=5)
    ax.plot(p, lv, "v" if s > 0 else "^", color=BLUE, ms=10, zorder=6)
    ax.axvspan(f - 0.6, f + 0.6, color=ORANGE, alpha=0.3, zorder=1)
    ax.plot(f, b["c"][f], "o", ms=9, mfc="none", mec=ORANGE, mew=2.2, zorder=6)
    tag(ax, p, lv, f"{num}{peak}", BLUE, 16 if s > 0 else -16)
    tag(ax, f, b["l"][f] if s > 0 else b["h"][f], f"{num}{over}足", ORANGE, -38 if s > 0 else 38, -34)
    when = mdy if tf == "D" else mdhm
    stamp = b["end"] if tf == "D" else b["start"]
    items = [(f, lv, f"{num}{peak} {fp(lv)}\n（{when(stamp[p])}の足）", BLUE),
             (f, b["c"][f], f"{num}{when(stamp[f])}の足が\n終値 {fp(b['c'][f])} で{over}\n→ {TFNAME[tf]}は{arrow_word(s)}", ORANGE)]
    if w is not None:
        wl = b[lk][w]
        ax.hlines(wl, w, i1, color=GRAY, lw=1.6, ls="--", zorder=4)
        ax.plot(w, wl, "^" if s > 0 else "v", color=GRAY, ms=8, zorder=6)
        items.append((i1, wl, f"{num}{trough} {fp(wl)}\n終値で{under}ら向きが変わる\n（まだ{'割っていない' if s > 0 else '越えていない'}）", GRAY))
    return items


def panel_dir(ax, tf, s, g, u, num, span):
    b = D.B[tf]
    i1 = g["j"]
    first = min(x for x in (g["p"], g["f"], g["watch"]) if x is not None)
    i0 = max(0, min(i1 - span + 1, first - 8))
    ax.set_xlim(i0, i1)
    gaps = candles(ax, tf, i0, i1)
    hk, lk = ("h", "l") if s > 0 else ("l", "h")
    lv = [b[hk][g["p"]]] + ([b[lk][g["watch"]]] if g["watch"] is not None else [])
    ylim(ax, tf, i0, i1, lv, 0.2)
    return i0, i1, dir_marks(ax, tf, s, g, num, i1), gaps


def stale(tf, i1, u):
    last = D.B[tf]["end"][i1]
    days = int((D.B["M15"]["end"][u] - last) / np.timedelta64(1, "D"))
    return f"※この絵の最後の足は{md(last)}。入った日の{days}日前まで。\nその後はデータ欠け" if days > 4 else ""


def note(ax, text):
    if text:
        ax.text(0.015, 0.97, text, transform=ax.transAxes, fontsize=13, color=PURPLE, va="top", zorder=9,
                bbox=dict(boxstyle="square,pad=0.3", fc="white", ec=PURPLE))


def no_gap_near(j0, j1, ti):
    """True when a data hole line sits just right of bar ti (move the tag left of it)."""
    st, en = D.B["M15"]["start"], D.B["M15"]["end"]
    return any(st[k] - en[k - 1] > np.timedelta64(4, "D") for k in range(ti + 1, min(j1, ti + (j1 - j0) // 10) + 1))


def m15_at(t):
    return int(np.searchsorted(D.B["M15"]["start"], np.datetime64(t)))


# ---------------------------------------------------------------- one card
def card(no, k):
    r = L_.iloc[k]
    m = rows[(rows.time == r.time) & (rows.s == r.s) & (rows.htf == r.htf)]
    assert len(m) == 1
    m = m.iloc[0]
    for a in ("close", "stop", "target", "wstart", "wtop"):
        assert abs(m[a] - r[a]) < 1e-3, a
    w = walk.one(m.time, m.s, m.stop, m.target, delay=1)
    assert abs(w["pips"] - 0.5 - r.pips) < 1e-3 and w["res"] == r.res and w["exit_time"] == r.exit_time
    v = byid[m.visit]
    s, htf, u, tu = int(m.s), m.htf, int(m.u), int(v["u"])
    x = next(b for b in v["bars"] if b["u"] == u)
    touch = v["bars"][0]; assert touch["u"] == tu
    M = D.B["M15"]; W_ = D.B[htf]
    a, z = s * x["a"], s * x["z"]
    half = z - 0.5 * (z - a)
    deep = z - 0.786 * (z - a)
    A = M["a"][u]
    Lv = deep - s * 0.5 * A
    C = M["c"][u]
    stop, target, entry = float(m.stop), float(m.target), float(w["entry"])
    assert abs(C - m.close) < 1e-6 and abs(C - s * 1.5 * s * (C - Lv) - stop) < 1e-6 and abs(C + 0.2 * (z - C) - target) < 1e-6
    q, ti = int(x["q"]), int(x["ti"])
    lo_k, hi_k = ("l", "h") if s > 0 else ("h", "l")
    assert abs(W_[lo_k][q] - a) < 1e-9 and abs(M[hi_k][ti] - z) < 1e-9
    xa0, xa1 = m15_at(W_["start"][q]), m15_at(W_["end"][q])
    ai = xa0 + int(np.argmin(s * M[lo_k][xa0:xa1]))
    ei = m15_at(w["exit_time"] - pd.Timedelta("15min") + pd.Timedelta("1s"))
    ei = min(ei, len(M["c"]) - 1)
    # touch used the lines as they were at the touch bar
    ta, tz = s * touch["a"], s * touch["z"]
    thalf = tz - 0.5 * (tz - ta)
    assert s * M[lo_k][tu] <= s * thalf + 1e-9
    early = [i for i in range(ti + 1, tu) if s * M[lo_k][i] <= s * half]
    after_touch = range(tu, u + 1)
    broke_L = any(s * M[lo_k][i] < s * Lv for i in after_touch)
    broke_a = any(s * M[lo_k][i] < s * a for i in after_touch)

    htfs = [htf, "H4", "D"] if htf == "H1" else ["H4", "D"]
    G = {tf: grounds(tf, s, u) for tf in htfs}

    side = "買い" if s > 0 else "売り"
    peak, trough = ("高値", "安値") if s > 0 else ("安値", "高値")
    candle = "陽線" if s > 0 else "陰線"
    res = "利確で終わり" if r.res == "target" else "損切りで終わり"
    pips = float(r.pips)
    yen = int(round(pips * 100))
    sign = "+" if pips > 0 else "−"
    result = f"{res} {sign}{abs(pips):.1f} pips（{sign}{abs(yen):,}円）"
    sp = abs(entry - stop) / PIP
    tp = abs(target - entry) / PIP

    heights = [("t", 1.25), ("p1", 5.0), ("p2", 5.0)] + ([("ph", 4.6)] if htf == "H1" else []) + [("p3", 7.2), ("p4", 5.6), ("list", 5.6), ("f", 0.55)]
    FH = sum(h for _, h in heights) + 0.5 * 6
    fig = plt.figure(figsize=(FW, FH), dpi=DPI)
    box, y = {}, FH
    for name, h in heights:
        y -= h
        box[name] = (y / FH, h / FH)
        if name.startswith("p"): y -= 0.5

    def axes(name):
        b0, h = box[name]
        return fig.add_axes([0.065, b0, 0.665, h - 0.42 / FH])

    def head(ax, text):
        ax.text(-0.06, 1.0 + 0.09 / (ax.get_position().height * FH), text, transform=ax.transAxes, fontsize=17,
                va="bottom", ha="left", color="black")

    top = 1 - 0.2 / FH
    fig.text(0.02, top, f"{no}番　{side}　{mdy(m.time)} {jst(m.time):%H:%M}（日本時間）", fontsize=27, va="top")
    fig.text(0.02, top - 0.55 / FH, result, fontsize=24, va="top", color=GREEN if pips > 0 else RED)

    # ① daily
    ax = axes("p1")
    i0, i1, items, g1 = panel_dir(ax, "D", s, G["D"], u, "①", 130)
    head(ax, f"① 日足：{arrow_word(s)}の理由（日付は、その日の足が終わった日本の朝）")
    note(ax, stale("D", i1, u))
    margin(ax, items)

    # ② H4 (+ wave if H4)
    ax = axes("p2")
    i0, i1, items, g2 = panel_dir(ax, "H4", s, G["H4"], u, "②", 180)
    if htf == "H4":
        hq = q
        he = int(np.searchsorted(W_["start"], M["start"][ti], side="right") - 1)
        if hq < i0 or he < i0:
            i0 = max(0, min(hq, he) - 8); ax.cla(); candles(ax, "H4", i0, i1)
            ylim(ax, "H4", i0, i1, [G["H4"] and D.B["H4"]["h" if s > 0 else "l"][G["H4"]["p"]], a, z], 0.14)
            items = dir_marks(ax, "H4", s, G["H4"], "②", i1)
        xe = he if he <= i1 else i1 + 1
        ax.plot([hq, xe], [a, z], color=PURPLE, lw=4.5, alpha=0.65, zorder=5, solid_capstyle="round")
        ax.plot([hq, xe], [a, z], "o", color=PURPLE, ms=9, zorder=6)
        if xe > i1: ax.set_xlim(right=i1 + max(3, (i1 - i0) * 0.03))
        items += [(hq, a, f"③波の始まり {fp(a)}", PURPLE), (xe, z, f"③波の端（前の{peak}）{fp(z)}", PURPLE)]
    head(ax, f"② 4時間足：{arrow_word(s)}の理由" + ("　＋ ③4時間足の波（紫の太い線）" if htf == "H4" else ""))
    note(ax, stale("H4", i1, u))
    margin(ax, items)

    # ③ reason for H1 direction
    if htf == "H1":
        ax = axes("ph")
        i0, i1, items, gh = panel_dir(ax, "H1", s, G["H1"], u, "③", 170)
        head(ax, f"③ 1時間足：波を見る足が{arrow_word(s)}の理由")
        margin(ax, items)

    # ③-⑨ the 15m picture
    ax = axes("p3")
    j0 = max(0, min(ai, ti, tu) - max(16, (u - min(ai, ti)) // 12))
    j1 = min(len(M["c"]) - 1, max(ei, u) + max(8, (ei - j0) // 25))
    candles(ax, "M15", j0, j1)
    ylim(ax, "M15", j0, j1, [a, z, half, deep, Lv, stop, target], 0.08)
    ax.plot([ai, ti], [a, z], color=PURPLE, lw=4.5, alpha=0.65, zorder=4, solid_capstyle="round")
    ax.plot([ai, ti], [a, z], "o", color=PURPLE, ms=9, zorder=6)
    ax.hlines(half, ti, u, color=BLUE, lw=2.0, zorder=5)
    ax.hlines(deep, ti, u, color=ORANGE, lw=1.6, ls="--", zorder=5)
    ax.hlines(Lv, ti, u, color=ORANGE, lw=2.2, zorder=5)
    ax.hlines(stop, u, ei, color=RED, lw=2.6, zorder=5)
    ax.hlines(target, u, ei, color=GREEN, lw=2.6, zorder=5)
    ax.plot(tu, M[lo_k][tu], "o", ms=13, mfc="none", mec=BLUE, mew=2.4, zorder=7)
    ax.plot(u - 1.2, entry, ">", color="black", ms=10, zorder=8)
    ep = target if r.res == "target" else stop
    ax.plot(ei, ep, "X", ms=15, color=GREEN if r.res == "target" else RED, mec="white", zorder=9)
    tag(ax, ai, a, "③始まり", PURPLE, -18 if s > 0 else 18)
    tag(ax, ti, z, "③端", PURPLE, 18 if s > 0 else -18, -34 if no_gap_near(j0, j1, ti) else 0)
    head(ax, f"③〜⑨ 15分足：{TFNAME[htf]}の波 → 半分の線 → 入る → 終わり")
    margin(ax, [(ti, z, f"③波の端（前の{peak}）\n{fp(z)}　{mdhm(M['start'][ti])}", PURPLE),
                (ai, a, f"③波の始まり {fp(a)}\n{mdhm(M['start'][ai])}", PURPLE),
                (u, half, f"④半分の線 {fp(half)}", BLUE),
                (tu, M[lo_k][tu], f"④最初に触れた足（青丸）\n{mdhm(M['start'][tu])}", BLUE),
                (u, deep, f"⑤78.6%の線 {fp(deep)}", ORANGE),
                (u, Lv, f"⑤線L {fp(Lv)}", ORANGE),
                (u, entry, f"⑥入る {fp(entry)}", "black"),
                (ei, stop, f"⑦損切り {fp(stop)}\n（{sp:.1f} pips先）", RED),
                (ei, target, f"⑧利確 {fp(target)}\n（{tp:.1f} pips先）", GREEN),
                (ei, ep, f"⑨×印で終わり {mdhm(w['exit_time'])}\n{sign}{abs(pips):.1f} pips", GREEN if pips > 0 else RED)])

    # zoom on the entry
    ax = axes("p4")
    k0 = max(0, min(tu - 6, u - 24))
    k0 = max(k0, u - 90)
    k1 = min(len(M["c"]) - 1, u + max(10, (u - k0) // 4))
    if ei <= u + 40: k1 = max(k1, ei + 3)
    candles(ax, "M15", k0, k1)
    near = [half, Lv, entry, target]
    lo_, hi_ = min(M["l"][k0:k1 + 1].min(), *near), max(M["h"][k0:k1 + 1].max(), *near)
    show_stop = abs(stop - entry) < (hi_ - lo_) * 1.2
    ylim(ax, "M15", k0, k1, near + ([stop] if show_stop else []), 0.16)
    y0, y1 = ax.get_ylim()
    ax.hlines(half, max(k0, ti), u, color=BLUE, lw=2.0, zorder=5)
    if y0 < deep < y1: ax.hlines(deep, max(k0, ti), u, color=ORANGE, lw=1.6, ls="--", zorder=5)
    ax.hlines(Lv, max(k0, ti), u, color=ORANGE, lw=2.2, zorder=5)
    ax.hlines(target, u, min(k1, ei), color=GREEN, lw=2.6, zorder=5)
    if show_stop: ax.hlines(stop, u, min(k1, ei), color=RED, lw=2.6, zorder=5)
    ax.axvspan(u - 0.5, u + 0.5, color=ORANGE, alpha=0.25, zorder=1)
    ax.plot(u + 0.75, entry, "<", color="black", ms=10, zorder=8)
    items = [(u, half, f"④半分の線 {fp(half)}", BLUE), (u, Lv, f"⑤線L {fp(Lv)}", ORANGE),
             (u + 0.75, entry, f"⑥入る値段 {fp(entry)}", "black"),
             (min(k1, ei), target, f"⑧利確 {fp(target)}", GREEN)]
    if y0 < deep < y1: items.append((u, deep, f"⑤78.6% {fp(deep)}", ORANGE))
    items.append((min(k1, ei), stop, f"⑦損切り {fp(stop)}", RED) if show_stop else
                 (u, y0 if s > 0 else y1, f"⑦損切り {fp(stop)}\n（この絵の{'下' if s > 0 else '上'}の外）", RED))
    if k0 <= tu <= k1:
        ax.plot(tu, M[lo_k][tu], "o", ms=14, mfc="none", mec=BLUE, mew=2.4, zorder=7)
        tag(ax, tu, M[lo_k][tu], "④触れた", BLUE, -20 if s > 0 else 20)
    if k0 <= ei <= k1:
        ax.plot(ei, ep, "X", ms=15, color=GREEN if r.res == "target" else RED, mec="white", zorder=9)
    tag(ax, u, M["h"][u] if s > 0 else M["l"][u], f"⑥この{candle}で入る", "black", 62 if s > 0 else -62)
    head(ax, "⑥の拡大：入る所（薄い灰色の足＝上げ、黒い足＝下げ）")
    margin(ax, items)

    # list
    g = G["D"]; h4 = G["H4"]
    hk = "h" if s > 0 else "l"
    over = "越えた" if s > 0 else "割った"
    pk = "山" if s > 0 else "谷"

    def why(tf, gg, fmt):
        b = D.B[tf]; st_ = b["end"] if tf == "D" else b["start"]
        return f"{fmt(st_[gg['f']])}の足の終値 {fp(b['c'][gg['f']])} が、{fmt(st_[gg['p']])}の{pk} {fp(b[hk][gg['p']])} を{over} → {arrow_word(s)}"

    wave3 = (f"③ {TFNAME[htf]}の波。始まり {fp(a)}（{mdhm(M['start'][ai])}）→ 端の{peak} {fp(z)}（{mdhm(M['start'][ti])}）。")
    wave3b = ("　 波を見る足の向きの理由：" + ("上の③の絵（" + why("H1", G["H1"], mdhm) + "）" if htf == "H1" else "②と同じ。"))
    t4 = f"④ 半分の線 {fp(half)} に、{mdhm(M['start'][tu])}の足が最初に触れた。"
    if abs(thalf - half) > 0.0005:
        t4 += f"（触れた時の半分の線は {fp(thalf)}。後で線が動いた）"
    t4b = None
    if early:
        t4b = f"　 （その前の{len(early)}本も半分の線まで来ていたが、プログラムがまだ数えていなかった）"
    jump = (entry - C) / PIP
    t6 = f"　 （合図の終値 {fp(C)} から、1分で {abs(jump):.1f} pips 動いた値段で入った）" if abs(jump) > 3 else None
    lines = [f"① 日足：{why('D', g, mdy)}",
             f"② 4時間足：{why('H4', h4, mdhm)}",
             wave3, wave3b, t4, t4b,
             f"⑤ 78.6%の線は {fp(deep)}。線L {fp(Lv)} は、そこから15分足のふだんの値幅の半分（{0.5*A/PIP:.1f} pips）だけ外。",
             f"⑥ 触れた後、最初に、前の足より{'上' if s > 0 else '下'}で終わった{candle}（終値 {fp(C)}）。{mdhm(m.time)}、1分後の {fp(entry)} で{side}。", t6,
             f"⑦ 損切り {fp(stop)}：入った値段から {sp:.1f} pips先（合図の終値から線Lまでの幅の1.5倍の所）。",
             f"⑧ 利確 {fp(target)}：入った値段から {tp:.1f} pips先（合図の終値から波の端までの2割の所）。",
             f"⑨ {mdhm(w['exit_time'])} に{res}。{sign}{abs(pips):.1f} pips ＝ {sign}{abs(yen):,}円（1万通貨、費用0.5pips込み）。"]
    b0, h = box["list"]
    yy = b0 + h - 0.05 / FH
    size = 15.0
    texts = []
    for line in filter(None, lines):
        t = fig.text(0.02, yy, line, fontsize=size, va="top")
        texts.append(t)
        yy -= 0.44 / FH
    fig.canvas.draw()
    W_px = fig.get_figwidth() * DPI
    for t in texts:                      # shrink any line that would leave the page
        while t.get_window_extent().x1 > W_px * 0.99:
            t.set_fontsize(t.get_fontsize() - 0.25)
    fig.text(0.5, box["f"][0] + box["f"][1] * 0.35, FOOT, fontsize=16, color="white", ha="center", va="center",
             bbox=dict(boxstyle="square,pad=0.5", fc="#555555", ec="none"))
    path = OUT / f"card_{no:02d}.png"
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    Image.open(path).convert("RGB").quantize(colors=256, dither=Image.Dither.NONE).save(path, optimize=True)
    facts = dict(card=no, row=int(k), side=side, htf=htf, time_jst=f"{mdy(m.time)} {jst(m.time):%H:%M}", res=r.res, pips=round(pips, 1),
                 stop_pips=round(sp, 1), target_pips=round(tp, 1), forming=x["forming"], start_after_end=bool(ai > ti),
                 early_half=len(early), broke_L=broke_L, broke_start=broke_a, bars_touch_to_entry=u - tu,
                 body_pips=round(abs(C - M["o"][u]) / PIP, 1), hold_h=round((w["exit_time"] - m.time).total_seconds() / 3600, 1),
                 flip_age_days={tf: int((D.B["M15"]["end"][u] - D.B[tf]["end"][G[tf]["f"]]) / np.timedelta64(1, "D")) for tf in G},
                 kb=path.stat().st_size // 1024, px=Image.open(path).size)
    print(facts)
    return path


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    print("seed 94, registered rows (0-based, entry-time order):", PICK)
    paths = [card(n + 1, k) for n, k in enumerate(PICK)]
    ims = [Image.open(p).convert("RGB") for p in paths]
    cw = 600
    th = [im.resize((cw, round(im.height * cw / im.width)), Image.Resampling.LANCZOS) for im in ims]
    ch = max(t.height for t in th)
    sheet = Image.new("RGB", (cw * 4 + 50, ch * 2 + 30), "#888888")
    for i, t in enumerate(th):
        sheet.paste(t, (10 + (i % 4) * (cw + 10), 10 + (i // 4) * (ch + 10)))
    sheet.quantize(colors=256, dither=Image.Dither.NONE).save(OUT / "index.png", optimize=True)
    print("index", sheet.size, (OUT / "index.png").stat().st_size // 1024, "KB")
