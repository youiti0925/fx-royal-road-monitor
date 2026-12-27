"""python -B check.py SIZE N : N random RC trades; everything after the signal bar / step bar / exit bar removed. EXPERIMENT."""
from rc import *
from e3 import signals, KEY, BARLEN
from small import set_wl, watch_lines, band_states, retest


def main(size, n):
    W, S = load(size); h, d, b, t = W.B["H4"], W.B["D"], W.B["M15"], W.t
    EV = {"RC": events(b, 2.0)}
    pool = [(e, u) for e in ENTRIES for lo, hi in ends(t) for u in run(W, S[e], "RC", lo, hi, EV)]
    pick = np.random.default_rng(123).choice(len(pool), size=min(n, len(pool)), replace=False)
    steps_n = 0
    for q in sorted(pick):
        e, u = pool[q]; s = u["sig"]; sg = u["side"]
        T = b["end"][s["i"]]
        cut = lambda x: {k: v[x["end"] <= T] for k, v in x.items()}
        ch, cd, cb = cut(h), cut(d), cut(b)
        dum = {k: np.r_[v, v[-1:]] for k, v in ch.items()}
        for k in "ohl": dum[k][-1] = dum["c"][-1]
        dum["start"][-1] = T; dum["end"][-1] = T + BARLEN[size]
        set_wl(dum, cd)
        Sc = band_states(watch_lines(), ch["c"], ch["a"])
        set_wl(h, d)
        if e == "E3":
            base = [x for x in signals(ch, cb, Sc, "LS") if (x["side"], x["i1"], x["i2"]) == (sg, s["i1"], s["i2"])]
            assert len(base) == 1
            st, info = retest(cb, base[0]); assert st == "ok" and info["u"] == s["i"], (st, info, s["i"])
            got = base[0]
        else:
            got = [x for x in signals(ch, cb, Sc, "LS" if e == "E2" else e) if x["i"] == s["i"] and x["side"] == sg and x["i1"] == s["i1"]]
            assert len(got) == 1, (e, len(got)); got = got[0]
        assert got["i2"] == s["i2"] and np.isclose(got["stop"], s["stop"]), ("entry differs", size, q)
        head = lambda j: {k: v[:j + 1] for k, v in b.items()}
        for st in u["steps"]:
            c = head(st["known"]); x = events(c, 2.0)[sg].get(st["known"])
            assert x == (st["bar"], st["price"]), ("step differs", x, st)
            assert np.isclose(st["price"] - sg * 0.5 * c["a"][st["bar"]], st["level"])
            steps_n += 1
        last = u["brk"] if u["brk"] is not None else int(np.searchsorted(b["end"], t[u["j"]], side="right")) - 1
        c = head(last); ec = events(c, 2.0); level = s["stop"]; found = None; seen = []
        for j in range(int(np.searchsorted(c["end"], t[u["i"]], side="right")), len(c["c"])):
            if sg * (c["c"][j] - level) < 0: found = j; break
            x = ec[sg].get(j)
            if x is not None:
                new = x[1] - sg * 0.5 * c["a"][x[0]]
                if np.isfinite(new) and sg * (new - level) > 0: level = new; seen.append(j)
        assert found == u["brk"], ("exit bar differs", found, u["brk"])
        want = [st["known"] for st in u["steps"]]
        assert seen[:len(want)] == want and (u["how"] == "stop" or seen == want), (seen, want)
        print("identical", size, e, str(pd.Timestamp(t[u["i"]]) + pd.Timedelta("9h")), "steps", len(u["steps"]), u["how"], flush=True)
    print(size, "cut-off check identical for", len(pick), "RC trades;", steps_n, "staircase steps")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
