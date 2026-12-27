"""python -B check.py : 20 random entries rebuilt with every bar after the signal bar removed. EXPERIMENT."""
from common import *

rng = np.random.default_rng(123)
done = 0
out = []
for size, n in (("big", 6), ("small", 7), ("tiny", 7)):
    W, S = load(size); h, d, b, t = W.B["H4"], W.B["D"], W.B["M15"], W.t
    pts = swing_points(h)
    pool = [(e, q) for e in ENTRIES for q, s in enumerate(S[e]) if np.searchsorted(t, b["end"][s["i"]]) < len(t)]
    for z in sorted(rng.choice(len(pool), size=n, replace=False)):
        e, q = pool[z]; s = S[e][q]; sg = s["side"]
        st = s["u"] if e == "E3" else s["t"]                        # signal bar
        T = b["end"][st]; i = int(np.searchsorted(t, b["end"][s["i"]]))
        cut = lambda x: {k: v[x["end"] <= T] for k, v in x.items()}
        ch, cd, cb = cut(h), cut(d), cut(b)
        dum = {k: np.r_[v, v[-1:]] for k, v in ch.items()}          # one empty forming bar, as LS
        for k in "ohl": dum[k][-1] = dum["c"][-1]
        dum["start"][-1] = T; dum["end"][-1] = T + BARLEN[size]
        set_wl(dum, cd)
        Sc = band_states(watch_lines(), ch["c"], ch["a"])
        set_wl(h, d)
        kind = {"E1": "E1", "E2a": "E2a", "E2": "LS", "E3": "LS"}[e]
        got = signals(ch, cb, Sc, kind)
        if e == "E3":                                                # retest on the cut bars
            keep = []
            for u in got:
                status, info = retest(cb, u)
                if status == "ok": keep.append(dict(u, stop=u["stop"], t=u["t"], u=info["u"]))
            assert [KEY(x) + (x["u"],) for x in keep if x["u"] <= st] == [KEY(x) + (x["u"],) for x in S[e] if x["u"] <= st], (size, e, q, "signals")
            count = len([x for x in keep if x["u"] <= st]); mine = [x for x in keep if KEY(x) == KEY(s)]
        else:
            tt = s["t"]
            assert [KEY(x) for x in got] == [KEY(x) for x in S[e] if x["t"] <= tt], (size, e, q, "signals")
            count = len(got); mine = [x for x in got if KEY(x) == KEY(s)]
        assert len(mine) == 1 and np.isclose(mine[0]["stop"], s["stop"]), (size, e, q, "stop")
        entry = W.ao[i] if sg > 0 else W.bo[i]
        assert t[i] >= T
        a = places(W, s, entry, Sc, swing_points(ch), len(ch["c"]))
        full = places(W, s, entry, W.S4, pts, int(np.searchsorted(h["end"], t[i], side="right")))
        assert a == full, (size, e, q, "places", a, full)
        done += 1
        line = f"identical {size} {e} signal {pd.Timestamp(T) + pd.Timedelta('9h')} JST, signals so far {count}, stop {s['stop']:.3f}, T1 {a[0]}, T2 {a[1]}"
        out.append(line); print(line, flush=True)
out.append(f"cut-off check identical for {done} entries"); print(out[-1])
(RR / "tables/check.txt").write_text("\n".join(out) + "\n")
