"""python -B check.py K : line_shape_small/code/check.py; entries K, K+10 of the 20 (K = 0..9, to split the run). EXPERIMENT."""
from tiny import *


def main():
    W = load(); h, d, b, t = W.B["H4"], W.B["D"], W.B["M15"], W.t
    E = ends(t); rng = np.random.default_rng(123)
    pick = []
    for entry in ("breakout", "retest"):
        T = [u for lo, hi in E for u in trades(W, entry, "mm", "all", lo, hi)]
        pick += [(entry, T[q]) for q in sorted(rng.choice(len(T), size=min(10, len(T)), replace=False))]
    key = lambda x: (x["side"], x["t"], x["i1"], x["i2"], round(x["stop"], 6), round(x["neck"], 6), round(x["lo"], 6), round(x["hi"], 6))
    r = lambda c: tuple(None if v is None else round(float(v), 6) for v in c)
    pick = pick[int(sys.argv[1])::10]
    for entry, u in pick:
        s = u["sig"]; T = s["end"]; i = u["i"]
        cut = lambda x: {k: v[x["end"] <= T] for k, v in x.items()}
        ch, cd, cb = cut(h), cut(d), cut(b)
        dum = {k: np.r_[v, v[-1:]] for k, v in ch.items()}          # one empty forming bar, as LS
        for k in "ohl": dum[k][-1] = dum["c"][-1]
        dum["start"][-1] = T; dum["end"][-1] = T + np.timedelta64(15, "m")
        set_wl(dum, cd)
        S = band_states(watch_lines(), ch["c"], ch["a"])
        set_wl(h, d)
        sh = L0.shapes(ch, cb, cb, S)
        full = [key(x) for x in W.ls["M15"] if x["t"] <= s["t"]]
        assert [key(x) for x in sh] == full, ("shapes differ", entry, T)
        if entry == "retest":
            st, info = retest(cb, W.ls["M15"][s["k"]])
            assert st == "ok" and cb["end"][info["u"]] == T, ("retest differs", T)
        px = W.ao[i] if u["side"] > 0 else W.bo[i]
        assert t[i] >= T
        a = r(W.candidates(s, px, S, len(ch["c"])))
        z = r(W.candidates(s, px, W.S4, int(np.searchsorted(h["end"], t[i], side="right"))))
        assert a == z, ("targets differ", entry, T, a, z)
        print("identical", entry, str(pd.Timestamp(T) + pd.Timedelta("9h")), "targets", a, flush=True)
    print("chunk", sys.argv[1], "identical for", len(pick), "entries")


if __name__ == "__main__":
    main()
