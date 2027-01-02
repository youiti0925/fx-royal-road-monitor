"""Judge's own statistics from out/trades_royal.csv.gz (no operator code imported)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[4]
T = pd.read_csv(ROOT/"research_pdca/royal/out/trades_royal.csv.gz", parse_dates=["signal_close", "entry_time", "exit_time"])
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
PER = {"TRAIN": pd.period_range("2022-01", "2023-12", freq="M"), "TEST": pd.period_range("2024-01", "2025-06", freq="M"),
       "LATE": pd.period_range("2025-07", "2026-12", freq="M")}
T["m"] = T.entry_time.dt.to_period("M")
T["win"] = T.pips > 0
rng = np.random.default_rng(99)
NB = 4000
DRAW = {p: rng.integers(0, len(m), (NB, len(m))) for p, m in PER.items()}

def mtab(t, per, R="R"):
    idx = PER[per]
    g = t.groupby("m")
    return np.c_[g.size().reindex(idx, fill_value=0).values, g.win.sum().reindex(idx, fill_value=0).values,
                 g[R].sum().reindex(idx, fill_value=0).values].astype(float)

def st(t, per):
    if not len(t):
        return None
    a = mtab(t, per)
    b = a[DRAW[per]].sum(1)
    with np.errstate(all="ignore"):
        mr, wr = b[:, 2] / b[:, 0], b[:, 1] / b[:, 0]
    w, l = t.R[t.win], -t.R[~t.win]
    be = l.mean() / (w.mean() + l.mean()) if len(w) and len(l) else np.nan
    return dict(n=len(t), tm=len(t) / len(PER[per]), wr=100 * t.win.mean(), wlo=100 * np.nanpercentile(wr, 2.5), whi=100 * np.nanpercentile(wr, 97.5),
                be=100 * be, r=t.R.mean(), lo=np.nanpercentile(mr, 2.5), hi=np.nanpercentile(mr, 97.5), boot=mr, tot=t.R.sum())

def fmt(s):
    return "0" if s is None else f"{s['n']} ({s['tm']:.1f}/mo) win {s['wr']:.1f}[{s['wlo']:.0f},{s['whi']:.0f}] BE {s['be']:.1f} R {s['r']:+.3f}[{s['lo']:+.3f},{s['hi']:+.3f}]"

def dd(t, per):
    x = t.sort_values(["exit_time", "entry_time"], kind="stable")
    eq = np.r_[0, x.R.cumsum().values]
    mr = x.groupby("m").R.sum().reindex(PER[per], fill_value=0)
    return f"tot {x.R.sum():+.1f} maxDD {(np.maximum.accumulate(eq) - eq).max():.1f} worst {mr.min():+.1f} ({mr.idxmin()})"

def d2(a, b, per):
    sa, sb = st(a, per), st(b, per)
    if sa is None or sb is None:
        return None
    d = sa["boot"] - sb["boot"]
    return sa["r"] - sb["r"], np.nanpercentile(d, 2.5), np.nanpercentile(d, 97.5)

G = [("G1_h4", "with", "against"), ("G1_d1", "with", "against"), ("G1_both", "with", "against"), ("G2", "with", "against"),
     ("G2_sma20", "with", "against"), ("G2_sma75", "with", "against"), ("G2_slope", "with", "against"), ("G3_broke", "yes", "no"),
     ("G3_room", "room", "blocked"), ("G3_room_all", "room", "blocked"), ("G4_line", "supports", "opposes"),
     ("G4_broke", "yes", "no"), ("G5", "with", "against"), ("G8_round", "clear", "blocked"), ("G8_event", "no", "yes"),
     ("G8", "clear", "blocked")]

def signs(t, col, a, mode, ag):
    """per period: pooled diff of mean R, n pairs positive, n pairs defined.  mode rest / against / againstnone"""
    out = {}
    for per in PER:
        x = t[t.period == per]
        if col == "G8_event":
            x = x[x[col] != "unknown"]
        A = x[x[col] == a]
        B = x[x[col] != a] if mode == "rest" else x[x[col] == ag] if mode == "against" else x[x[col].isin([ag, "none"])]
        pp = [A[A.pair == p].R.mean() - B[B.pair == p].R.mean() for p in PAIRS]
        pp = [v for v in pp if np.isfinite(v)]
        out[per] = (A.R.mean() - B.R.mean() if len(A) and len(B) else np.nan, sum(v > 0 for v in pp), len(pp),
                    100 * A.win.mean() if len(A) else np.nan, 100 * B.win.mean() if len(B) else np.nan, len(A), len(B))
    return out

def holds(o):
    tr, te = o["TRAIN"], o["TEST"]
    if not np.isfinite(tr[0]) or not np.isfinite(te[0]):
        return None
    return tr[1] >= 4 and te[0] > 0 and te[1] >= 3

if __name__ == "__main__":
    print("months", {k: len(v) for k, v in PER.items()}, "last entry", T.entry_time.max())
    # reproduction of the baseline trades
    for p in PAIRS:
        m = pd.read_csv(ROOT/f"research_pdca/multi/out/trades_ORB_{p}.csv"); RC = "post_R"
        o = T[(T.pair == p) & (T.rule == "original")]
        print(p, "multi n", len(m), "royal n", len(o), "max |dR|", float(np.abs(np.sort(m[RC].values) - np.sort(o.R.values)).max()) if len(m) == len(o) else "LEN DIFF")
    fz = T[T.rule == "frozen"]; og = T[T.rule == "original"]
    k = fz.merge(og, on=["pair", "signal_close"], how="left", suffixes=("", "_o"))
    print("frozen subset of original:", k.R_o.notna().all(), "same R:", np.allclose(k.R, k.R_o), "same grounds:", (k.G9 == k.G9_o).all())
    for rule in ("original", "frozen"):
        t = T[T.rule == rule]
        print(f"\n===== {rule} baseline")
        for per in PER:
            x = t[t.period == per]
            print(per, fmt(st(x, per)), dd(x, per))
        for mode in ("rest", "against", "againstnone"):
            print(f"\n--- {rule}: WITH minus {mode}: pooled diff [95] pairs+ (win% with / other) ; holds")
            for col, a, ag in G:
                o = signs(t, col, a, mode, ag)
                cells = []
                for per in PER:
                    x = t[t.period == per]
                    if col == "G8_event":
                        x = x[x[col] != "unknown"]
                    A = x[x[col] == a]
                    B = x[x[col] != a] if mode == "rest" else x[x[col] == ag] if mode == "against" else x[x[col].isin([ag, "none"])]
                    d = d2(A, B, per)
                    v = o[per]
                    cells.append("n/a" if d is None else f"{d[0]:+.3f}[{d[1]:+.2f},{d[2]:+.2f}] {v[1]}/{v[2]} (n {v[5]}/{v[6]} win {v[3]:.1f}/{v[4]:.1f})")
                print(f"{col:12s} | " + " | ".join(cells) + f" | holds={holds(o)}")
        print(f"\n--- {rule}: G9 dose")
        for lab, lo, hi in (("0-1", 0, 1), ("2", 2, 2), ("3", 3, 3), ("4", 4, 4), ("5+", 5, 9)):
            print(lab, " | ".join(fmt(st(t[(t.period == per) & t.G9.between(lo, hi)], per)) for per in PER))
        for per in PER:
            x = t[t.period == per]
            sl = np.polyfit(x.G9, x.R, 1)[0]
            pps = sum(np.polyfit(x[x.pair == p].G9, x[x.pair == p].R, 1)[0] > 0 for p in PAIRS)
            mi = PER[per].get_indexer(x.m)
            bs = []
            for dr in DRAW[per][:1500]:
                cnt = np.bincount(dr, minlength=len(PER[per]))
                w = cnt[mi]
                if w.sum() > 5:
                    bs.append(np.polyfit(x.G9, x.R, 1, w=np.sqrt(w))[0])
            print(per, f"slope {sl:+.3f} [{np.percentile(bs, 2.5):+.3f},{np.percentile(bs, 97.5):+.3f}] pairs>0 {pps}/5",
                  "monotone steps up:", sum(np.diff([t[(t.period == per) & t.G9.between(lo, hi)].R.mean() for lo, hi in ((0, 1), (2, 2), (3, 3), (4, 4), (5, 9))]) > 0), "of 4")
