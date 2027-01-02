"""ランダムウォークでは、どの種類のトリガにも成績が出ないはず (出たら先読みを疑う)。

seed・本数・許容値 (3 標準誤差) は計画 1.8 の固定値。落ちても変えない。
"""

from collections import defaultdict

import numpy as np

from fx_monitor.research.c2.exits_c2 import exit_by_id_c2
from fx_monitor.research.c2.profiles import P_H1, P_M5, build_context_c2, build_store_c2
from fx_monitor.research.c2.triggers_c2 import LEVEL_KINDS, level_triggers
from fx_monitor.research.costs import COST_TAGS
from fx_monitor.research.sim import CLOSED, simulate
from tests.helpers.c2 import synth_h1
from tests.helpers.synth import make_h1_from_m5, make_m5


def _collect(out, ctx, profile, tf, exit_id):
    spec = exit_by_id_c2(profile.profile_id, exit_id)
    base = ctx.store.tfs[profile.base_tf].bars
    for t in level_triggers(ctx, profile, tf):
        if t.source != "REAL" or t.dup_of is not None:
            continue
        res = simulate(base, t, spec, COST_TAGS["zero"], ctx.pip, cost_tag="zero")
        if res.outcome in CLOSED:
            out[t.kind].append(res.r)


def _check(out, min_n):
    assert set(out) == set(LEVEL_KINDS)
    bad = []
    for kind in LEVEL_KINDS:
        r = np.array(out[kind])
        se = r.std(ddof=1) / np.sqrt(len(r))
        print(kind, len(r), round(float(r.mean()), 4), "se", round(float(se), 4),
              "z", round(float(r.mean() / se), 2))
        if not (len(r) >= min_n and abs(r.mean()) <= 3 * se):
            bad.append((kind, len(r), float(r.mean()), float(se)))
    assert bad == []


def test_random_walk_no_edge_per_kind_m5():
    out = defaultdict(list)
    for seed in (0, 1, 2):
        m5 = make_m5(6000, seed, sigma_pips=4.0)
        ctx = build_context_c2(P_M5, build_store_c2(P_M5, m5=m5, h1=make_h1_from_m5(m5)))
        _collect(out, ctx, P_M5, "M5", "X_P10_10")
    _check(out, 300)


def test_random_walk_no_edge_per_kind_h1():
    out = defaultdict(list)
    for seed in (0, 1, 2):
        ctx = build_context_c2(P_H1, build_store_c2(P_H1, m5=None, h1=synth_h1(4000, seed)))
        _collect(out, ctx, P_H1, "H1", "X_H20_20")
    _check(out, 100)
