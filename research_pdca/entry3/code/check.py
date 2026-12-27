"""python -B check.py SIZE N : N random E1 signals; everything after the signal bar removed. EXPERIMENT."""
from e3 import *


def main(size, n):
    W, S = load(size); h, d, b, t = W.B["H4"], W.B["D"], W.B["M15"], W.t
    E1 = [s for s in S["E1"] if np.searchsorted(t, s["end"]) < len(t)]
    pick = np.random.default_rng(123).choice(len(E1), size=min(n, len(E1)), replace=False)
    key = lambda x: KEY(x) + (x["i"], round(x["meas"], 6))
    r = lambda c: tuple(None if v is None else round(float(v), 6) for v in c)
    for q in sorted(pick):
        s = E1[q]; T = s["end"]; i = int(np.searchsorted(t, T))
        cut = lambda x: {k: v[x["end"] <= T] for k, v in x.items()}
        ch, cd, cb = cut(h), cut(d), cut(b)
        dum = {k: np.r_[v, v[-1:]] for k, v in ch.items()}          # one empty forming bar, as LS
        for k in "ohl": dum[k][-1] = dum["c"][-1]
        dum["start"][-1] = T; dum["end"][-1] = T + BARLEN[size]
        set_wl(dum, cd)
        Sc = band_states(watch_lines(), ch["c"], ch["a"])
        set_wl(h, d)
        got = [key(x) for x in signals(ch, cb, Sc, "E1")]
        want = [key(x) for x in S["E1"] if x["t"] <= s["t"]]
        assert got == want, ("signals differ", size, q, len(got), len(want))
        px = W.ao[i] if s["side"] > 0 else W.bo[i]
        assert t[i] >= T
        a = r(W.candidates(s, px, Sc, len(ch["c"])))
        z = r(W.candidates(s, px, W.S4, int(np.searchsorted(h["end"], t[i], side="right"))))
        assert a == z, ("targets differ", size, q, a, z)
        print("identical", size, str(pd.Timestamp(T) + pd.Timedelta("9h")), "signals so far", len(got), "N", round(float(s["neck"]), 3), "MM/Q7", a, flush=True)
    print(size, "cut-off check identical for", len(pick), "E1 signals")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
