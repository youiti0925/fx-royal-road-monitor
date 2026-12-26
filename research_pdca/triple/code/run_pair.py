"""Scan one pair (both sides). Writes cache/{pair}_scan.pkl. No outcomes."""
import pickle
import sys
import time

import numpy as np

import data as D
import engine as E


def main(pair):
    t = time.time()
    m1 = D.load_m1(pair)
    now = int(m1["ts"][-1]) + 60
    assert now <= D.T_MAX
    cands, legs, states = [], {}, []
    ev = E.load_events()
    for s in (1, -1):
        ctx = E.Ctx(pair, s, m1, now, ev)
        c, lg = ctx.scan()
        sw = E.state_names(s)
        for lid, v in lg.items():
            v["ev"] = {(a, z, sw.get(d1, d1) if s == -1 else d1, sw.get(w1, w1) if s == -1 else w1)
                       for a, z, d1, w1 in v["ev"]}
            v["side"] = "BUY" if s == 1 else "SELL"
        legs.update(lg)
        cands += [E.unmirror(r) for r in c]
        if s == 1:  # F0: state shares on completed M15 bars
            end = ctx.b["M15"]["end"]
            yr = end.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
            for tf in ("W1", "D1", "H4", "H1"):
                idx = np.searchsorted(ctx.b[tf]["end"], end, side="right") - 1
                st = np.where(idx >= 0, ctx.st[tf][np.maximum(idx, 0)], D.UNKNOWN).astype(str)
                for y in np.unique(yr):
                    m = yr == y
                    for name in (D.UP, D.DOWN, D.RANGE, D.BROKEN, D.UNKNOWN):
                        states.append((pair, int(y), tf, name, int((st[m] == name).sum()), int(m.sum())))
        print(pair, s, len(c), len(lg), f"{time.time() - t:.0f}s", flush=True)
    with open(f"{D.CACHE}/{pair}_scan.pkl", "wb") as f:
        pickle.dump(dict(cands=cands, legs=legs, states=states), f)


if __name__ == "__main__":
    main(sys.argv[1])
