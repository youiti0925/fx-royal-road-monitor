"""python -B pics.py : sample sheets before counting. No outcome is computed or drawn (chart ends at the fill bar). 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import le_core as C                                          # noqa: E402
from le_core import np, pd, S, O, broad                      # noqa: E402
import matplotlib; matplotlib.use("Agg")                  # noqa: E402,E702
import matplotlib.pyplot as plt                           # noqa: E402
from matplotlib import font_manager as fm                 # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = C.ROOT / "docs/research/line_entry"


def draw(ax, M, X, e, title):
    r = e["r"]; sg = r["sg"]; x = X[S.SIG[r["size"]]]
    fk = int(np.searchsorted(x.end.values, M.t[e["i0"]], "right"))          # pattern bar holding the fill minute
    pts = [b for _, b, _ in r["pts"]]
    a = max(0, min(pts) - 15); z = min(fk + 1, len(x)); w = x.iloc[a:z].copy()
    if not e["resting"]: z = e["bar"] + 1; w = x.iloc[a:z].copy()      # nothing after the signal bar is drawn
    else:                                                                    # fill bar: only minutes up to the fill
        m = X["m1"]; t0 = x.end.values[fk - 1]; s = m[(m.t >= t0) & (m.t <= M.t[e["i0"]])]
        w.iloc[-1, w.columns.get_loc("h")] = s.BidHigh.max(); w.iloc[-1, w.columns.get_loc("l")] = s.BidLow.min()
        w.iloc[-1, w.columns.get_loc("o")] = s.BidOpen.iat[0]; w.iloc[-1, w.columns.get_loc("c")] = s.BidClose.iat[-1]
    for k, (o, h, l, c) in enumerate(zip(w.o, w.h, w.l, w.c)):
        col = "#1a9b8a" if c >= o else "#e04848"
        ax.vlines(k, l, h, color=col, lw=1.1)
        ax.add_patch(plt.Rectangle((k - .35, min(o, c)), .7, max(abs(c - o), .001), color=col))
    n = len(w); right = n + max(16, n // 3)
    names = dict(L1="底1", L2="底2", neck="首", LS="左肩", N1="首a", head="頭", N2="首b", RS="右肩") if sg > 0 else \
        dict(L1="天井1", L2="天井2", neck="首", LS="左肩", N1="首a", head="頭", N2="首b", RS="右肩")
    for nm, b, v in r["pts"]:
        up = (nm in ("neck", "N1", "N2")) == (sg > 0)
        ax.plot(b - a, v, "o", ms=12, mfc="none", mec="#0044dd", mew=2)
        ax.annotate(names[nm], (b - a, v), xytext=(0, 12 if up else -12), textcoords="offset points", ha="center", va="bottom" if up else "top", fontsize=13, color="#0044dd", fontweight="bold")
    ax.axvspan(r["i"] - a - .5, r["i"] - a + .5, color="#7a00cc", alpha=.2)
    if r["j"] != r["i"]: ax.axvspan(r["j"] - a - .5, r["j"] - a + .5, color="#666666", alpha=.2)
    risk = 100 * sg * (e["entry"] - r["stop"]); height = 100 * r["height"]
    k0 = min(b for nm, b, _ in r["pts"] if nm in ("neck", "N1", "N2")) - a
    ax.hlines(r["neck"], k0, right - 1, color="#0044dd", lw=1.5)
    lines = [(r["neck"], f"首の線 {r['neck']:.3f}", "#0044dd", "-"), (r["stop"], f"損切り {r['stop']:.3f}", "#c00000", "--"),
             (r["MM"], f"利確MM {r['MM']:.3f}", "#007700", "--"), (r["PE"], f"利確PE(前の端) {r['PE']:.3f}", "#aa6600", ":")]
    keep = [w.l.min(), w.h.max(), r["stop"], r["MM"], e["entry"], r["neck"]]
    lo, hi = min(keep), max(keep); span = hi - lo
    pe_on = lo - .6 * span <= r["PE"] <= hi + .6 * span              # a far PE is named, not drawn (it would squash the pattern)
    if pe_on: lo, hi = min(lo, r["PE"]), max(hi, r["PE"])
    for v, txt, col, ls in lines[1:]:
        if col != "#aa6600" or pe_on: ax.hlines(v, 0 if col == "#c00000" else n - 1, right - 1, color=col, lw=1.6, ls=ls)
    if abs(e["entry"] - r["neck"]) > 1e-9:
        lines.append((e["entry"], f"入る {e['entry']:.3f}" + ("(役割が入れ替わった線)" if e["resting"] else ""), "black", "-"))
        ax.hlines(e["entry"], n - 1, right - 1, color="black", lw=1.4)
    for v, txt, col, ls in lines:
        below = (txt.startswith("首の線") and r["neck"] < e["entry"]) or (txt.startswith("入る") and e["entry"] < r["neck"])
        if col != "#aa6600" or pe_on: ax.text(right - 1, v, txt, ha="right", va="top" if below else "bottom", fontsize=12, color=col)
    if not pe_on:
        ax.text(.995, .99 if sg > 0 else .01, f"利確PE(前の端) {r['PE']:.3f} は図の{'上' if sg > 0 else '下'}の外", transform=ax.transAxes, ha="right", va="top" if sg > 0 else "bottom", fontsize=12, color="#aa6600")
    xf = n - 1 if e["resting"] else n
    ax.plot(xf, e["entry"], marker="*", ms=17, color="black", zorder=5)
    span = hi - lo
    ax.set_ylim(lo - span * .1, hi + span * .12); ax.set_xlim(-2, right)
    step = max(1, n // 6)
    ax.set_xticks(range(0, n, step)); ax.set_xticklabels([f"{t.month}/{t.day} {t.hour:02d}:{t.minute:02d}" for t in w.t.iloc[::step]], fontsize=10)
    T = pd.Timestamp(M.t[e["i0"]]) + broad.JST
    kind = ("逆三尊" if sg > 0 else "三尊") if r["kind"] == "ihs" else ("二つ底" if sg > 0 else "二つ天井")
    ax.set_title(f"{title}  {'大きい波(15分足・向き4時間足)' if r['size'] == 'BIG' else '小さい波(5分足・向き1時間足)'} {'買い' if sg > 0 else '売り'} {kind}  ★入った時 {T:%Y-%m-%d %H:%M}(日本時間)\n"
                 f"損切りの幅 {risk:.1f} pips / 形の高さ {height:.1f} pips = {risk / height:.2f} 倍   首から入った所まで {100 * sg * (e['entry'] - r['neck']):+.1f} pips  (紫=抜けた足 灰=次の足)", fontsize=13)
    ax.grid(alpha=.25)


def numbers(M, X, e):
    r = e["r"]; sg = r["sg"]; x = X[S.SIG[r["size"]]]
    fk = int(np.searchsorted(x.end.values, M.t[e["i0"]], "right")) if e["resting"] else e["bar"] + 1
    return dict(time_jst=str(pd.Timestamp(M.t[e["i0"]]) + broad.JST)[:16], side="buy" if sg > 0 else "sell", shape=r["kind"],
                entry=round(float(e["entry"]), 3), neck=round(r["neck"], 3), stop=round(r["stop"], 3),
                height_pips=round(100 * r["height"], 1), entry_to_stop_pips=round(float(100 * sg * (e["entry"] - r["stop"])), 1),
                entry_to_neck_pips=round(float(100 * sg * (e["entry"] - r["neck"])), 1), bars_break_to_fill=int(fk - r["i"]),
                MM_pips=round(float(100 * sg * (r["MM"] - e["entry"])), 1), PE_pips=round(float(100 * sg * (r["PE"] - e["entry"])), 1),
                pattern_bars=int(r["i"] - min(b for _, b, _ in r["pts"])), atr_pips=round(100 * r["atr"], 1))


def picks(E, M, variant, size, k=3):
    """first k filled orders (one per pattern) at/after a random moment from the fixed seed; wraps. Never by outcome."""
    rng = np.random.default_rng([C.SEED, size == "BIG", int(variant[1])])
    t0, t1 = np.datetime64("2022-03-01"), np.datetime64("2023-10-15")
    at = t0 + np.timedelta64(int(rng.integers(0, int((t1 - t0) / np.timedelta64(1, "h")))), "h")
    q = sorted((e for e in E if e["variant"] == variant), key=lambda e: M.t[e["i0"]])
    after = [e for e in q if M.t[e["i0"]] >= at]
    return (after + [e for e in q if M.t[e["i0"]] < at])[:k]


def shape_check(X, size, rows):
    """every double: is the neck the far extreme between the two ends, and do the ends look separate?"""
    x = X[S.SIG[size]]; n = bad_neck = near = 0; gaps = []; small = 0
    for r in rows:
        if r["kind"] != "double": continue
        p = {nm: (b, v) for nm, b, v in r["pts"]}; sg = r["sg"]; (b1, _), (bn, neck), (b2, _) = p["L1"], p["neck"], p["L2"]; n += 1
        v = (x.h if sg > 0 else x.l).values[b1 + 1:b2]; bad_neck += bool(len(v) and sg * (v.max() if sg > 0 else v.min()) > sg * neck + 1e-9)
        near += (bn - b1 < 3) or (b2 - bn < 3); gaps.append(b2 - b1); small += r["height"] < .10
    print(size, "doubles", n, "| neck not the extreme between ends", bad_neck, "| an end within 2 bars of neck", near,
          "| median bars between ends", int(np.median(gaps)), "| height under 10 pips", small)


def one(M, X, e, title, path, note):
    fig, ax = plt.subplots(figsize=(14, 7.6)); draw(ax, M, X, e, title)
    n = numbers(M, X, e)
    fig.text(.5, .075, f"形の高さ {n['height_pips']} pips / 入る所から損切り {n['entry_to_stop_pips']} pips / 入る所から首 {n['entry_to_neck_pips']:+} pips / "
                       f"抜けた足から入るまで {n['bars_break_to_fill']} 本 / MMまで {n['MM_pips']} pips / PEまで {n['PE_pips']} pips", ha="center", fontsize=13)
    fig.text(.5, .012, note, ha="center", fontsize=10)
    fig.subplots_adjust(left=.06, right=.99, top=.89, bottom=.17); fig.savefig(path, dpi=90); plt.close(fig)
    return dict(file=str(path), **n)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"): f.unlink()
    m1 = C.data(); X = S.prepare(m1, m1.t.iloc[-1] + pd.Timedelta("1min")); M = O.Market(m1, C.DAYS)
    D = {}
    for size in ("BIG", "SMALL"):
        rows, ep = C.orders(X, size); shape_check(X, size, rows); E, drop = C.build(M, X, size, ep, rows); D[size] = E
        for v, d in drop.items():
            if v.endswith("N12"): print(size, v, d)
        for brk in ("K28", "plain"):
            print(size, brk, "median height/ATR", round(float(np.median([r["height"] / r["atr"] for r in rows if r["plain"] == (brk == "plain")])), 2))
    note = f"【実験・見本】王道の検証ではありません。結果は描いていません(入った所で切っています)。{C.BANNER.split(' 入っていない:')[0]}\n観測専用 / READY通知不可 / 売買未使用"
    out = []
    for name, variant, title in (("L1", "L1|K28|N12", "L1 首の線に指値"), ("L2", "L2|K28|N12", "L2 入れ替わった線に指値"),
                                 ("L2plain", "L2|plain|N12", "L2(抜け=実体だけ) 入れ替わった線に指値")):
        for size in ("BIG", "SMALL"):
            for k, e in enumerate(picks(D[size], M, variant, size), 1):
                out.append(dict(type=name, size=size, n=k, **one(M, X, e, f"{title} 見本{k}", OUT / f"sample_{name}_{size}_{k}.png", note)))
                if name != "L1": continue
                for q in D[size]:                                     # the late entry on the same pattern
                    if q["r"] is e["r"] and q["variant"] in ("L0-S1|K28", "L0-S2|K28"):
                        t = q["variant"][3:5]
                        out.append(dict(type="L0-" + t, size=size, n=k, **one(M, X, q, f"比べ L0 {t}(遅い入り方) 見本{k}", OUT / f"sample_L0-{t}_{size}_{k}.png", note)))
    for size in ("BIG", "SMALL"):                              # extra check, not one of the 6: the first sell
        q = sorted((e for e in D[size] if e["variant"] == "L1|K28|N12" and e["r"]["sg"] < 0), key=lambda e: M.t[e["i0"]])
        if q: out.append(dict(type="L1-sellcheck", size=size, n=1, **one(M, X, q[0], "L1 首の線に指値(売りの確認用)", OUT / f"check_L1_sell_{size}.png", note)))
    T = pd.DataFrame(out); C.save(T, "samples.csv")
    print(T.drop(columns="file").to_string(index=False))


if __name__ == "__main__":
    main()
