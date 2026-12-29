"""python -B pics.py : one sample sheet per signal S1..S4 (BIG top, SMALL bottom). No outcome is drawn. 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "code"), str(ROOT / "scripts")]
import conditions_gate                                   # noqa: E402
BANNER = conditions_gate.require(HERE)
import signals as sg_                                     # noqa: E402
from signals import np, pd, gen, broad                    # noqa: E402
import matplotlib; matplotlib.use("Agg")                  # noqa: E402,E702
import matplotlib.pyplot as plt                           # noqa: E402
from matplotlib import font_manager as fm                 # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/signal_rebuild"; OUT.mkdir(parents=True, exist_ok=True)
TITLE = dict(S1="S1 二つ底・二つ天井(または逆三尊・三尊)の首を実体で抜ける", S2="S2 首を抜けた後、首まで戻って止まる", S3="S3 押しの先で包み足・ピンバー",
             S4="S4 首まで戻った所で包み足・ピンバー")
NAME = {1: dict(L1="底1", L2="底2", neck="首", LS="左肩", N1="首a", head="頭", N2="首b", RS="右肩"),
        -1: dict(L1="天井1", L2="天井2", neck="首", LS="左肩", N1="首a", head="頭", N2="首b", RS="右肩")}
KIND = {("double", 1): "二つ底", ("double", -1): "二つ天井", ("ihs", 1): "逆三尊", ("ihs", -1): "三尊"}


def pick(rows, sig, size):
    rng = np.random.default_rng([sg_.SEED, int(sig[1]), size == "BIG"])
    t0, t1 = np.datetime64("2022-03-01"), np.datetime64("2023-12-15")
    at = t0 + np.timedelta64(int(rng.integers(0, int((t1 - t0) / np.timedelta64(1, "h")))), "h")
    return next(r for r in rows if np.datetime64(r["time_utc"]) >= at)


def draw(ax, X, ep, r):
    x = X[r["tf"]]; j, sg = r["j"], r["sg"]; A = X["atr"][r["tf"]]
    ei = int(ep["Ei"][j])
    pts = [b for _, b, _ in r.get("pts", [])]
    a = max(0, min(pts) - 20 if pts else max(min(ei - 6, j - 30), j - 70)); z = j + 1
    w = x.iloc[a:z]
    for k, (o, h, l, c) in enumerate(zip(w.o, w.h, w.l, w.c)):
        col = "#1a9b8a" if c >= o else "#e04848"
        ax.vlines(k, l, h, color=col, lw=1.1)
        ax.add_patch(plt.Rectangle((k - .35, min(o, c)), .7, max(abs(c - o), .002), color=col))
    n = z - a; right = n + max(14, n // 6)
    m1 = X["m1"]; q = int(np.searchsorted(m1.t.values, np.datetime64(r["time_utc"])))
    entry = max(m1.AskOpen.iat[q], m1.BidOpen.iat[q] + .004) if sg > 0 else m1.BidOpen.iat[q]
    atr = float(A[j]); span = w.h.max() - w.l.min()
    for nm, b, v in r.get("pts", []):
        k = b - a
        if k < 0: continue
        up = (nm in ("neck", "N1", "N2")) == (sg > 0)
        ax.plot(k, v, "o", ms=11, mfc="none", mec="#0044dd", mew=2)
        ax.annotate(NAME[sg][nm], (k, v), xytext=(0, 14 if up else -14), textcoords="offset points", ha="center", va="bottom" if up else "top", fontsize=15, color="#0044dd", fontweight="bold")
    if "neck" in r:
        k0 = max(0, min(b for nm, b, _ in r["pts"] if nm in ("neck", "N1", "N2")) - a)
        ax.hlines(r["neck"], k0, right - 1, color="#0044dd", lw=1.6)
        ax.text(right - 1, r["neck"], f"首の線 {r['neck']:.3f}", ha="right", va="bottom" if sg > 0 else "top", fontsize=13, color="#0044dd")
    marks = []
    if "brk" in r: marks.append((r["brk"], "紫=首を抜けた足", "#7a00cc"))
    if "brk" in r and r["conf"] != r["brk"]: marks.append((r["conf"], "灰=次の足も進んだ", "#666666"))
    if r["signal"] in ("S2", "S4"): marks.append((j, "橙=首まで戻って止まった足" + ("" if r["signal"] == "S2" else "(" + ("包み足" if r["candle"] == "engulf" else "ピンバー") + ")"), "#b86000"))
    if r["signal"] == "S3": marks.append((j, "橙=包み足" if r["candle"] == "engulf" else "橙=ピンバー", "#b86000"))
    for s_, (b, txt, col) in enumerate(marks):
        k = b - a
        ax.axvspan(k - .5, k + .5, color=col, alpha=.18)
    ax.plot(n, entry, marker=">", ms=14, color="black")
    ax.hlines(entry, n - .5, right - 1, color="black", lw=1.4)
    ax.text(right - 1, entry, f"{'買い' if sg > 0 else '売り'} {entry:.3f}", ha="right", va="bottom" if sg > 0 else "top", fontsize=14)
    ax.hlines(r["stop"], 0, right - 1, color="#c00000", lw=1.8, ls="--")
    ax.text(right - 1, r["stop"], f"損切り {r['stop']:.3f}({100 * sg * (entry - r['stop']):.1f} pips)", ha="right", va="top" if sg > 0 else "bottom", fontsize=14, color="#c00000")
    E = float((x.h if sg > 0 else x.l).iat[ei])
    if ei >= a:
        ax.annotate("押しの始まり" if sg > 0 else "戻りの始まり", (ei - a, E), xytext=(0, 10 if sg > 0 else -10), textcoords="offset points", ha="left", va="bottom" if sg > 0 else "top", fontsize=13)
    lo = min(w.l.min(), r["stop"]); hi = max(w.h.max(), entry, r["stop"])
    ax.set_ylim(lo - span * .14, hi + span * .24); ax.set_xlim(-2, right)
    step = max(1, n // 7)
    ax.set_xticks(range(0, n, step)); ax.set_xticklabels([f"{t.month}/{t.day} {t.hour:02d}:{t.minute:02d}" for t in w.t.iloc[::step]], fontsize=11)
    label = KIND.get((r.get("kind"), sg), "")
    jst = pd.Timestamp(r["time_utc"]) + broad.JST
    ax.set_title(f"{'大きい波(15分足・向きは4時間足)' if r['size'] == 'BIG' else '小さい波(5分足・向きは1時間足)'}  {'買い' if sg > 0 else '売り'}  {label}  "
                 f"入る時 {jst:%Y-%m-%d %H:%M}(日本時間) 足ATR {100 * atr:.1f} pips\n帯の色: " + "  ".join(t for _, t, _ in marks), fontsize=15)
    ax.grid(alpha=.25)


def look(D, X, out, seed):
    """my own eye check: 6 more random entries of one signal per sheet (scratch only)."""
    rng = np.random.default_rng(seed)
    for sig in ("S1", "S2"):
        for size in ("BIG", "SMALL"):
            E, ep, _ = D[size]
            fig, ax = plt.subplots(3, 2, figsize=(18, 15)); fig.subplots_adjust(left=.04, right=.99, top=.97, bottom=.03, hspace=.25, wspace=.1)
            for a, k in zip(ax.ravel(), rng.choice(len(E[sig]), 6, replace=False)):
                draw(a, X, ep, E[sig][int(k)])
                a.set_title(a.get_title()[-45:], fontsize=10)
            fig.savefig(out / f"look_{sig}_{size}.png", dpi=80); plt.close(fig)


def main():
    m1 = gen.load_m1(); X = sg_.prepare(m1, m1.t.iloc[-1] + pd.Timedelta("1min"))
    D = {s: sg_.detect(X, s) for s in ("BIG", "SMALL")}
    for sig in ("S1", "S2", "S3", "S4"):
        fig, ax = plt.subplots(2, 1, figsize=(16, 15))
        fig.subplots_adjust(left=.06, right=.98, top=.9, bottom=.07, hspace=.22)
        fig.suptitle(f"【実験・見本】{TITLE[sig]}\n王道の検証ではありません。結果(勝ち負け)は描いていません。場面は結果を見ずに番号(種)で選んだ1つです。", fontsize=19)
        for a, size in zip(ax, ("BIG", "SMALL")):
            E, ep, _ = D[size]; r = pick(E[sig], sig, size); draw(a, X, ep, r)
        fig.text(.5, .012, BANNER.split(" 入っていない:")[0] + "\n観測専用 / READY通知不可 / 売買未使用", ha="center", fontsize=12)
        fig.savefig(OUT / f"sample_{sig}.png", dpi=100); plt.close(fig)
        print(sig, "drawn")
    if "--look" in sys.argv:
        out = Path("/tmp/claude-0/s/297670254253/scratchpad/sr_tmp"); out.mkdir(parents=True, exist_ok=True); look(D, X, out, sg_.SEED)


if __name__ == "__main__":
    main()
