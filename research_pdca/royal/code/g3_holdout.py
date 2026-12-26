"""One-shot check of a single pre-stated rule on the six pairs never used to find it.

RULE (unchanged from grounds.py): ORB original AND G3_broke == "yes".
PASS, fixed before running: pooled mean R > 0 with month-bootstrap 95% lower bound > 0,
AND better than G3 == "no", AND positive in at least 4 of 6 pairs.  No variant is tried afterwards.
Caveat: the plain ORB result on these pairs is already known (-0.053R); the G3 split on them is not.
"""
import sys
from multiprocessing import Pool

import grounds
from grounds import *
from build import one

HD = ROOT / "data" / "ohlc" / "fxcm_m1_holdout"
HOLD = ["USDCAD", "NZDUSD", "USDCHF", "EURGBP", "GBPJPY", "AUDJPY"]


def run(pair):
    m1 = None
    if pair in HOLD:
        xlib.use_pair(pair)  # resets the paths, so repoint after it and hand the frame over
        grounds.PAIRS = PAIRS + HOLD
        data.RAW = xlib._Glob(HD, pair)
        data.FETCHED = xlib._Glob(HD / "none", pair)
        data._load.cache_clear()
        m1 = data.load_m1()
    p = Pair(pair, m1)
    rows = []
    for s in p.signals("original"):
        span = next((k for k, (a, b) in SPANS.items() if a <= s["signal_close"] < b), None)
        b = one(p.mkt, s) if span else {"why": "span"}
        if not b["why"]:
            rows.append({"pair": pair, "period": span, "signal_close": s["signal_close"], "side": s["side"], "R": b["R"],
                         "pips": b["pips"], "G3": p.grounds(s)["G3_broke"]})
    return pd.DataFrame(rows)


def stat(d, rng, months):
    if not len(d):
        return "n=0"
    g = d.groupby(d.signal_close.dt.to_period("M")).R.agg(["sum", "size"]).reindex(months, fill_value=0).values
    k = rng.integers(0, len(g), (10000, len(g)))
    q = np.nanpercentile(g[k, 0].sum(1) / np.maximum(g[k, 1].sum(1), 1), [2.5, 97.5])
    w, l = d.R[d.R > 0].mean(), -d.R[d.R <= 0].mean()
    cum = d.sort_values("signal_close").R.cumsum()
    return (f"n={len(d)} win={100 * (d.R > 0).mean():.1f} BE={100 * l / (w + l):.1f} meanR={d.R.mean():+.3f} "
            f"[{q[0]:+.3f},{q[1]:+.3f}] maxDD={(cum.cummax().clip(lower=0) - cum).max():.1f}")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        d = run("EURUSD")
        print(d.groupby(["period", "G3"]).R.agg(["size", "mean"]))
        sys.exit()
    f = OUT / "g3_holdout_trades.csv"
    assert not f.exists(), "already run once"
    with Pool(3) as pool:
        d = pd.concat(pool.map(run, HOLD, chunksize=1))
    d.to_csv(f, index=False)
    rng, months = np.random.default_rng(20261223), pd.period_range("2022-01", "2026-12", freq="M")
    print("ALL", stat(d, rng, months))
    for v in ("yes", "no"):
        x = d[d.G3 == v]
        print("G3", v, stat(x, rng, months))
        for col in ("period", "pair"):
            for k, y in x.groupby(col):
                print("   ", k, stat(y, rng, months))
