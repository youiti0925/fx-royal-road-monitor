"""Four ways to mark highs and lows on the same bars. Recognition only: no entries, no outcomes."""
import sys, random
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "scene4/code"))
import numpy as np, pandas as pd
from core import load_bars, put          # read only; put() keeps the more extreme of two same-type points
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

TOL = 0.5                       # "equal" width, x ATR14 (AI assumption, see ASSUMPTIONS.csv)
SEED = 113
FIG = ROOT / "docs/research/round113"
TAB = HERE / "tables"
METHODS = [("A", "A：ふだんの値幅の3倍戻ったら決める（今のやり方）", 3.0),
           ("B", "B：2倍戻ったら決める", 2.0),
           ("C", "C：1.5倍戻ったら決める", 1.5),
           ("D", "D：左右5本で一番の所（前の山谷から1倍以上はなれた物だけ）", None)]


def reversal(b, k):
    """same logic as scene4 core.Waves.step (big part), with the multiple k. Yields the list after each bar."""
    h, l, a = b["h"], b["l"], b["a"]
    P, d, hi, lo = [], 0, 0, 0
    for i in range(len(h)):
        if h[i] > h[hi]: hi = i
        if l[i] < l[lo]: lo = i
        up = d >= 0 and i > hi and np.isfinite(a[hi]) and h[hi] - l[i] >= k * a[hi]
        dn = d <= 0 and i > lo and np.isfinite(a[lo]) and h[i] - l[lo] >= k * a[lo]
        if up and dn:
            up, dn = hi < lo, lo <= hi
        if up:
            q = hi; put(P, "H", q, h[q], i); d = -1
            lo = q + 1 + int(np.argmin(l[q+1:i+1]))
        elif dn:
            q = lo; put(P, "L", q, l[q], i); d = 1
            hi = q + 1 + int(np.argmax(h[q+1:i+1]))
        yield P


def fractal(b, n=5, leg=1.0):
    """n bars each side (known n bars later). Opposite point needs leg >= leg x ATR; same type keeps the more extreme."""
    h, l, a = b["h"], b["l"], b["a"]
    P = []
    for i in range(len(h)):
        p = i - n
        if p >= n and np.isfinite(a[p]):
            f = []
            if h[p] > h[p-n:p].max() and h[p] >= h[p+1:i+1].max(): f.append(("H", p, h[p], i))
            if l[p] < l[p-n:p].min() and l[p] <= l[p+1:i+1].min(): f.append(("L", p, l[p], i))
            if len(f) == 2 and P and P[-1][0] == "L": f.reverse()
            for x in f:
                if P and P[-1][0] != x[0] and (x[2] - P[-1][2]) * (1 if x[0] == "H" else -1) < leg * a[p]:
                    continue
                put(P, *x)
        yield P


def label(P, a, tol):
    H = [x for x in P if x[0] == "H"][-2:]; L = [x for x in P if x[0] == "L"][-2:]
    if len(H) < 2 or len(L) < 2: return None
    def cmp(x, y):
        d, m = y[2] - x[2], tol * a[y[1]]
        return 1 if d > m else -1 if d < -m else 0
    u, v = cmp(*H), cmp(*L)
    return 1 if u == v == 1 else -1 if u == v == -1 else 0


def run(b, key, k):
    """final list, and per bar (age of last known point, label tol, label 0, point replaced after being known)."""
    a, ages, lab, lab0, last, revised = b["a"], [], [], [], [], 0
    gen = fractal(b) if k is None else reversal(b, k)
    for i, P in enumerate(gen):
        if last and len(P) >= len(last) and P[len(last)-1][1] != last[-1][1]: revised += 1
        last = [list(x) for x in P]
        ages.append(i - P[-1][1] if P else np.nan)
        lab.append(label(P, a, TOL)); lab0.append(label(P, a, 0.0))
    return last, ages, lab, lab0, revised


def numbers(tf, b, res):
    t = pd.DatetimeIndex(b["end"])
    start = max(next(i for i, v in enumerate(r[2]) if v is not None) for r in res.values())
    months = (t[-1] - t[start]).days / 30.4375
    rows = []
    for key, (P, ages, lab, lab0, revised) in res.items():
        Q = [x for x in P if x[3] >= start]
        legs = [(abs(y[2]-x[2]), abs(y[2]-x[2]) / b["a"][x[1]]) for x, y in zip(P, P[1:]) if y[3] >= start and np.isfinite(b["a"][x[1]])]
        flips = lambda s: sum(p != q for p, q in zip(s[start:], s[start+1:]))
        s = np.array(lab[start:])
        rows.append(dict(tf=tf, method=key, months=round(months, 1), swings=len(Q), swings_per_month=round(len(Q)/months, 1),
            median_leg_pips=round(float(np.median([x[0] for x in legs]))*100, 1), median_leg_atr=round(float(np.median([x[1] for x in legs])), 2),
            median_delay_bars=float(np.median([x[3]-x[1] for x in Q])), max_delay_bars=int(max(x[3]-x[1] for x in Q)),
            median_age_last_bars=float(np.median(ages[start:])), p90_age_last_bars=float(np.percentile(ages[start:], 90)),
            label_flips_per_month_tol05=round(flips(lab)/months, 2), label_flips_per_month_tol0=round(flips(lab0)/months, 2),
            pct_up=round(100*(s == 1).mean()), pct_down=round(100*(s == -1).mean()), pct_none=round(100*(s == 0).mean()),
            replaced_after_known_per_month=round(revised/(t[-1]-t[0]).days*30.4375, 2)))
    return rows


def draw(b, res, i0, i1, title, path):
    o, h, l, c = (b[k] for k in "ohlc")
    jst = pd.DatetimeIndex(b["start"]) + pd.Timedelta("9h")
    fig, axes = plt.subplots(4, 1, figsize=(24, 27), dpi=100, sharex=True)
    fig.subplots_adjust(left=0.045, right=0.99, top=0.905, bottom=0.03, hspace=0.12)
    fig.text(0.5, 0.987, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=30, color="#b00000",
             bbox=dict(fc="#fff0f0", ec="#b00000"))
    fig.text(0.5, 0.962, title, ha="center", va="top", fontsize=30)
    fig.text(0.5, 0.940, "▼＝山　▲＝谷　紫の線＝山と谷を順に結んだ線　橙の点線の先の縦棒＝その山・谷だと分かった足（それより前は分からない）",
             ha="center", va="top", fontsize=24)
    x = np.arange(i0, i1)
    span = h[i0:i1].max() - l[i0:i1].min()
    col = np.where(c[i0:i1] >= o[i0:i1], "#ffffff", "#8c8c8c")
    for ax, (key, name, _) in zip(axes, METHODS):
        ax.vlines(x, l[i0:i1], h[i0:i1], color="#8c8c8c", lw=1)
        ax.bar(x, np.maximum(np.abs(c[i0:i1]-o[i0:i1]), span*0.001), bottom=np.minimum(o[i0:i1], c[i0:i1]), width=0.7, color=col, edgecolor="#8c8c8c", lw=0.8)
        P = res[key][0]
        ax.plot([p[1] for p in P], [p[2] for p in P], color="#6a1b9a", lw=2.2, alpha=0.85)
        for typ, k, price, known in P:
            if not i0 <= k < i1: continue
            up = typ == "H"
            y = price + span*0.04*(1 if up else -1)
            ax.plot(k, y, "v" if up else "^", ms=15, color="#d32f2f" if up else "#1565c0")
            end = min(known, i1-1)
            ax.plot([k, end], [y, y], ":", color="#ef6c00", lw=1.8)
            if known < i1: ax.plot([end, end], [y-span*0.022, y+span*0.022], color="#ef6c00", lw=3)
        ax.set_ylim(l[i0:i1].min()-span*0.1, h[i0:i1].max()+span*0.1)
        ax.set_xlim(i0-1, i1)
        ax.set_title(name, fontsize=26, loc="left")
        ax.tick_params(labelsize=20); ax.grid(alpha=0.25)
    ticks = np.linspace(i0, i1-1, 11).astype(int)
    axes[-1].set_xticks(ticks, [jst[i].strftime("%y/%m/%d") for i in ticks])
    fig.savefig(path); plt.close(fig)


def main():
    for f in ("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",):
        fm.fontManager.addfont(f)
    plt.rcParams["font.family"] = "IPAGothic"
    bars = load_bars(("H4", "H1"))
    rows, idx = [], []
    for tf, b in bars.items():
        res = {key: run(b, key, k) for key, _, k in METHODS}
        rows += numbers(tf, b, res)
        t = pd.DatetimeIndex(b["start"])
        assert t[-1] < pd.Timestamp("2024-02-01")
        if tf == "H4":
            edges = pd.date_range("2022-02-11", "2024-02-01", periods=11)   # 10 strips of 72 days
            wins = list(zip(edges[:-1], edges[1:]))
        else:
            rng, wins = random.Random(SEED), []
            while len(wins) < 6:
                s = pd.Timestamp("2022-02-14") + pd.Timedelta(weeks=rng.randrange(101))
                if all(abs((s - p).days) >= 14 for p, _ in wins): wins.append((s, s + pd.Timedelta("14D")))
            wins.sort()
        for n, (s, e) in enumerate(wins, 1):
            i0, i1 = int(t.searchsorted(s)), int(t.searchsorted(e))
            name = f"{tf.lower()}_{n:02d}.png"
            jp = "4時間足" if tf == "H4" else "1時間足（くじ引きの2週間）"
            last = t[i1-1] + pd.Timedelta("9h")
            draw(b, res, i0, i1, f"ドル円 {jp} {n}/{len(wins)}　{(t[i0]+pd.Timedelta('9h')):%Y/%m/%d}〜{last:%Y/%m/%d}（日本時間）　同じ値動きに4通りの印", FIG / name)
            idx.append(dict(file=name, tf=tf, first_bar_utc=t[i0], last_bar_utc=t[i1-1], bars=i1-i0))
    pd.DataFrame(rows).to_csv(TAB / "numbers.csv", index=False)
    pd.DataFrame(idx).to_csv(TAB / "figures.csv", index=False)
    print(pd.DataFrame(rows).T.to_string()); print(pd.DataFrame(idx).to_string())


main()
