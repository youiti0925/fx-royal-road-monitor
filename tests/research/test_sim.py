import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from fx_monitor.research.costs import COST_AUTO, COST_TAGS
from fx_monitor.research.exits import exit_by_id
from fx_monitor.research.sim import CLOSED, SimResult, mark_overlap, simulate, simulate_reference
from fx_monitor.research.triggers import find_triggers
from tests.helpers.realdata import small_ctx
from tests.helpers.scripts import make_trigger, m5_for_sim

PIP = 1e-4
EXAMPLES = json.loads((Path(__file__).parent / "fixtures/sim_examples_c1.json").read_text())
HEAD = (1.10000, 1.10000, 1.10000, 1.10000)  # トリガ足
QUIET = (1.10000, 1.10030, 1.09980, 1.10020)


def _run(rows, side="LONG", exit_id="X_RR1", cost_tag="x1", start="2026-11-04T12:00:00Z",
         fn=simulate, **kw):
    m5 = m5_for_sim([HEAD] + list(rows), start)
    t_close = int(m5.t_close[0])
    kw.setdefault("stop", 1.09908 if side == "LONG" else 1.10098)
    trig = make_trigger(side=side, t_close_k=t_close, **kw)
    res = fn(m5, trig, exit_by_id(exit_id), COST_TAGS[cost_tag], PIP, cost_tag=cost_tag)
    other = simulate_reference(m5, trig, exit_by_id(exit_id), COST_TAGS[cost_tag], PIP,
                               cost_tag=cost_tag)
    assert res == other
    return res


@pytest.mark.parametrize("ex", EXAMPLES, ids=[e["name"] for e in EXAMPLES])
def test_sim_examples(ex):
    res = _run(ex["bars"], ex["side"], ex["exit_id"], stop=ex["trig"]["stop"],
               atr_pips=ex["trig"]["atr_pips"], tf=ex["trig"]["tf"])
    want = ex["expect"]
    assert res.outcome == want["outcome"]
    assert res.ambiguous is want["ambiguous"]
    for name in ("entry", "exit", "pips", "r"):
        got = getattr(res, name)
        if want[name] is None:
            assert got is None
        else:
            assert abs(got - want[name]) < 1e-9
    if ex["name"].startswith("08"):
        assert res.bars_held == 6
    if ex["name"].startswith("09"):
        assert res.reason == "STOP_LT_5"


def test_sim_examples_count():
    assert len(EXAMPLES) == 12


def test_same_bar_stop_first():
    res = _run([(1.10000, 1.10100, 1.09880, 1.09950)], "SHORT")
    assert (res.outcome, res.ambiguous) == ("STOP", True)
    assert abs(res.exit - 1.10103) < 1e-9
    assert res.r < -1.0


def test_no_entry_gap_and_week_edge():
    m5 = m5_for_sim([HEAD, QUIET])
    trig = make_trigger(t_close_k=int(m5.t[1]) - 1200)
    res = simulate(m5, trig, exit_by_id("X_P10_10"), COST_AUTO, PIP)
    assert (res.outcome, res.reason, res.r) == ("NO_ENTRY", "ENTRY_GAP", None)
    # ENTRY の足が NY 金曜 15:30 (20:30 UTC, EST)
    res = _run([QUIET], start="2026-11-06T20:25:00Z")
    assert (res.outcome, res.reason) == ("NO_ENTRY", "WEEK_EDGE")


def test_stop_side_no_entry():
    res = _run([QUIET], stop=1.1001)
    assert (res.outcome, res.reason) == ("NO_ENTRY", "STOP_SIDE")


def test_friday_cutoff_exit():
    # トリガ足 13:55 NY、ENTRY は 14:00 NY (19:00 UTC, EST)
    res = _run([QUIET] * 60, start="2026-11-06T18:55:00Z", exit_id="X_P10_10")
    assert (res.outcome, res.reason) == ("WEEKEND", "FRIDAY")
    assert res.exit_t == 1794002100  # 2026-11-06T21:55:00Z = NY 16:55
    assert abs(res.exit - QUIET[0]) < 1e-12
    assert res.bars_held == 36


def test_gap_forced_exit_and_no_data():
    m5 = m5_for_sim([HEAD, QUIET, QUIET])
    gapped = m5_for_sim([HEAD, QUIET, QUIET, QUIET])
    t = gapped.t.copy()
    t[3] += 2400
    gapped = type(gapped)(gapped.tf, t, t + 300, gapped.o, gapped.h, gapped.l, gapped.c,
                          gapped.n_src)
    spec = exit_by_id("X_P10_10")
    trig = make_trigger(t_close_k=int(m5.t_close[0]))
    for fn in (simulate, simulate_reference):
        res = fn(gapped, trig, spec, COST_AUTO, PIP)
        assert (res.outcome, res.reason, res.bars_held) == ("WEEKEND", "GAP", 2)
        assert abs(res.exit - QUIET[3]) < 1e-12
        res = fn(m5, trig, spec, COST_AUTO, PIP)
        assert (res.outcome, res.r, res.pips) == ("NO_DATA", None, None)


def test_unevaluable_independent_of_cost():
    for stop, atr in ((1.09960, 2.0), (1.09949, 4.99), (1.09950, 5.0), (1.09908, 10.0)):
        for exit_id in ("X_RR1", "X_A10_10"):
            out = {_run([QUIET] * 3, exit_id=exit_id, cost_tag=tag, stop=stop,
                        atr_pips=atr).outcome == "UNEVALUABLE" for tag in ("zero", "x1", "x2")}
            assert len(out) == 1


@lru_cache(maxsize=None)
def _real_triggers():
    return tuple(find_triggers(small_ctx(), "M5"))


def test_cost_monotone():
    m5 = small_ctx().store.tfs["M5"].bars
    real = [t for t in _real_triggers() if t.source == "REAL" and t.dup_of is None]
    pick = np.random.default_rng(0).choice(len(real), size=300, replace=False)
    spec = exit_by_id("X_P10_10")
    totals = {"zero": [], "x1": [], "x2": []}
    same = 0
    for n in sorted(pick.tolist()):
        res = {tag: simulate(m5, real[n], spec, COST_TAGS[tag], PIP, cost_tag=tag)
               for tag in totals}
        if not all(x.outcome in CLOSED for x in res.values()):
            continue
        for tag, x in res.items():
            totals[tag].append(x.r)
        if len({(x.outcome, x.bars_held) for x in res.values()}) == 1:  # 同じ足・同じ種類
            same += 1
            assert res["zero"].r >= res["x1"].r - 1e-9
            assert res["x1"].r >= res["x2"].r - 1e-9
    assert same > 50  # 比較が空でないこと
    assert np.mean(totals["zero"]) >= np.mean(totals["x1"]) >= np.mean(totals["x2"])


def test_sim_fast_equals_reference():
    m5 = small_ctx().store.tfs["M5"].bars
    trig = _real_triggers()
    assert len(trig) >= 2000
    pick = np.random.default_rng(1).choice(len(trig), size=2000, replace=False)
    outcomes = set()
    for exit_id in ("X_RR1", "X_P10_10", "X_A10_10_T12"):
        spec = exit_by_id(exit_id)
        for n in sorted(pick.tolist()):
            fast = simulate(m5, trig[n], spec, COST_AUTO, PIP)
            assert fast == simulate_reference(m5, trig[n], spec, COST_AUTO, PIP)
            outcomes.add(fast.outcome)
    assert {"TARGET", "STOP", "TIMEOUT", "UNEVALUABLE"} <= outcomes


def _result(tid, entry_t, exit_t, outcome="TARGET"):
    return SimResult(tid, "X_P10_10", "x1", outcome, "", entry_t, 1.1, 1.0, 1.2, exit_t, 1.2,
                     1.0, 1.0, 1.0, 1, False, 1.0, 1.0)


def test_mark_overlap():
    res = [_result("a", 100, 200), _result("b", 150, 250), _result("c", 200, 300),
           _result("d", 150, 250), _result("e", 150, None, "NO_ENTRY")]
    trig = {x: make_trigger(id=x, dup_of="a" if x == "d" else None) for x in "abcde"}
    out = mark_overlap(res, trig)
    assert [x.trigger_id for x in out] == list("abcde")
    assert [x.overlap for x in out] == [False, True, False, False, False]


def test_mfe_mae():
    res = _run(EXAMPLES[0]["bars"])
    assert abs(res.mfe_pips - 10.2) < 1e-9
    assert abs(res.mae_pips - 1.8) < 1e-9
