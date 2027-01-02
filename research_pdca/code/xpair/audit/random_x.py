"""Auditor's random-entry baseline: per trade 1000 random days of the trade's own sub-span, same UTC hour, side,
stop/target distance and exit rule.  Saves the draws matrix so pooled percentiles can be formed.
Usage: python random_x.py PAIR"""
import sys
import numpy as np
import pandas as pd
from indep_x import World, OUT, LOCK

SPANS = [(pd.Timestamp("2022-01-01"), pd.Timestamp("2024-01-01")), (pd.Timestamp("2024-01-01"), LOCK), (LOCK, pd.Timestamp("2027-01-01"))]


def fast_walk(w, i, side, stop, target, dl):
    A, ts = w.A, w.ts
    j = int(np.searchsorted(ts, np.datetime64(dl, "ns")))
    wl = int(w.week_last[i])
    end = min(j, wl + 1)
    if side > 0:
        hs, ht = A["bl"][i:end] <= stop, A["bh"][i:end] >= target
    else:
        hs, ht = A["ah"][i:end] >= stop, A["al"][i:end] <= target
    n = end - i
    ks = int(hs.argmax()) if n and hs.any() else n
    kt = int(ht.argmax()) if n and ht.any() else n
    if ks < n and ks <= kt:
        k = i + ks
        return min(stop, A["bo"][k]) if side > 0 else max(stop, A["ao"][k])
    if kt < n:
        return target
    if j <= wl:
        return A["bo"][j] if side > 0 else A["ao"][j]
    return A["bc"][wl] if side > 0 else A["ac"][wl]


def run(pair, method, rule, w, rng):
    f = OUT / f"aud_{pair}_{method}_{rule}.csv"
    if not f.exists():
        return
    tr = pd.read_csv(f, parse_dates=["entry_time", "signal_close"])
    days = pd.DatetimeIndex(sorted(set(w.m.index.normalize())))
    days = days[days.weekday < 5]
    pools = {}
    draws = np.zeros((1000, len(tr)))
    for c, t in enumerate(tr.itertuples(index=False)):
        s = next(k for k, (a, b) in enumerate(SPANS) if a <= t.signal_close < b)
        h = t.entry_time.hour
        if (s, h) not in pools:
            a, b = SPANS[s]
            cand = [(w.entry(d + pd.Timedelta(hours=h)), d) for d in days[(days >= a) & (days < b)]]
            pools[s, h] = [(i, d) for i, d in cand if i is not None]
        pool = pools[s, h]
        picks = rng.integers(0, len(pool), 1000)
        sd, td = abs(t.entry - t.stop), abs(t.target - t.entry)
        res = {}
        for u in np.unique(picks):
            i, d = pool[u]
            ts = pd.Timestamp(w.ts[i])
            dl = ts + pd.Timedelta(hours=24) if method == "SWEEP" else ts.normalize() + pd.Timedelta(hours=16)
            e = w.A["ao"][i] if t.side > 0 else w.A["bo"][i]
            px = fast_walk(w, i, t.side, e - t.side * sd, e + t.side * td, dl)
            res[u] = (t.side * (px - e) / w.pip - 0.3) / (sd / w.pip)
        draws[:, c] = [res[u] for u in picks]
    np.save(OUT / f"rand_{pair}_{method}_{rule}.npy", draws)
    print(pair, method, rule, len(tr), f"actual {tr.R.mean():+.3f} random {draws.mean():+.3f} pct {(draws.mean(1) < tr.R.mean()).mean()*100:.0f}", flush=True)


if __name__ == "__main__":
    pair = sys.argv[1]
    rng = np.random.default_rng(777)
    if pair == "EURUSD":
        w = World(pair); w.ts = w.ts.astype("datetime64[ns]")  # ORB only (CONFIRM already opened for ORB); SWEEP not touched here
        for rule in ("original", "frozen"):
            run(pair, "ORB", rule, w, rng)
    else:
        w = World(pair); w.ts = w.ts.astype("datetime64[ns]")  # speed only: avoids a unit cast per search
        for method in ("ORB", "SWEEP"):
            for rule in ("original", "frozen", "scaled"):
                run(pair, method, rule, w, rng)
