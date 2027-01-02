"""python -B check.py SIZE N : N random trades over all entries and rows; signal, flow value and exit rebuilt from cut-off data. EXPERIMENT."""
from rc2 import *
import copy
from e3 import signals, BARLEN
from small import set_wl, watch_lines, band_states, retest


def main(size, n):
    m1 = m1_bars(); W, S = load(size); h, d, b, t = W.B["H4"], W.B["D"], W.B["M15"], W.t
    ev, hist = events(b, 2.0), hist_of(b)
    pool = [(e, r, u, hi) for e in ENTRIES for r in ROWS for lo, hi in ends(t) for u in run(W, S[e], e, r, ev, hist, lo, hi, m1)]
    pick = np.random.default_rng(123).choice(len(pool), size=min(n, len(pool)), replace=False)
    for q in sorted(pick):
        e, r, u, hi = pool[q]; s = u["sig"]; sg = u["side"]
        # entry signal
        T = b["end"][s["i"]]
        cut = lambda x, T_: {k: v[x["end"] <= T_] for k, v in x.items()}
        ch, cd, cb = cut(h, T), cut(d, T), cut(b, T)
        dum = {k: np.r_[v, v[-1:]] for k, v in ch.items()}
        for k in "ohl": dum[k][-1] = dum["c"][-1]
        dum["start"][-1] = T; dum["end"][-1] = T + BARLEN[size]
        set_wl(dum, cd)
        Sc = band_states(watch_lines(), ch["c"], ch["a"])
        set_wl(h, d)
        if e == "E3":
            base = [x for x in signals(ch, cb, Sc, "LS") if (x["side"], x["i1"], x["i2"]) == (sg, s["i1"], s["i2"])]
            assert len(base) == 1
            st, info = retest(cb, base[0]); assert st == "ok" and info["u"] == s["i"]
            got = base[0]
        else:
            got = [x for x in signals(ch, cb, Sc, "LS" if e == "E2" else e) if x["i"] == s["i"] and x["side"] == sg and x["i1"] == s["i1"]]
            assert len(got) == 1, (e, len(got)); got = got[0]
        assert got["i2"] == s["i2"] and np.isclose(got["stop"], s["stop"]) and np.isclose(got["neck"], s["neck"])
        # flow value
        if ROWS[r][2]:
            a, c_ = flow(m1, b, s), flow(cut(m1, b["end"][s["i1"]]), cut(b, b["end"][s["i1"]]), s)
            assert (np.isnan(a) and np.isnan(c_)) or a == c_
        # exit: shape bars up to the exit-signal bar, minutes up to the exit minute
        last = u["brk"] if u["brk"] is not None else int(np.searchsorted(b["end"], t[u["j"]], side="right")) - 1
        V = copy.copy(W)
        for k in ("t", "bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"): setattr(V, k, getattr(W, k)[:u["j"] + 1])
        head = {k: v[:last + 1] for k, v in b.items()}
        V.B = dict(W.B, M15=head)
        x = trade(V, s, e, r, events(head, 2.0), hist_of(head), min(hi, u["j"] + 1))
        assert (x["i"], x["j"], x["how"]) == (u["i"], u["j"], u["how"]) and np.isclose(x["pips"], u["pips"]), ("exit differs", size, e, r, x["j"], u["j"], x["how"], u["how"])
        print("identical", size, e, r, str(pd.Timestamp(t[u["i"]]) + pd.Timedelta("9h")), u["how"], flush=True)
    print(size, "cut-off check identical for", len(pick), "trades")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
