import ctypes as ct, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]
STUDY = Path(__file__).resolve().parents[1]
SCR = Path("/tmp/claude-0/s/297670254253/scratchpad")
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "research_pdca/confirm_2023/code"), str(ROOT / "research_pdca/deck_wave/code")]
import common as C, data as D, scan as S
P = 0.01
LADDERS = ("H4>M15", "H1>M15", "H1>M5", "M15>M5", "M15>M1", "M5>M1")
ALTS = ("cur", "head", "htf", "fib786", "neck1", "neck15", "neck2", "buf05", "buf1", "close", "askfix")
MID = pd.Timestamp("2023-02-01")
lib = ct.CDLL(str(SCR / "sim.so"))
d_ = np.ctypeslib.ndpointer(np.float64, flags="C")
l_ = np.ctypeslib.ndpointer(np.int64, flags="C")
i_ = np.ctypeslib.ndpointer(np.int32, flags="C")
lib.walk.argtypes = [ct.c_long, d_, d_, d_, l_, ct.c_int, d_, d_, l_, l_, i_, d_]
lib.touch.argtypes = [ct.c_long, d_, d_, l_, ct.c_int, d_, l_, l_, d_]
lib.closeout.argtypes = [ct.c_long, ct.c_long, d_, l_, ct.c_int, d_, l_]
c = lambda a, t=np.float64: np.ascontiguousarray(a, dtype=t)


class W:
    def __init__(self):
        M = self.M = C.load()
        assert M.t.max() < pd.Timestamp("2024-02-01")
        self.T = M.t.values.astype("datetime64[ns]")
        self.N = len(M)
        self.px = {s: tuple(c(M[p + k].values) for k in ("Low", "High", "Open")) for s, p in ((1, "Bid"), (-1, "Ask"))}
        self.inopen = {1: M.AskOpen.values, -1: M.BidOpen.values}
        m1 = M.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))[["t", "o", "h", "l", "c", "ac"]]
        self.mk = D.Market(m1=m1)

    def walk(self, s, i, stop, tgt, cut):
        n = len(i); x = np.empty(n, np.int64); k = np.empty(n, np.int32); p = np.empty(n)
        lo, hi, op = self.px[s]
        lib.walk(n, lo, hi, op, c(i, np.int64), s, c(stop), c(tgt), c(cut, np.int64), x, k, p)
        return x, k, p

    def touch(self, s, i, lv, cut):
        n = len(i); x = np.empty(n, np.int64); w = np.empty(n)
        lo, hi, _ = self.px[s]
        lib.touch(n, lo, hi, c(i, np.int64), s, c(lv), c(cut, np.int64), x, w)
        return x, w

    def trade(self, s, tf, i, e, stop, tgt, close):
        """e = signal bar. returns net pips (nan open), exit minute, kind 1 stop 2 target 0 open."""
        n = len(i); end = np.full(n, self.N)
        if not close:
            x, k, px = self.walk(s, i, stop, tgt, end)
        else:
            b = self.mk.bars(tf); out = np.empty(n, np.int64)
            lib.closeout(n, len(b.c), c(b.c), c(e + 1, np.int64), s, c(stop), out)
            xc = np.where(out >= 0, np.searchsorted(self.T, b.end[np.maximum(out, 0)]), self.N)
            xc = np.maximum(xc, i)
            xt, _ = self.touch(s, i, tgt, np.minimum(xc, self.N))
            won = xt >= 0
            lost = ~won & (xc < self.N)
            x = np.where(won, xt, np.where(lost, xc, -1))
            k = np.where(won, 2, np.where(lost, 1, 0))
            px = np.where(won, tgt, self.px[s][2][np.minimum(xc, self.N - 1)])
        net = np.where(k > 0, s * (px - self.inopen[s][i]) / P, np.nan)
        return net, x, k
