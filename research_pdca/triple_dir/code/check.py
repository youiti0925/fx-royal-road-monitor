"""python -B check.py : 20 random trades over sizes, entries, rows; signal, direction states, W value and exit rebuilt from cut-off data. EXPERIMENT."""
from td import *
import copy
from e3 import signals, BARLEN
from small import set_wl, watch_lines, band_states

rng = np.random.default_rng(123)
m = own.load(); done = 0
# pool over both sizes, then 20 picks
pool, ctx = [], {}
for size in ("small", "big"):
    C = Ctx(size); ctx[size] = C
    pool += [(size, e, row, u, C.E[y][1]) for e in ENTRIES for row in ROWS for y in (0, 1) for u in C.trades(e, row, y)]
pick = sorted(rng.choice(len(pool), size=20, replace=False))
for size in ("small", "big"):
    C = Ctx(size)                                              # reload: watch_lines globals belong to this size
    W = C.W; h, d, b, t = W.B["H4"], W.B["D"], W.B["M15"], W.t
    for q in pick:
        sz, e, row, u, hi = pool[q]
        if sz != size: continue
        s = u["sig"]; sg = u["side"]; T = b["end"][s["i"]]
        cut = lambda x, T_: {k: v[x["end"] <= T_] for k, v in x.items()}
        ch, cd, cb = cut(h, T), cut(d, T), cut(b, T)
        dum = {k: np.r_[v, v[-1:]] for k, v in ch.items()}
        for k in "ohl": dum[k][-1] = dum["c"][-1]
        dum["start"][-1] = T; dum["end"][-1] = T + BARLEN[size]
        set_wl(dum, cd)
        Sc = band_states(watch_lines(), ch["c"], ch["a"])
        set_wl(h, d)
        got = [x for x in signals(ch, cb, Sc, "LS" if e == "E2" else e) if x["i"] == s["i"] and x["side"] == sg and x["i1"] == s["i1"]]
        assert len(got) == 1, (e, len(got)); got = got[0]
        assert got["i2"] == s["i2"] and np.isclose(got["stop"], s["stop"]) and np.isclose(got["neck"], s["neck"])
        # direction states from minutes cut at the signal bar close
        cbars = bars_until(m, T)
        for name, tf in TF.items():
            full = C.D.at(name, T); st = states(cbars[tf])
            cs = st[-1] if st else (0, False, [])
            assert cs[0] == full[0] and cs[1] == full[1] and [(x[0], x[1], x[2]) for x in cs[2]] == [(x[0], x[1], x[2]) for x in full[2]], (name, T, cs, full)
        assert keep(C.D, T, sg, row)
        if row == "W":
            a, c_ = flow(C.m1, b, s), flow(cut(C.m1, b["end"][s["i1"]]), cut(b, b["end"][s["i1"]]), s)
            assert (np.isnan(a) and np.isnan(c_)) or a == c_
        r = "RC+N+W" if row == "W" else "RC+N"
        last = u["brk"] if u["brk"] is not None else int(np.searchsorted(b["end"], t[u["j"]], side="right")) - 1
        V = copy.copy(W)
        for k in ("t", "bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"): setattr(V, k, getattr(W, k)[:u["j"] + 1])
        head = {k: v[:last + 1] for k, v in b.items()}
        V.B = dict(W.B, M15=head)
        x = trade(V, s, e, r, events(head, 2.0), hist_of(head), min(hi, u["j"] + 1))
        assert (x["i"], x["j"], x["how"]) == (u["i"], u["j"], u["how"]) and np.isclose(x["pips"], u["pips"]), ("exit differs", x["j"], u["j"], x["how"], u["how"])
        done += 1
        print("identical", size, e, row, str(pd.Timestamp(t[u["i"]]) + pd.Timedelta("9h")), "D1/D2/D3", [C.D.at(n, T)[0] for n in TF], u["how"], flush=True)
print("cut-off check identical for", done, "of", len(pick), "trades; pool", len(pool))
