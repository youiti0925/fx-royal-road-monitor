"""python prefix.py PAIR : recompute every ground and both entry variants from a 1-minute frame cut at the
decision time, compare with the full-data values.  Sample = 24 signals per pair, chosen so rare values occur."""
import json
import sys

from grounds import *

N = 24


def key(sig):
    return None if sig is None else (str(sig["signal_close"]), sig["side"], round(float(sig["stop"]), 7))


def main(pair):
    full = Pair(pair)
    sigs = full.signals("original")
    frozen = {s["signal_close"] for s in full.signals("frozen")}
    G = [full.grounds(s) for s in sigs]
    rng = np.random.default_rng(1)
    order = list(rng.permutation(len(sigs)))
    pick, seen = [], {}
    # greedy: cover every (ground, value) three times, then fill at random
    for i in order:
        if len(pick) >= N:
            break
        if any(seen.get((k, v), 0) < 3 for k, v in G[i].items() if k != "G9"):
            pick.append(i)
            for kv in G[i].items():
                seen[kv] = seen.get(kv, 0) + 1
    pick += [i for i in order if i not in pick][:N - len(pick)]
    res = {k: [0, 0] for k in ["signal", "frozen_member", *[k for k in G[0]], "G6_retest", "G7_m15"]}
    values, bad = {}, []

    def check(name, ok, i):
        res[name][0] += bool(ok)
        res[name][1] += 1
        if not ok:
            bad.append((name, str(sigs[i]["signal_close"])))
    m1 = full.mkt.m1
    for i in pick:
        s = sigs[i]
        T = s["signal_close"]
        t = Pair(pair, m1[m1.index < T])
        ts = next((x for x in t.signals("original") if x["signal_close"] == T), None)
        check("signal", key(ts) == key(s), i)
        check("frozen_member", any(x["signal_close"] == T for x in t.signals("frozen")) == (T in frozen), i)
        g = t.grounds(ts or s)
        for k, v in G[i].items():
            check(k, g[k] == v, i)
            values.setdefault(k, {}).setdefault(str(v), 0)
            values[k][str(v)] += 1
        j = full.h1.index.get_loc(s["meta"]["signal_bar"])
        for name, fn, none_cut in (("G6_retest", "retest", full.h1.index[min(j + 6, len(full.h1) - 1)] + H),
                                   ("G7_m15", "m15_confirm", T + 2 * H)):
            a = getattr(full, fn)(s)
            cut = none_cut if a is None else a["signal_close"]
            u = Pair(pair, m1[m1.index < cut])
            b = getattr(u, fn)(s)
            check(name, key(a) == key(b), i)
            values.setdefault(name, {}).setdefault("none" if a is None else "entry", 0)
            values[name]["none" if a is None else "entry"] += 1
    json.dump({"res": res, "values": values, "bad": bad}, open(OUT / f"prefix_{pair}.json", "w"))
    print(pair, res, bad[:10])


if __name__ == "__main__":
    main(sys.argv[1])
