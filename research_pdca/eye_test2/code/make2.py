"""EXPERIMENT (実験; no study_gate). Blind pictures of the R3x E2 candidates (../PREREG.md).
python -B make2.py [--check]   writes docs/research/round149/blind/cand_NNN.png and the secret key (outside the repo).
Needs the cached small/tiny worlds of zone_shape in the scratchpad. Writes no cache."""
import io, sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research_pdca/zone_shape/code"))
sys.path.insert(0, str(ROOT / "research_pdca/eye_test/code"))
import numpy as np, pandas as pd
import zs                                                           # zone_shape: detector, wave, exit
from common import load, T0, T1, HOLE, SEED                         # eye_test
from make import panel, window, plt, Image, H4_BACK, H1_BACK        # eye_test drawing

OUT = ROOT / "docs/research/round149/blind"
KEY = "/tmp/claude-0/s/297670254253/scratchpad/eye_test2_key.csv"
MAXN, M5N = 280, 120


def candidates(X):
    sigs = sorted(zs.detect(X.m, zs.KIND["E2"]), key=lambda s: s["end"])
    tr = X.take("R3x", "E2", sigs, Counter())
    net = sum(u["pips"] for u in tr)
    print("E2 signals", len(sigs), "| R3x one-open-trade trades", len(tr), "net", round(net))
    assert (len(sigs), len(tr), round(net)) == (560, 259, 1277)
    out = []
    for y, (lo, hi) in enumerate(X.E, 1):
        for s in sigs:
            i = int(np.searchsorted(X.t, X.m["end"][s["i"]]))
            if not lo <= i < hi: continue
            px = X.W.ao[i] if s["side"] > 0 else X.W.bo[i]
            if s["side"] * (px - s["stop"]) <= 0: continue
            band, pct, wid, _ = X.state("R3x", s)
            if band not in zs.BANDS: continue
            u = zs.trade(X.W, s, "E2", "RC+N", X.ev, X.hist, hi)
            out.append(dict(s=s, year=y, band=band, pct=pct, wave_start=str(pd.Timestamp(wid[1] and X.B["H4"]["start"][wid[1]])), u=u))
    return out


def m5_window(m, T, first):
    """M5 bid candles from M1 rows before T: the last M5N, more if the first point is older."""
    b = int(np.searchsorted(m.t.values, np.datetime64(T)))
    a = m.iloc[max(0, b - 1500):b]
    g = a.groupby(a.t.dt.floor("5min").values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    k = int(np.searchsorted(g.index.values, np.datetime64(first)))
    assert g.index[k] == first
    g = g.iloc[min(len(g) - M5N, k - 6):]
    return g


def draw(m, c, mir, pid, path):
    """uses only M1 rows that started before c['T']. path may be a BytesIO."""
    T = c["T"]
    g = m5_window(m, T, c["t1"])
    a = window(m, T, H4_BACK, "H4"); b = window(m, T, H1_BACK, "H1")
    last = float(g.c.iloc[-1]); assert b["c"][-1] == last and a["c"][-1] == last
    unit = last / 100
    f = lambda p: 200 - p / unit if mir else p / unit
    o, h, l, cl = (g[k].values / unit for k in "ohlc")
    if mir: o, h, l, cl = 200 - o, 200 - l, 200 - h, 200 - cl
    n = len(cl); x = np.arange(n); up = cl >= o
    side = -c["side"] if mir else c["side"]

    fig = plt.figure(figsize=(14, 13.5), dpi=100)
    fig.text(.5, .995, "【実験】観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=13, color="#a00000")
    fig.text(.01, .995, pid, ha="left", va="top", fontsize=13)
    panel(fig.add_axes([.055, .715, .89, .245]), a, unit, mir, 6, 5, "4時間足（8週間）　今の値段 = 100.00　目盛りの細い線は 0.5 ごと")
    panel(fig.add_axes([.055, .42, .89, .255]), b, unit, mir, 24, 1, "1時間足（2週間）　日数は「今」から何営業日前か")
    A = fig.add_axes([.055, .035, .89, .345])
    A.vlines(x, l, h, color="#333", lw=.9, zorder=2)
    body = np.maximum(np.abs(cl - o), .001)
    A.bar(x[up], body[up], .7, np.minimum(o, cl)[up], color="white", edgecolor="#222", lw=.7, zorder=3)
    A.bar(x[~up], body[~up], .7, np.minimum(o, cl)[~up], color="#333", edgecolor="#333", lw=.7, zorder=3)
    pos = lambda t: int(g.index.get_loc(t))
    q1, qn, q2 = pos(c["t1"]), pos(c["tn"]), pos(c["t2"])
    neck = f(c["neck"])
    A.plot([qn, n - .5], [neck, neck], color="#7a1fb4", lw=2, zorder=4)
    A.text(qn, neck, "首の線", color="#7a1fb4", fontsize=12, va="bottom", ha="center", zorder=6)
    top_shape = f(c["p1"]) > neck
    for q, p, lab in ((q1, f(c["p1"]), "1"), (q2, f(c["p2"]), "2")):
        A.plot(q, p, "o", ms=17, mfc="none", mec="#0055cc", mew=2.2, zorder=5)
        A.annotate(lab, (q, p), xytext=(0, 17 if top_shape else -17), textcoords="offset points", ha="center", va="center", fontsize=13, color="#0055cc")
    lo, hi = l.min(), h.max(); rg = hi - lo
    lo, hi = lo - .12 * rg, hi + .12 * rg
    A.set_xlim(-2, n + 34); A.set_ylim(lo, hi)
    A.annotate(f"ここで入る候補({'買い' if side > 0 else '売り'})", (n - .4, 100), xytext=(n + 17, 100 - side * .28 * (hi - lo)), ha="center", va="center",
               fontsize=14, color="#d00000", zorder=8, bbox=dict(fc="white", ec="#d00000"), arrowprops=dict(arrowstyle="->", color="#d00000", lw=2))
    major = .1 if hi - lo <= 1.6 else .2 if hi - lo <= 3.2 else .5
    A.yaxis.set_major_locator(zs_loc(major)); A.yaxis.set_minor_locator(zs_loc(.1))
    A.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}")
    A.grid(axis="y", which="both", color="#cccccc", lw=.6); A.set_axisbelow(True)
    hrs = [k for k in range(2, 100, 2 if n <= 200 else 6) if n - 1 - 12 * k >= 0]
    A.set_xticks([n - 1 - 12 * k for k in hrs] + [n - 1], [f"−{k}時間" for k in hrs] + ["0"])
    A.tick_params(labelsize=11, labelright=True, right=True)
    A.axvline(n - .5, color="#d00000", lw=1.2)
    A.text(0, 1.008, "5分足（形の2点と首の線）　時間は「今」から何時間分の足か　目盛りの線は 0.1 ごと", transform=A.transAxes, ha="left", va="bottom", fontsize=13)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", metadata={"Software": None}); plt.close(fig)
    buf.seek(0)
    Image.open(buf).convert("RGB").quantize(48, dither=Image.Dither.NONE).save(path, format="PNG", optimize=True)
    return unit, last, n


from matplotlib.ticker import MultipleLocator as zs_loc


def main():
    X = zs.Env()
    C = candidates(X)
    print("candidates (no one-open-trade rule)", len(C), "net taken-alone", round(sum(c["u"]["pips"] for c in C)))
    rng = np.random.default_rng(SEED)
    if len(C) > MAXN:
        C = [C[k] for k in np.sort(rng.choice(len(C), MAXN, replace=False))]
    m = load()
    for c in C:
        s = c["s"]; st = X.m["start"]
        c.update(T=pd.Timestamp(X.m["end"][s["i"]]), side=s["side"], neck=float(s["neck"]), p1=float(s["p1"]), p2=float(s["p2"]),
                 t1=pd.Timestamp(st[s["i1"]]), t2=pd.Timestamp(st[s["i2"]]), tn=pd.Timestamp(st[s["iN"]]))
    order = rng.permutation(len(C))
    mirrored = rng.permutation(np.r_[np.ones(len(C) // 2, bool), np.zeros(len(C) - len(C) // 2, bool)])
    for p in OUT.glob("cand_*.png"): p.unlink()
    rows = []
    for k in range(len(C)):
        c, mir, pid = C[order[k]], bool(mirrored[k]), f"cand_{k+1:03d}"
        s, u, T = c["s"], c["u"], c["T"]
        unit, last, n5 = draw(m, c, mir, pid, OUT / f"{pid}.png")
        rows.append(dict(id=pid, time_utc=str(T), real_side="buy" if s["side"] > 0 else "sell", mirrored=int(mir), price_per_unit=repr(unit), last_close=last,
                         year=c["year"], band=c["band"], pct=round(float(c["pct"]), 2), wave_start_utc=c["wave_start"], signal_bar=s["i"], i1=s["i1"], iN=s["iN"], i2=s["i2"],
                         t1_utc=str(c["t1"]), tn_utc=str(c["tn"]), t2_utc=str(c["t2"]), p1=c["p1"], neck=c["neck"], p2=c["p2"], mech_stop=float(u["stop"]),
                         atr_m5=float(X.m["a"][s["i"]]), m5_bars_shown=n5, h4_short=int(T - H4_BACK < T0), hole_in_h4=int(T - H4_BACK < HOLE[1] and T > HOLE[0]),
                         mech_entry=float(u["entry"]), mech_exit_utc=str(pd.Timestamp(X.t[u["j"]])), mech_how=u["how"], mech_pips=round(float(u["pips"]), 3)))
    K = pd.DataFrame(rows); K.to_csv(KEY, index=False)
    sizes = [p.stat().st_size for p in OUT.glob("cand_*.png")]
    print("pictures", len(sizes), "| max bytes", max(sizes), "| total MB", round(sum(sizes) / 1e6, 1), "| mirrored", int(K.mirrored.sum()),
          "| year1/2", int((K.year == 1).sum()), int((K.year == 2).sum()), "| bands", K.band.value_counts().to_dict(),
          "| h4_short", int(K.h4_short.sum()), "| hole_in_h4", int(K.hole_in_h4.sum()), "| m5 >120 bars", int((K.m5_bars_shown > M5N).sum()), "max", int(K.m5_bars_shown.max()))

    # check: five ids redrawn with every later M1 row removed, and the shape re-detected on M5 bars cut at the signal bar
    bad = 0
    for k in np.random.default_rng(5).choice(len(C), 5, replace=False):
        c, mir, pid = C[order[k]], bool(mirrored[k]), f"cand_{k+1:03d}"
        buf = io.BytesIO()
        draw(m[m.t < c["T"]], c, mir, pid, buf)
        same = buf.getvalue() == (OUT / f"{pid}.png").read_bytes()
        s = c["s"]
        got = {zs.KEY(q): q for q in zs.detect({a: v[:s["i"] + 1] for a, v in X.m.items()}, "LS")}
        shape = zs.KEY(s) in got and np.isclose(got[zs.KEY(s)]["neck"], s["neck"])
        bad += not (same and shape)
        print("check", pid, "picture identical without later rows", same, "| shape identical on cut bars", shape)
    # marks sit on the right bars: M1-built M5 extremes equal the two points, for every candidate
    miss = 0
    for c in C:
        g = m5_window(m, c["T"], c["t1"])
        col = "l" if c["side"] > 0 else "h"
        miss += not (abs(g.loc[c["t1"], col] - c["p1"]) < 1e-9 and abs(g.loc[c["t2"], col] - c["p2"]) < 1e-9)
    print("check mismatches", bad, "of 5 | points not on their bar's low/high:", miss, "of", len(C))


if __name__ == "__main__":
    main()
