"""Filters and the patched copies of clean_v2 / entry2. Only the big-trend filter differs."""
import sys, inspect, textwrap
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
for p in ("entry2/code", "big_trend/code", "clean_v2/code"):
    sys.path.insert(0, str(HERE.parent / p))
import numpy as np, pandas as pd
import trend as T          # big_trend (builds v2.World; data < 2024-02-01)
import v2, own, entry2 as E2

W = T.W
assert W.D.t.max() < np.datetime64("2024-02-01")
FILTERS = ("F0", "F1", "F2")


def patch(cls, name, old, new, ns):
    src = textwrap.dedent(inspect.getsource(getattr(cls, name)))
    assert src.count(old) == 1, (name, old)
    env = dict(ns); exec(src.replace(old, new), env)
    return env[name]


def state_on(tf, times):
    """close vs SMA20 of the last bar of tf closed at each time: +1 / -1 / 0."""
    b = W.B[True][tf]
    st = T.sma_state(b["c"], 20)
    j = np.searchsorted(b["end"], times, side="right") - 1
    return np.where(j >= 0, st[np.clip(j, 0, None)], 0)


def new_state(filt, times):
    d = state_on("D", times)
    return d if filt == "F1" else np.where(state_on("H4", times) == d, d, 0)


# ---- clean v2 with a replaceable "ok" mask
OKOLD = '''ok = np.ones(len(L["c"]), bool)
    for tf in {htf, "H4", "D"}:
        j = nclosed[tf]
        ok &= (j >= 0) & (self.legs(tf, s, daily)[0][np.clip(j, 0, None)] == 1)
'''


class World(v2.World):
    detect = patch(v2.World, "detect", OKOLD, "ok = self.okmask(htf, s, L, nclosed, daily)\n", v2.__dict__)

    def __init__(self, filt):
        self.__dict__.update(W.__dict__)
        self.filt = filt
        self.cache_det, self.cache_exit = {}, {}

    def okmask(self, htf, s, L, nclosed, daily):
        need = {htf, "H4", "D"} if self.filt == "F0" else {htf}      # new filters: only the wave frame stays
        ok = np.ones(len(L["c"]), bool)
        for tf in need:
            j = nclosed[tf]
            ok &= (j >= 0) & (self.legs(tf, s, daily)[0][np.clip(j, 0, None)] == 1)
        if self.filt != "F0":
            ok &= new_state(self.filt, L["end"]) == s      # L["end"] = M15 close times
        return ok


# ---- entry2 with a replaceable filter
class Side(E2.Side):
    F1 = patch(E2.Side, "F1", 'self.st["D"][u] == 1 and', 'self.filt("dF")[u] and', E2.__dict__)
    F2 = patch(E2.Side, "F2", 'self.st["D"][u] == 1 and', 'self.filt("dF")[u] and', E2.__dict__)

    def __init__(self, Wf, s):
        super().__init__(Wf, s)
        self.kind = Wf.filt
        if self.kind != "F0":
            self.up = new_state(self.kind, self.M["end"]) == s

    def filt(self, name):
        if name == "dF" or name in ("F1", "F2"):
            d = self.st["D"] == 1
            return d if self.kind == "F0" else d & self.up
        if name == "D1": return self.up & (self.st["H1"] == 1)
        if name == "D4" and self.kind != "F0": return self.up & (self.st["H4"] == 1)
        return self.up
