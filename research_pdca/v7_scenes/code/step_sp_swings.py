"""実験。観測専用 / 売買未使用。手順 SP: 山と谷の見本(K13 の「見本の絵に、使った山と谷の印と名前」)。
場面は主の中から、read.shape_info の答えが 上げ・下げ・行ったり来たり になる物を sha256(番号) の小さい順の 1 番目で選ぶ。
使う足は 2022-02-11〜2024-01-31。入る時刻より前の 1 分足だけで足を作る。勝ち負けは読まない。
python3 -B step_sp_swings.py H4|M15 出力.png"""
import hashlib
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "v7_reading" / "code"))
import read                                                   # noqa: E402
from read import v5, np, pd                                   # noqa: E402
sys.path.insert(0, str(HERE / "code"))
from step_sp_notes import note                                # noqa: E402
import matplotlib; matplotlib.use("Agg")                      # noqa: E402,E702
import matplotlib.pyplot as plt                               # noqa: E402
from matplotlib import font_manager                           # noqa: E402

gen, own, JST = v5.v4.upper.gen, v5.v4.own, pd.Timedelta("9h")
font_manager.fontManager.addfont("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"
NG = set("X3106 X1188 X6603 X1995 X0288 X6352 X3330 X3744 R1508 X3048 X2883 X2023 X1815 R0832 R2046 X4798 R0896 X3318 BL0042 BL0187".split())
NAME = {1: "上げ", -1: "下げ", 0: "行ったり来たり"}
GREEN, RED = "#0a7d0a", "#c00000"


def bars(m1, tf, T):
    """T より前の 1 分足だけで作った足。最後の足は作りかけの事がある。"""
    m = m1[m1.t < T]
    b = own.bars(m, tf)
    x = pd.DataFrame(dict(end=pd.DatetimeIndex(b["end"]), **{k: b[k] for k in "ohlc"}))
    if tf == "H4":
        ny = pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York")
        x = x[~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))].reset_index(drop=True)
    return x


def data(x, tf):
    d = read.D({tf: tuple(x[k].values.astype(float) for k in "ohlc")}, {tf: x.end.values.astype("datetime64[ns]")}, {})
    return d


def judge(m1_all, tf, T):
    """場面の時刻 T の答え。閉じた足だけ。"""
    x = bars(m1_all, tf, T)
    closed = x[x.end <= T].reset_index(drop=True)
    d = data(closed, tf)
    s, broke = read.shape_info(d, np.datetime64(T, "ns"), tf)
    return s, broke, closed, x[x.end > T], d


def answers(tf, S):
    """sha256 の小さい順に当て、3 つの答えの 1 番目を返す。足は全期間で 1 回作り、閉じた足だけで読む(後で場面ごとに作り直して確かめる)。"""
    full = bars(M1, tf, pd.Timestamp("2024-02-01"))
    d = data(full, tf)
    got = {}
    for sid, T in S:
        s, _ = read.shape_info(d, np.datetime64(T, "ns"), tf)
        if s not in got:
            got[s] = (sid, T)
        if len(got) == 3:
            break
    return got


def word(a):
    return {1: "高い", -1: "安い", 0: "同じ高さ"}[a]


def place(ax, todo, candles, right):
    """字の置き場を順に試し、ほかの字・丸・「入る時」の線・枠に重ならず、足にかかる数が一番少ない所に置く。"""
    ax.figure.canvas.draw()
    R = ax.figure.canvas.get_renderer()
    tr = ax.transData.transform
    box = matplotlib.transforms.Bbox
    inside = ax.get_window_extent(R)
    bars_ = [box([[tr((x, lo))[0] - 3, tr((x, lo))[1]], [tr((x, hi))[0] + 3, tr((x, hi))[1]]]) for x, lo, hi in candles]
    rings = [box([[tr((x, y))[0] - 7, tr((x, y))[1] - 7], [tr((x, y))[0] + 7, tr((x, y))[1] + 7]]) for x, y, _, _ in todo]
    xline = tr((right, 0))[0]
    placed, leaders = [], []
    px = ax.figure.dpi / 72
    for j, (x, y, text, kind) in enumerate(todo):
        me = tr((x, y))
        near = [tr((a, b)) for m, (a, b, _, k2) in enumerate(todo) if m != j and k2 == kind and abs(tr((a, b))[0] - me[0]) < 90]
        older = j % 2 == 0                                   # todo は 前の山, 後の山, 前の谷, 後の谷 の順
        best = None
        for dy in (19, 34, 49, 66, 84, 102):
            for dx, ha in ((0, "center"), (0, "right"), (0, "left"), (-8, "right"), (8, "left"), (-20, "right"), (20, "left"), (-45, "right"), (45, "left"), (-90, "right"), (90, "left")):
                if near and older and dx >= 0:               # 2 つが近い時、前の方の字は左へ
                    continue
                t = ax.annotate(text, (x, y), xytext=(dx, dy * kind), textcoords="offset points", ha=ha,
                                va="bottom" if kind > 0 else "top", fontsize=11, color="#1040c0" if kind > 0 else "#a05000")
                e = t.get_window_extent(R).expanded(1.03, 1.15)
                seg = [(me[0] + dx * px * f, me[1] + dy * kind * px * f) for f in np.linspace(0, 1, 60)]
                bad = sum(e.overlaps(o) for o in placed + rings) * 1000
                bad += 1000 * (e.x0 < xline + 3 and e.x1 > xline - 3)
                bad += 1000 * (e.x0 < inside.x0 + 2 or e.x1 > inside.x1 - 2 or e.y0 < inside.y0 + 2 or e.y1 > inside.y1 - 2)
                bad += 1000 * any(np.hypot(u - o[0], v - o[1]) < 9 for u, v in seg for o in near)     # 引き出し線がほかの丸を通らない
                bad += 1000 * any(o.expanded(.97, .7).contains(u, v) for u, v in seg for o in placed)                  # ほかの字を通らない
                bad += 1000 * any(e.contains(u, v) for other in leaders for u, v in other)
                score = bad + 10 * sum(e.overlaps(o) for o in bars_) + dy * .1 + abs(dx) * .05
                t.remove()
                if best is None or score < best[0]:
                    best = (score, dx, dy, ha, e, bad, seg)
        _, dx, dy, ha, e, bad, seg = best
        assert bad == 0, ("字が重なる", text)
        placed.append(e)
        leaders.append(seg)
        ax.annotate(text, (x, y), xytext=(dx, dy * kind), textcoords="offset points", ha=ha,
                    va="bottom" if kind > 0 else "top", fontsize=11, color="#1040c0" if kind > 0 else "#a05000",
                    arrowprops=dict(arrowstyle="-", lw=.7, color="#888", shrinkA=0, shrinkB=6))


def draw(ax, txt, tf, sid, T, want):
    s, broke, x, forming, d = judge(M1, tf, T)
    assert s == want, (sid, s, want)
    n = len(x); o, h, l, c = d.arr[tf]; k = read.WING[tf]
    P = [sorted(q for q in side if q + k <= n - 1) for side in read.pivots(d, tf)]
    used = [P[0][-2:], P[1][-2:]]
    a = max(0, min(n - 80, min(used[0][0], used[1][0]) - 5))
    i = np.arange(a, n); X = i - a
    col = np.where(c[i] >= o[i], GREEN, RED)
    rng = h[i].max() - l[i].min()
    ax.vlines(X, l[i], h[i], color=col, lw=.9)
    ax.bar(X, np.maximum(np.abs(c[i] - o[i]), rng * .002), bottom=np.minimum(o[i], c[i]), color=col, width=.65)
    last = n - a
    for r in forming.itertuples():                           # 作りかけの足(数え方には入れない)。薄く
        cc = GREEN if r.c >= r.o else RED
        ax.vlines(last, r.l, r.h, color=cc, lw=.9, alpha=.35)
        ax.bar(last, max(abs(r.c - r.o), rng * .002), bottom=min(r.o, r.c), color=cc, width=.65, alpha=.35)
        last += 1
    right = last - .4
    ax.axvline(right, color="#555", lw=.8, ls="--")
    lo, hi = l[i].min() - rng * .3, h[i].max() + rng * .3
    ax.set_xlim(-6, right + 6); ax.set_ylim(lo, hi)
    ax.text(right + .6, lo + rng * .03, "入る時", fontsize=10, color="#555", rotation=90, va="bottom")
    info, todo = [], []
    for side, (kind, arr, name) in enumerate(((1, h, "山"), (-1, l, "谷"))):
        off = rng * .012 * kind
        for q in P[side]:
            if q >= a and q not in used[side]:
                ax.plot(q - a, arr[q], "o", ms=3, color="#333")
        q0, q1 = used[side]
        st = read.step(arr[q0], arr[q1])
        labs = (f"前の{name}", "前と同じ高さの" + name if st == 0 else f"前より{word(st)}{name}")
        for j2, (q, lab) in enumerate(zip((q0, q1), labs)):
            ax.plot(q - a, arr[q], "o", ms=11, mfc="none", mec="#1040c0" if kind > 0 else "#a05000", mew=1.8)
            todo.append((q - a, float(arr[q]), f"{lab} {arr[q]:.3f}", kind))
            info.append((lab, str(x.end.iat[q] + JST)[:16], round(float(arr[q]), 3)))
        info.append(st)
    sh, sl = info[2], info[5]
    if broke:
        t = pd.Timestamp(broke["t"]) + JST
        what = "谷" if broke["dir"] > 0 else "山"
        line = (f"山も谷も前より{word(broke['dir'])}が、\nその後 終値が最後の{what}\n{broke['px']:.3f} を{'下' if broke['dir'] > 0 else '上'}に抜けた\n"
                f"({t:%m/%d %H:%M} の足)\n→ 行ったり来たり")
        j = int(np.flatnonzero(x.end.values == np.datetime64(broke["t"]))[0])
        ax.hlines(broke["px"], (used[1 if broke["dir"] > 0 else 0][1]) - a, n - 1 - a, color="#777", lw=.9, ls=":")
        if j >= a:
            ax.plot(j - a, c[j], "x", ms=10, color="#000", mew=1.8)
    elif sh == sl and sh:
        line = f"山も谷も前より{word(sh)}\n→ {NAME[s]}"
    else:
        f = lambda v: "前と同じ高さ" if v == 0 else "前より" + word(v)
        line = f"山は{f(sh)}、\n谷は{f(sl)}\n→ {NAME[s]}"
    candles = [(q - a, l[q], h[q]) for q in i] + [(n - a + j, r.l, r.h) for j, r in enumerate(forming.itertuples())]
    place(ax, todo, candles, right)
    step = max(1, len(X) // 8)
    ax.set_xticks(X[::step])
    ax.set_xticklabels([(t + JST).strftime("%m/%d %H:%M") for t in x.end.iloc[i][::step]], fontsize=9)
    ax.grid(alpha=.2)
    now = pd.Timestamp(T) + JST
    ax.set_title(f"{NAME[s]}の見本  場面 {sid}  {'4時間足' if tf == 'H4' else '15分足'}  入る時 {now:%Y/%m/%d %H:%M}(日本時間)\n{note(sid)}", fontsize=13, loc="left")
    txt.axis("off")
    txt.text(0, .6, line, fontsize=14, va="center", transform=txt.transAxes, linespacing=1.6)
    print(sid, tf, "T_jst", str(now)[:16], NAME[s], "broke", broke, "本数", len(X))
    for v in info:
        print("   ", v)


def main(tf, out):
    t = pd.read_csv(HERE / "tables/step_dw7_main.csv.gz", comment="#", usecols=["id", "入る時刻_utc", "組_合わせ"], dtype=str)
    t = t[(t["組_合わせ"] == "主") & ~t.id.str.replace("_cf", "").isin(NG)]
    S = sorted(((r.id, pd.Timestamp(r.入る時刻_utc)) for r in t.itertuples()), key=lambda v: hashlib.sha256(v[0].encode()).hexdigest())
    got = answers(tf, S)
    fig, ax = plt.subplots(3, 2, figsize=(15, 15), dpi=72, gridspec_kw=dict(width_ratios=[4.2, 1]))
    fig.subplots_adjust(left=.035, right=.99, top=.955, bottom=.045, hspace=.24, wspace=.02)
    for row, want in enumerate((1, -1, 0)):
        draw(ax[row][0], ax[row][1], tf, *got[want], want)
    fig.text(.01, .006, "丸=答えに使った山2つ・谷2つ  黒い小さい点=使っていない山谷  緑=上げの足・赤=下げの足  薄い足=作りかけ(数えない)  "
             f"右の{read.WING[tf]}本までは山谷がまだ決まらない  時刻は日本時間の足の終わり", fontsize=11)
    assert not Path(out).exists(), out
    fig.savefig(out, dpi=72)


if __name__ == "__main__":
    M1 = gen.load_m1()
    assert M1.t.min() >= pd.Timestamp("2022-02-11") and M1.t.max() < pd.Timestamp("2024-02-01")
    main(sys.argv[1], sys.argv[2])
