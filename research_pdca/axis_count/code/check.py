"""python -B check.py : 20 random trades; signal, labels and exit rebuilt from cut-off data. EXPERIMENT."""
from ax import *
import copy
from e3 import signals, BARLEN
from small import set_wl, watch_lines, band_states

m1 = own.load(); pool, built = [], {}
for size in SIZES:
    C, got, _ = build(size)
    pool += [(size, x["entry"], x["year"], x["u"], x["lab"]) for x in got]
rng = np.random.default_rng(123)
pick = sorted(rng.choice(len(pool), size=20, replace=False))
done = 0
for size in SIZES:
    C = Ctx(size)                                              # reload: watch_lines globals belong to this size
    W = C.W; h, d, b, t = W.B["H4"], W.B["D"], W.B["M15"], W.t
    for q in pick:
        sz, e, y, u, full = pool[q]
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
        assert got["i2"] == s["i2"] and np.isclose(got["stop"], s["stop"]) and np.isclose(got["lo"], s["lo"]) and np.isclose(got["hi"], s["hi"])
        cbars = bars_until(m1, T)                              # minutes cut at T
        lab_cut = labels(cbars["H4"], h4_info(cbars["H4"]), cbars["H1" if size == "small" else "H4"], cb, got, sg, T)
        for k in ("l1", "D", "A", "Aw", "C", "flip_n", "n3", "nm", "leg"):
            assert lab_cut[k] == full[k], (k, lab_cut[k], full[k], size, e, T)
        assert np.isclose(lab_cut["pct"], full["pct"], equal_nan=True)
        last = u["brk"] if u["brk"] is not None else int(np.searchsorted(b["end"], t[u["j"]], side="right")) - 1
        V = copy.copy(W)
        for k in ("t", "bo", "bh", "bl", "bc", "ao", "ah", "al", "ac"): setattr(V, k, getattr(W, k)[:u["j"] + 1])
        head = {k: v[:last + 1] for k, v in b.items()}
        V.B = dict(W.B, M15=head)
        x = trade(V, s, e, "RC+N", events(head, 2.0), hist_of(head), min(C.E[y - 1][1], u["j"] + 1))
        assert (x["i"], x["j"], x["how"]) == (u["i"], u["j"], u["how"]) and np.isclose(x["pips"], u["pips"])
        done += 1
        print("identical", size, e, str(pd.Timestamp(t[u["i"]]) + pd.Timedelta("9h")), "l1", full["l1"], "pct", round(full["pct"], 1), "A", full["A"], "C", full["C"], "D", full["D"], flush=True)
print("cut-off check identical for", done, "of", len(pick), "trades; pool", len(pool))
