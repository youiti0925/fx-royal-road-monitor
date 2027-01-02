"""実験。観測専用 / READY通知不可 / 売買未使用。手順SP: 型の見本(CORE K39 の check)。勝ち負けは読まない。
型ごとに、主の場面で K38・K39 が○の場面を sha256(番号) の小さい順に並べた 1 番目(最後の20場面は除く)を描く。
点はプログラムの理由の文(step_fs13_cols の K38_理由)の時刻と値段。足は 2022-02-11〜2024-01-31 だけ。入る時刻より後の足は描かない。
    python3 -B step_sp_shapes.py"""
import gzip
import hashlib
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "v7_reading/code"))
import read  # noqa: E402
sys.path.insert(0, str(HERE / "code"))
from step_sp_notes import note  # noqa: E402

plt.rcParams["font.family"] = ["IPAGothic"]
plt.rcParams["axes.unicode_minus"] = False
HELD = set("X3106 X1188 X6603 X1995 X0288 X6352 X3330 X3744 R1508 X3048 X2883 X2023 X1815 R0832 R2046 X4798 R0896 X3318 BL0042 BL0187".split())
FROM, TO = pd.Timestamp("2022-02-11"), pd.Timestamp("2024-02-01")
NAMES = "逆三尊|三尊|二つの山|二つの底|上昇三角|下降三角|対称三角|上昇ウェッジ|下降ウェッジ|上昇フラッグ|下降フラッグ"
GROUPS = (("SHAPE_01.png", ("二つの山", "二つの底", "三尊")), ("SHAPE_02.png", ("逆三尊", "三角", "くさび")))


def group(name):
    return "三角" if "三角" in name else "くさび" if "ウェッジ" in name else "旗" if "フラッグ" in name else name


def chosen():
    tab = HERE / "tables"
    Z = pd.read_csv(tab / "step_ck_items3.csv.gz", comment="#", dtype=str, keep_default_na=False)
    F = pd.read_csv(tab / "step_fs13_cols.csv.gz", comment="#", dtype=str, keep_default_na=False).set_index("id")
    m = Z[(Z.数える組 == "主") & (Z.K38 == "○") & (Z.K39 == "○") & ~Z.id.str.replace("_cf", "").isin(HELD)]
    out = {}
    for r in m.sort_values("id", key=lambda s: s.map(lambda i: hashlib.sha256(i.encode()).hexdigest())).to_dict("records"):
        why = F.at[r["id"], "K38_理由"]
        g = group(re.search(NAMES, why)[0])
        out.setdefault(g, dict(r, why=why, n=0))
        out[g]["n"] += 1
    return out


def data():
    parts = []
    for y in (2022, 2023, 2024):
        with gzip.open(ROOT / f"data/ohlc/fxcm_m1/USDJPY_m1_{y}.csv.gz", "rt") as f:
            x = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        x["t"] = pd.to_datetime(x.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(x[(x.t >= FROM) & (x.t < TO)])
    m = pd.concat(parts).set_index("t").sort_index()
    arr, end, atr, times = {}, {}, {}, {}
    for tf, rule in (("M5", "5min"), ("M15", "15min")):
        g = m.resample(rule, label="left", closed="left").agg({"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}).dropna()
        o, h, l, c = (g[k].values for k in g.columns)
        arr[tf] = (o, h, l, c)
        end[tf] = (g.index + pd.Timedelta(rule)).values.astype("datetime64[ns]")
        pc = np.r_[c[0], c[:-1]]
        tr = np.maximum(h, pc) - np.minimum(l, pc)
        atr[tf] = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
    return read.D(arr, end, atr)


def two_lines(d, T, tf):
    """プログラムが場面で見た 2 本(step_fb_common.pattern_lines と同じ)。型の組が無ければ一番新しい斜めの線の上下。-> (上, 下, 名前)"""
    q = read.pattern(d, T, tf)
    if q["name"] != "なし":
        return q["U"], q["Dn"], q["name"]
    n = d.n_at(tf, T)
    got = []
    for up in (True, False):
        got.append(next(ln for born in range(n, max(n - read.LINE_BACK, 60), -1) for N in read.v6h.WINDOWS if born >= N
                        for ln in [read.v6h.line_of_side(d, tf, up, born, N, True)] if ln is not None))
    U, Dn = got
    H = lambda x: read.v6h.at(U, x) - read.v6h.at(Dn, x)
    left = max(U[0], Dn[0])
    assert H(left) > 0 and H(n) <= .75 * H(left) + 1e-9
    u, v = (0 if abs(ln[3] * (ln[2] - ln[0])) <= .1 * H(left) + 1e-9 else 1 if ln[3] > 0 else -1 for ln in (U, Dn))
    return U, Dn, {(0, 1): "上昇三角", (-1, 0): "下降三角", (-1, 1): "対称三角", (1, 1): "上昇ウェッジ", (-1, -1): "下降ウェッジ"}[(u, v)]


def jst(t, f="%m-%d %H:%M"):
    return (pd.Timestamp(t) + pd.Timedelta(hours=9)).strftime(f)


def panel(ax, d, title, r):
    why = r["why"]
    name = re.search(NAMES, why)[0]
    tf = re.search(r"\((M\d+)足\)", why)[1]
    T = np.datetime64(r["入る時刻_utc"][:16], "ns")
    o, h, l, c = d.arr[tf]
    end = d.end[tf]
    n = d.n_at(tf, T)
    year = r["入る時刻_utc"][:4]
    head = why.split("。")[0]
    pts = []
    for mmdd, hm, p in re.findall(r"(\d\d-\d\d) (\d\d:\d\d) (\d+\.\d+)", head):
        i = int(np.searchsorted(end, np.datetime64(f"{year}-{mmdd}T{hm}", "ns")))
        p = float(p)
        assert end[i] == np.datetime64(f"{year}-{mmdd}T{hm}", "ns"), (r["id"], mmdd, hm)
        up = abs(h[i] - p) <= .0006
        assert up or abs(l[i] - p) <= .0006, (r["id"], mmdd, hm, p, h[i], l[i])
        pts.append((i, p, up))
    assert pts and pts[-1][0] < n
    lines, marks = [], []
    if group(name) in ("三角", "くさび"):
        U, Dn, got = two_lines(d, T, tf)
        assert got == name, (r["id"], got, name)
        lines = [(U, "上の線"), (Dn, "下の線")]
        cnt = {True: 0, False: 0}
        for i, p, up in pts:
            cnt[up] += 1
            marks.append((i, p, up, f"{'上' if up else '下'}{cnt[up]}", "点"))
        start = min(pts[0][0], int(U[0]), int(Dn[0]))
    else:
        low = name in ("二つの底", "逆三尊")
        word = "底" if low else "山"
        labs = [f"左の{word}", f"右の{word}"] if len(pts) == 2 else [f"左の{word}", f"真ん中の{word}", f"右の{word}"]
        mids = []
        for (a, _p, _u), (b, _p2, _u2) in zip(pts, pts[1:]):
            seg = (h if low else l)[a + 1:b]
            j = a + 1 + int(np.argmax(seg) if low else np.argmin(seg))
            mids.append((j, float((h if low else l)[j])))
        neck = (max if low else min)(p for _j, p in mids)
        for (i, p, up), lab in zip(pts, labs):
            marks.append((i, p, up, lab, "点"))
        mw = "山" if low else "谷"
        mlabs = [f"間の{mw}"] if len(mids) == 1 else [f"左の{mw}", f"右の{mw}"]
        for (j, p), lab in zip(mids, mlabs):
            marks.append((j, p, low, lab, "首"))
        start = pts[0][0]
    marks.sort()
    lo = max(0, start - 30)
    N = n - lo
    assert end[n - 1] <= T
    for k, i in enumerate(range(lo, n)):
        col = "#2e9d4e" if c[i] >= o[i] else "#d6453d"
        ax.plot([k, k], [l[i], h[i]], color=col, lw=.8, zorder=2)
        ax.add_patch(plt.Rectangle((k - .32, min(o[i], c[i])), .64, max(abs(c[i] - o[i]), .001), color=col, zorder=2))
    y0, y1 = float(l[lo:n].min()), float(h[lo:n].max())
    span = y1 - y0
    ax.plot([i - lo for i, *_ in marks], [m[1] for m in marks], color="#222", lw=1.3, alpha=.75, zorder=3)
    yr = (float(h[lo:n].max()) - float(l[lo:n].min())) * 1.44
    for k, (i, p, up, lab, kind) in enumerate(marks):
        col = "#111" if kind == "点" else "#6a2fbf"
        ax.plot(i - lo, p, "o", mfc="none", mec=col, ms=12, mew=1.8, zorder=4)
        off, dx, ha = 12, 0, "center"
        if not lines:                                   # 字が首の線に重なる時は、線の向こう側へ出す
            gap = (neck - p) * (1 if up else -1) / yr * 280
            if 4 < gap < 40:
                off = gap + 6
        for j, m in enumerate(marks):                   # 同じ側のすぐ隣の点とは、字を左右へ分ける
            if j != k and m[2] == up and abs(m[0] - i) < .05 * N:
                dx, ha = (4, "right") if m[0] > i else (-4, "left")
        ax.annotate(f"{lab}\n{p:.3f}", (i - lo, p), xytext=(dx, off if up else -off), textcoords="offset points", ha=ha,
                    va="bottom" if up else "top", fontsize=10, color=col, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=.85))
    if lines:
        ends = []
        for ln, lab in lines:
            xs = np.arange(max(lo, int(ln[0])), n)
            ys = read.v6h.at(ln, xs)
            ax.plot(xs - lo, ys, color="#6a2fbf", lw=1.6, zorder=3)
            ends.append([float(ys[-1]), lab])
        ends.sort(reverse=True)
        if ends[0][0] - ends[1][0] < .09 * span:
            mid = (ends[0][0] + ends[1][0]) / 2
            ys = [mid + .05 * span, mid - .05 * span]
        else:
            ys = [e[0] for e in ends]
        for y, (_v, lab) in zip(ys, ends):
            ax.text(N + 1, y, lab, color="#6a2fbf", va="center", fontsize=11)
        y0, y1 = min(y0, ends[1][0]), max(y1, ends[0][0])
    else:
        ax.plot([pts[0][0] - lo, N], [neck, neck], color="#6a2fbf", lw=1.8, zorder=3)
        ax.text(N + 1, neck, f"首の線\n{neck:.3f}", color="#6a2fbf", va="center", fontsize=11)
    span = y1 - y0
    ax.set_ylim(y0 - .22 * span, y1 + .22 * span)
    ax.set_xlim(-1, N + max(8, N * .11))
    ticks = sorted({int(v) for v in np.linspace(0, N - 1, 7)})
    ax.set_xticks(ticks)
    ax.set_xticklabels([jst(end[lo + v]) for v in ticks], fontsize=9)
    ax.set_title(f"{title}  {tf[1:]}分足  {jst(T, '%Y年%m月%d日')}  場面 {r['id']}\n{note(r['id'])}", fontsize=13, loc="left")
    rep = [f"{title} {r['id']}({r['形']}・{r['向き']}) 名前={name} {tf} 候補 {r['n']} 場面  入る時刻 {jst(T)}  絵の足 {jst(end[lo])}〜{jst(end[n - 1])}"]
    rep += [f"  {lab} {jst(end[i])} {p:.3f}" for i, p, _u, lab, _k in marks]
    rep += [f"  首の線 {neck:.3f} 最後の足の終値 {c[n - 1]:.3f}"] if not lines else \
        [f"  {lab} 右端 {float(read.v6h.at(ln, n - 1)):.3f}" for ln, lab in lines] + [f"  最後の足の終値 {c[n - 1]:.3f}"]
    print("\n".join(rep))


def main():
    ch = chosen()
    print("候補の数", {k: v["n"] for k, v in ch.items()})
    d = data()
    out = ROOT / "docs/research/v7_scenes/step_sp"
    out.mkdir(parents=True, exist_ok=True)
    titles = {"三角": "三角", "くさび": "くさび"}
    for fname, gs in GROUPS:
        if sys.argv[1:] and fname not in sys.argv[1:]: continue          # 名前を渡すと、その絵だけ次の版を作る
        path, v = out / fname, 1
        while path.exists():                                # 置いた絵は書き換えない。次の版の番号
            v += 1
            path = out / fname.replace(".png", f"_v{v}.png")
        fig, axes = plt.subplots(len(gs), 1, figsize=(13, 15.5), dpi=80)
        for ax, g in zip(axes, gs):
            name = re.search(NAMES, ch[g]["why"])[0]
            panel(ax, d, titles[g] + f"({name})" if g in titles else g, ch[g])
        fig.suptitle("型の見本(実験・観測専用。入ってよいという意味ではない)\n"
                     "丸と黒い線=プログラムが見つけた点  紫=首の線・型の線  緑=上げ 赤=下げ  時刻は日本時間(足の終わり)\n"
                     "右端はプログラムがこの型を見た時刻。その後の足は描いていない", fontsize=12)
        fig.tight_layout(rect=(0, 0, 1, .945), h_pad=2.5)
        fig.savefig(path)
        plt.close(fig)
        Image.open(path).convert("RGB").quantize(96).save(path, optimize=True)
        print(path, path.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    main()
