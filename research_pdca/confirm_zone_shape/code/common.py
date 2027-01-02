"""EXPERIMENT (実験; no study_gate). zone_shape's rules imported unchanged; only the data window is a parameter. Rules: ../PREREG.md"""
import sys, types
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/confirm_line_shape/code"))
import period as P                                            # noqa: E402  (window-parameter loaders, already proven on the old window)
sys.path.insert(0, str(ROOT / "research_pdca/zone_shape/code"))
import zs                                                     # noqa: E402  (rule code; main() guarded)
import numpy as np, pandas as pd

P.SCR = Path("/dev/shm/confirm_zs")                           # own cache, deleted afterwards


def bars_for(period, m):
    """scene4 core.load_bars source unchanged, with this window's minutes and end."""
    O = types.SimpleNamespace(load=lambda: m, bars=P.own.bars, PIP=P.own.PIP)
    return P._rerun(P.CORE.load_bars, dict(P.CORE.__dict__, own=O, T0=P.DATA_START, T1=pd.Timestamp(P.PERIODS[period]["data_end"])))


class Env(zs.Env):
    """only __init__ differs (zs.Env.__init__ with the window as a parameter); state / take / pool / random_matrix are zs.Env's."""
    def __init__(self, period):
        W, S = P.load(period, "small"); self.W, self.S = W, S
        self.m, self.t = W.B["M15"], W.t
        cut = np.datetime64(P.PERIODS[period]["data_end"], "ns")
        assert self.t[-1] < cut and self.m["end"][-1] <= cut
        self.ev, self.hist = zs.events(self.m, 2.0), zs.hist_of(self.m)
        self.minutes = P.minutes(period)
        self.B = bars_for(period, self.minutes)(("H4", "H1")); self.WV = zs.compute(self.B)
        for v in self.B.values(): assert v["end"][-1] <= cut
        self.E = P.ends(period, self.t)
        first = W.B["H4"]["end"][14]
        ny = pd.DatetimeIndex(self.t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
        self.ny = ny
        self.days = []
        for lo, hi in self.E:
            d = pd.DatetimeIndex(np.unique(ny[max(lo, np.searchsorted(self.t, first)):hi].normalize()))
            self.days.append(int((d.dayofweek < 5).sum()))
        self.old = dict(E2a=S["E2a"], E2=W.ls["M15"], E1=S["E1"])


# (name, wave rule, entry, exit row)
LISTS = (("R3x E2a RC+N", "R3x", "E2a", "RC+N"), ("R3x E2 RC+N", "R3x", "E2", "RC+N"), ("R3x E2a RC", "R3x", "E2a", "RC"),
         ("R2x E2a RC+N", "R2x", "E2a", "RC+N"), ("R2x E2 RC+N", "R2x", "E2", "RC+N"))


def signals(X, entry):
    return sorted(zs.detect(X.m, zs.KIND[entry]), key=lambda s: s["end"])


def take(X, rule, entry, row, sigs, funnel):
    """zs.Env.take / random_matrix call zs.trade with "RC+N"; for the RC list (Z2) that one argument is replaced."""
    orig = zs.trade
    if row != "RC+N":
        zs.trade = lambda W, s, e, _row, ev, hist, hi: orig(W, s, e, row, ev, hist, hi)
    try:
        tr = X.take(rule, entry, sigs, funnel)
        R = X.random_matrix(tr, X.pool(rule), np.random.default_rng(123))
    finally:
        zs.trade = orig
    pick = np.random.default_rng(124).integers(0, zs.NPOOL, (zs.NDRAW, len(tr)))
    return tr, R[np.arange(len(tr)), pick]
