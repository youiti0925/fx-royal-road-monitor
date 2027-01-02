"""段階 2 のトリガ (CYCLE2_PLAN 2.9)。成績は出さない (ランダムウォークを除く)。"""

from collections import defaultdict
from functools import lru_cache

import numpy as np

from fx_monitor.market.bars import completed_upto
from fx_monitor.research.c2.exits_c2 import exit_by_id_c2
from fx_monitor.research.c2.params_c2 import ALL_KINDS, LINE_KINDS
from fx_monitor.research.c2.profiles import P_H1, P_M5, build_context_c2, build_store_c2
from fx_monitor.research.c2.triggers_c2 import find_triggers_c2, level_triggers
from fx_monitor.research.costs import COST_TAGS
from fx_monitor.research.sim import CLOSED, mark_overlap, simulate
from fx_monitor.research.triggers import KINDS
from tests.helpers.c2 import small_h1_ctx, small_m5_ctx_c2
from tests.helpers.realdata import real_h1, small_real
from tests.helpers.synth import make_h1_from_m5, make_m5


@lru_cache(maxsize=None)
def _h1():
    return find_triggers_c2(small_h1_ctx(), P_H1, "H1")


def _key(rows, last):
    return {(t.id, t.stop, t.dup_of, t.attrs) for t in rows if t.k <= last}


def test_all_kinds_known():
    for rows in (_h1(), find_triggers_c2(small_m5_ctx_c2(), P_M5, "M5")):
        assert {t.kind for t in rows} <= set(ALL_KINDS)
        assert len({t.id for t in rows}) == len(rows)
        by_id = {t.id: t for t in rows}
        for t in rows:
            attrs = dict(t.attrs)
            assert {"t_stop_dist_pips", "t_stop_dist_atr", "t_stop_ge_5x_cost",
                    "t_cluster_n"} <= set(attrs)
            if t.dup_of is not None:
                rep = by_id[t.dup_of]
                assert (rep.k, rep.kind, rep.side, rep.source) == (t.k, t.kind, t.side, t.source)


def test_truncation_invariance_all():
    store = build_store_c2(P_H1, m5=None, h1=real_h1().slice(0, 2400))
    short = find_triggers_c2(build_context_c2(P_H1, store), P_H1, "H1")
    assert _key(short, 2399) and _key(short, 2399) == _key(_h1(), 2399)

    m5, h1 = small_real()
    cut = m5.slice(0, int(len(m5) * 0.8))
    h1_cut = h1.slice(0, completed_upto(h1, int(cut.t_close[-1])))
    ctx = build_context_c2(P_M5, build_store_c2(P_M5, m5=cut, h1=h1_cut))
    for tf in P_M5.trigger_tfs:
        last = ctx.store.asof_index(tf, int(cut.t_close[-1]))
        a = find_triggers_c2(ctx, P_M5, tf)
        b = find_triggers_c2(small_m5_ctx_c2(), P_M5, tf)
        assert _key(a, last) and _key(a, last) == _key(b, last)


def test_line_placebo_rows_exist():
    assert [t for t in _h1() if t.source == "PLACEBO" and t.kind == "LB1_TOUCH"]


def test_level_triggers_unchanged_by_stage2():
    """行は段階 1 と同じ。並びだけ第 2 周の順 (同じ足・種類・向きの中は id の順)。"""
    mine = [t for t in _h1() if t.kind in KINDS]
    level = level_triggers(small_h1_ctx(), P_H1, "H1")
    assert mine == sorted(level, key=lambda t: (t.k, t.source != "REAL", KINDS.index(t.kind),
                                                t.side, t.id))


def test_null_random_walk_lines():
    groups = defaultdict(list)
    spec = exit_by_id_c2("P_M5", "X_P10_10")
    for seed in (0, 1, 2):
        m5 = make_m5(6000, seed, sigma_pips=4.0)
        ctx = build_context_c2(P_M5, build_store_c2(P_M5, m5=m5, h1=make_h1_from_m5(m5)))
        rows = [t for t in find_triggers_c2(ctx, P_M5, "M5")
                if t.source == "REAL" and t.dup_of is None
                and (t.kind in LINE_KINDS or t.kind == "PN_BREAK")]
        base = ctx.store.tfs["M5"].bars
        results = [simulate(base, t, spec, COST_TAGS["zero"], ctx.pip, cost_tag="zero")
                   for t in rows]
        for res, t in zip(mark_overlap(results, {t.id: t for t in rows}), rows):
            if res.outcome in CLOSED and not res.overlap:
                groups["LINE" if t.kind in LINE_KINDS else "PN"].append(res.r)
    stats = {}
    for name, values in groups.items():
        r = np.array(values)
        se = r.std(ddof=1) / np.sqrt(len(r))
        stats[name] = (len(r), float(r.mean()), float(se))
        print(name, len(r), round(float(r.mean()), 4), "se", round(float(se), 4),
              "z", round(float(r.mean() / se), 2))
    n, mean, se = stats["LINE"]
    assert n >= 100 and abs(mean) <= 3 * se
    n, mean, se = stats["PN"]
    if n >= 30:  # 足りない時は件数だけ出す
        assert abs(mean) <= 3 * se
