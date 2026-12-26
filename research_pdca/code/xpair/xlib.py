"""Cross-pair wrapper around the EURUSD code.  Nothing in ../ is edited: the data glob and PIP are repointed at run time."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.dont_write_bytecode = True

import data, features, methods, run_base, sim  # noqa: E402

OUT = data.ROOT / "research_pdca" / "out" / "xpair"
NEW = ["GBPUSD", "USDJPY", "AUDUSD", "EURJPY"]
_RAW, _FETCHED = data.RAW, data.FETCHED


class _Glob:
    def __init__(self, base, pair):
        self.base, self.pair = base, pair

    def glob(self, pattern):
        return self.base.glob(pattern.replace("EURUSD", self.pair))


def pip_of(pair):
    return 0.01 if pair.endswith("JPY") else 0.0001


def use_pair(pair):
    data.RAW, data.FETCHED = _Glob(_RAW, pair), _Glob(_FETCHED, pair)
    for m in (data, sim, methods, features, run_base):
        m.PIP = pip_of(pair)
    data._load.cache_clear()


def median_range_pips(pair):
    """Median bid high-low of valid trading days (weekday, >= 720 minutes), labels in 2022-2023, in the pair's pips."""
    use_pair(pair)
    m1 = data.load_m1()
    m1 = m1[m1.index < pd.Timestamp("2024-01-05")]
    g = m1.groupby(data.trading_day(m1.index))
    d = pd.DataFrame({"r": (g.bh.max() - g.bl.min()) / pip_of(pair), "n": g.size()})
    d = d[(d.index.weekday < 5) & (d.n >= methods.MIN_DAY_MINUTES) & (d.index.year.isin([2022, 2023]))]
    return float(d.r.median()), len(d)


FROZEN = {"SWEEP": {"min_risk_pips": 12.0, "pdir_filter": "with_or_noon", "last_bar_hour": 14},
          "ORB": {"last_signal_hour": 10, "skip_monday": True}}


def signals(ctx, method, rule, k=1.0):
    make = methods.METHODS[method]
    if rule == "original":
        return make(ctx)
    if rule == "frozen":
        return make(ctx, **FROZEN[method])
    assert rule == "scaled" and method == "SWEEP"  # ORB has none of the three pip thresholds
    p = FROZEN[method] | {"pierce_pips": 1.2 * k, "min_risk_pips": 12.0 * k}
    out = make(ctx, **p)
    for s in out:  # the 2-pip buffer is hard-coded in methods.py: move the stop by the difference
        s["stop"] -= s["side"] * 2 * (k - 1) * methods.PIP
    return out
