"""54回目 点検役: 直した時の回数の見込み(小さい波)。作った本人のコードは変えず、抜けの行をここでふるう。成績は計算しない。
    SW_CACHE=別の場所 [SW_OVERRIDE=...] python estimate.py outside|inside
outside: 抜けた足の1本前で、もう首の外(ATR0.3)にいた物を外す。 inside: 続かなかった抜けの後、終値で首の内側へ戻ってから抜け直した物だけ。"""
import sys
from multiprocessing import get_context
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "small_wave/code"))
import numpy as np
import pandas as pd

import candidates as C
import choose
import data
import rules
import run

MODE = sys.argv[1]


def fresh(P, r):
    D, t = P.D[r["s"]], r["i"]
    if r["form"] in ("HS", "SH"):
        a, b = (r["hs_n1"], r["hs_n2"]) if r["form"] == "HS" else (r["s_i"], r["b_i"])
        line = lambda i: D.h[a] + (D.h[b] - D.h[a]) / (b - a) * (i - a)
        n0 = (r["hs_p2"] if r["form"] == "HS" else b) + 1
    else:
        line, n0 = (lambda i: D.h[r["a1"]] + 0.0 * i), r["a1"] + 1
    k = np.arange(n0, t)
    out = k[D.c[k] > line(k) + 0.3 * D.a[k]]
    if not len(out):
        return True
    if MODE == "outside":
        return out[-1] != t - 1
    k = np.arange(out[-1] + 1, t)
    return bool((D.c[k] <= line(k)).any())


for name in ("breaks", "hs_breaks"):
    def wrap(old):
        return lambda P, ts: [r for r in old(P, ts) if fresh(P, r)]
    setattr(C, name, wrap(getattr(C, name)))


def one(name):
    bars = data.load_bars()
    return name, run.evaluate(bars, rules.Ctx(bars), name)[0]


if __name__ == "__main__":
    data.load_bars()
    with get_context("fork").Pool(4) as p:
        got = p.map(one, ["P05", "S3", "S4", "P15", "S2", "S1", "S6"], chunksize=1)
    for k in ("far", "near"):
        d = choose.pool({n: pd.DataFrame(x[k]) for n, x in got})
        print(MODE, k, len(d), d.etype.value_counts().to_dict(), flush=True)
        d.to_pickle(f"{sys.argv[2]}_{k}.pkl")
