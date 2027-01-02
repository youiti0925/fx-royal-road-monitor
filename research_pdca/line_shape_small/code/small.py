"""EXPERIMENT (study gate not passed). LS / LS2 with other bars in the same slots; no rule is rewritten. Rules: ../PREREG.md
The imported code calls its slots "H4" (line frame), "D" (swing frame), "M15" (shape frame / entry clock)."""
import copy, pickle, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/line_shape2/code"))
from ls2 import W2, retest                                   # noqa: E402
import ls as L0                                              # noqa: E402
from lt import WL, M, K, watch_lines, band_states, MID_Y, PIP   # noqa: E402
from zt import state                                         # noqa: E402
from core import load_bars                                   # noqa: E402
import own                                                   # noqa: E402
import numpy as np, pandas as pd

T0, T1 = np.datetime64("2022-02-11", "ns"), np.datetime64("2024-02-01", "ns")
CACHE = Path("/tmp/claude-0/s/297670254253/scratchpad/small_world.pkl")


def m5_bars():
    """own.bars with a 5-minute floor (same lines of code as its M15 branch)."""
    m = own.load(); m = m[m.t >= pd.Timestamp("2022-02-11")].reset_index(drop=True)
    dur = pd.Timedelta("5min")
    g = m.groupby(m.t.dt.floor(dur).values).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    start = pd.DatetimeIndex(g.index)
    d = {k: g[k].values.astype(float) for k in "ohlc"}
    d["start"], d["end"] = start.values.astype("datetime64[ns]"), (start + dur).values.astype("datetime64[ns]")
    pc = np.r_[d["c"][0], d["c"][:-1]]
    tr = np.maximum(d["h"], pc) - np.minimum(d["l"], pc)
    a = np.full(len(tr), np.nan); v = tr[0]
    for i in range(len(tr)):
        v = tr[i] if i == 0 else v + (tr[i] - v) / 14
        if i >= 13: a[i] = v
    d["a"] = a
    return d


def set_wl(line, swing):
    """point watch_lines at these bars (what LSWorld.check_cutoff_ls also does)."""
    WL.B = {"H4": line, "D": swing}
    WL.H, WL.D, WL.O, WL.Hi, WL.Lo, WL.C, WL.A = line, swing, line["o"], line["h"], line["l"], line["c"], line["a"]
    WL.N = len(WL.C); WL.NEXT = np.r_[WL.C[1:], np.nan]; WL.PREV = np.r_[WL.C[0], WL.C[:-1]]


def slots(base, line, swing, shape):
    """copy of the LS2 world (minute prices kept) with bands, state, swings and signals rebuilt from these bars."""
    W = copy.copy(base)
    set_wl(line, swing)
    none = {k: v[:0] for k, v in shape.items()}
    W.B = {"H4": line, "D": swing, "M15": shape, "H1": none}      # "H1" = the unused second shape frame
    W.L = watch_lines()
    W.S4 = band_states(W.L, line["c"], line["a"])
    W.st4 = state(line)
    W.P4 = []
    for P in M["reversal"](line, K):
        W.P4.append((next((x[2] for x in reversed(P) if x[0] == "H"), None), next((x[2] for x in reversed(P) if x[0] == "L"), None)))
    W.lt = []
    W.diag = {"M15": {}, "H1": {}}
    W.ls = {"M15": L0.shapes(line, shape, shape, W.S4, W.diag["M15"]), "H1": []}
    W.rt, W.why = {"H1": []}, {"H1": {}}
    out, why = [], {}
    for k, s in enumerate(W.ls["M15"]):                            # as W2.__init__
        st, info = retest(shape, s); why[k] = st
        if st == "ok":
            out.append(dict(s, i=info["u"], end=shape["end"][info["u"]], k=k, **info))
    W.rt["M15"], W.why["M15"] = out, why
    return W


def trades(W, entry, exit_, base, lo, hi):
    """entry: breakout / retest; exit: hold, tp, mm, q7. All through LSWorld.lstrades / W2.run."""
    if entry == "retest":
        return W.run("retest-mm" if exit_ == "mm" else "retest-Q7", "M15", base, lo, hi)
    if exit_ in ("hold", "tp"):
        return W.lstrades("M15", base, exit_, lo, hi)
    if exit_ == "q7":
        return W.run("Q7", "M15", base, lo, hi)
    rt = W.rt["M15"]                                              # breakout + measured move: LS signals through W2.run's mm target
    W.rt["M15"] = [dict(s, k=k) for k, s in enumerate(W.ls["M15"])]
    try: return W.run("retest-mm", "M15", base, lo, hi)
    finally: W.rt["M15"] = rt


def ends(t):
    return [(np.searchsorted(t, a), np.searchsorted(t, b)) for a, b in ((T0, MID_Y), (MID_Y, T1))]


def big_and_small():
    """reproduces the big version through slots(), then builds the small one."""
    base = W2()
    bars = load_bars(("D", "H4", "M15", "H1"))
    big = slots(base, bars["H4"], bars["D"], bars["M15"])
    for name, a, want in (("LS-all-tp", ("breakout", "tp"), (12, 9, 69)), ("LS-all-hold", ("breakout", "hold"), (12, 0, -923)),
                          ("LS-retest-mm", ("retest", "mm"), (7, 5, 86))):
        x = [u for lo, hi in ends(big.t) for u in trades(big, *a, "all", lo, hi)]
        got = (len(x), sum(u["pips"] > 0 for u in x), round(sum(u["pips"] for u in x)))
        print("reproduce big", name, got, flush=True); assert got == want
    small = slots(base, bars["H1"], bars["H4"], m5_bars())
    for x in small.B.values():
        assert not len(x["end"]) or x["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    return big, small


def load():
    with open(CACHE, "rb") as f: W = pickle.load(f)
    set_wl(W.B["H4"], W.B["D"])
    return W
