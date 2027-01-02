"""腕なしの確認。ランダムウォークでは成績が出ないはず (出たら先読みを疑う)。"""

from functools import lru_cache

import numpy as np

from fx_monitor.research.context import build_context
from fx_monitor.research.costs import COST_TAGS
from fx_monitor.research.exits import exit_by_id
from fx_monitor.research.sim import CLOSED, simulate
from fx_monitor.research.triggers import find_triggers
from fx_monitor.structure.asof import build_store
from tests.helpers.synth import make_h1_from_m5, make_m5


@lru_cache(maxsize=None)
def _results():
    spec = exit_by_id("X_P10_10")
    out = {"zero": [], "x1": []}
    for seed in (0, 1, 2):
        m5 = make_m5(6000, seed, sigma_pips=4.0)
        ctx = build_context(build_store(m5, make_h1_from_m5(m5)))
        real = [t for t in find_triggers(ctx, "M5")
                if t.source == "REAL" and t.dup_of is None]
        for tag in out:
            for t in real:
                res = simulate(m5, t, spec, COST_TAGS[tag], 1e-4, cost_tag=tag)
                if res.outcome in CLOSED:
                    out[tag].append(res.r)
    return out


def test_random_walk_has_no_edge():
    r = np.array(_results()["zero"])
    print("n", len(r), "mean_r", r.mean(), "win", np.mean(r > 0))
    assert len(r) >= 300
    assert abs(r.mean()) <= 0.15
    assert abs(np.mean(r > 0) - 0.5) <= 0.08


def test_random_walk_cost_shifts_expectancy_down():
    res = _results()
    diff = np.mean(res["x1"]) - np.mean(res["zero"])
    print("diff", diff)
    assert -0.20 <= diff <= -0.05
