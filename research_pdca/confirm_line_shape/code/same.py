"""Old window: worlds and signals built by period.py equal the cached ones run_cut2 used."""
from period import *
for size in ("small", "tiny"):
    W, S = load("old", size); V, T = e3.load(size)
    for k in ("t", "bo", "bc", "ao", "ac", "bl", "bh", "al", "ah"):
        assert np.array_equal(getattr(W, k), getattr(V, k)), k
    for f in ("H4", "D", "M15"):
        for k, x in W.B[f].items():
            assert np.array_equal(x, V.B[f][k], equal_nan=k == "a"), (f, k)
    for e in ("E1", "E2a", "E2", "E3"):
        K = lambda L: [(s["side"], s["i"], str(s["end"]), s["i1"], s["i2"], round(float(s["stop"]), 9), round(float(s["neck"]), 9), float(s["lo"]), float(s["hi"]), tuple(s["members"])) for s in L]
        assert K(S[e]) == K(T[e]), e
    print(size, "identical to run_cut2's cached world: minutes, bars, signals", {e: len(S[e]) for e in S})
