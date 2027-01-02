"""python -B check.py SIZE N : N random trades over all entries and rows; signal, K values, W and exit rebuilt from cut-off data. EXPERIMENT."""
from rc3 import *
import copy
from rc3 import R2ROWS
from e3 import signals, BARLEN
from small import set_wl, watch_lines, band_states, retest


def main(size, n):
    m1, W, S, ev, hist, info = setup(size); h, d, b, t = W.B["H4"], W.B["D"], W.B["M15"], W.t
    pool = [(e, r, u, hi) for e in ENTRIES for r in ROWS for lo, hi in ends(t) for u in run(W, S[e], e, r, ev, hist, lo, hi, m1, info)]
    pick = np.random.default_rng(123).choice(len(pool), size=min(n, len(pool)), replace=False)
    for q in sorted(pick):
        e, r, u, hi = pool[q]; s = u["sig"]; sg = u["side"]; base = ROWS[r][0]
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
            g = [x for x in signals(ch, cb, Sc, "LS") if (x["side"], x["i1"], x["i2"]) == (sg, s["i1"], s["i2"])]
            assert len(g) == 1
            st, inf = retest(cb, g[0]); assert st == "ok" and inf["u"] == s["i"]
            got = g[0]
        else:
            g = [x for x in signals(ch, cb, Sc, "LS" if e == "E2" else e) if x["i"] == s["i"] and x["side"] == sg and x["i1"] == s["i1"]]
            assert len(g) == 1, (e, len(g)); got = g[0]
        assert got["i2"] == s["i2"] and np.isclose(got["stop"], s["stop"]) and np.isclose(got["neck"], s["neck"])
        # K: bands and swings from line bars up to the signal, ATR from shape bars up to the signal
        V = copy.copy(W); V.B = dict(W.B, M15=cb, H4=ch)
        a, c_ = u["K"], room_of(V, s, swing_points(ch), u["i"], S=Sc, k=len(ch["c"]))
        for key in ("t1", "t2", "place", "room", "risk", "floor", "ok"):
            x, y = a[key], c_[key]
            assert (x is None and y is None) or (x is not None and y is not None and (np.isclose(x, y) or (np.isnan(x) and np.isnan(y)))), (size, e, r, key, x, y)
        if R2ROWS[base][2]:
            f1, f2 = flow(m1, b, s), flow(cut(m1, b["end"][s["i1"]]), cut(b, b["end"][s["i1"]]), s)
            assert (np.isnan(f1) and np.isnan(f2)) or f1 == f2
        last = u["brk"] if u["brk"] is not None else int(np.searchsorted(b["end"], t[u["j"]], side="right")) - 1
        V = copy.copy(W)
        for k in ("t", "bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"): setattr(V, k, getattr(W, k)[:u["j"] + 1])
        head = {k: v[:last + 1] for k, v in b.items()}
        V.B = dict(W.B, M15=head)
        x = trade(V, s, e, base, events(head, 2.0), hist_of(head), min(hi, u["j"] + 1))
        assert (x["i"], x["j"], x["how"]) == (u["i"], u["j"], u["how"]) and np.isclose(x["pips"], u["pips"]), ("exit differs", size, e, r, x["j"], u["j"])
        print("identical", size, e, r, str(pd.Timestamp(t[u["i"]]) + pd.Timedelta("9h")), "T1", a["t1"], "T2", a["t2"], "K", a["ok"], u["how"], flush=True)
    print(size, "cut-off check identical for", len(pick), "trades")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
