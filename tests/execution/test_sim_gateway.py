from functools import lru_cache

import numpy as np
import pytest

from fx_monitor.execution.fills import ExecutionFill
from fx_monitor.execution.sim_gateway import SimGateway
from fx_monitor.market.bars import load_ohlc_csv
from fx_monitor.research import sim
from fx_monitor.research.c2.exits_c2 import exit_by_id_c2
from fx_monitor.research.costs import COST_TAGS
from fx_monitor.research.triggers import Trigger
from tests.execution.helpers import utc
from tests.helpers.c2 import _H1_CSV

PIP = 0.0001
SPEC = exit_by_id_c2("P_H1", "X_H20_20")


@lru_cache(maxsize=None)
def _bars():
    return load_ohlc_csv(_H1_CSV, "H1")


def _trig(bars, k, side="LONG", n=0):
    t = int(bars.t_close[k])
    c = float(bars.c[k])
    sign = 1 if side == "LONG" else -1
    return Trigger(f"T{n}-{k}", "T1_BREAK_RETEST", "H1", k, t, side, "REAL", "o", "f", "l", "g",
                   c, c - sign * 20 * PIP, 10.0, t + 48 * 3600, None, ())


def _gateway(tag="x1"):
    return SimGateway(COST_TAGS[tag], tag, PIP)


def _noon_k():
    bars = _bars()
    return int(np.searchsorted(bars.t, utc("2025-01-15T12:00"))) - 1


def test_open_uses_research_costs():
    bars, k = _bars(), _noon_k()
    for tag, want in (("x1", 0.8 * PIP), ("zero", 0.0)):
        fill, res = _gateway(tag).open(_trig(bars, k), SPEC, bars.slice(0, k + 2))
        assert isinstance(fill, ExecutionFill) and fill.units == 0 and fill.action == "OPEN"
        assert fill.actual_price - fill.expected_price == pytest.approx(want)
        assert fill.expected_price == float(bars.o[k + 1])
        assert res.entry == fill.actual_price


def test_no_entry_passthrough():
    bars = _bars()
    k = int(np.searchsorted(bars.t, utc("2025-01-17T20:00"))) - 1  # 金曜 NY 15:00
    out = _gateway().open(_trig(bars, k), SPEC, bars.slice(0, k + 2))
    assert isinstance(out, sim.SimResult)
    assert (out.outcome, out.reason) == ("NO_ENTRY", "WEEK_EDGE")
    out = _gateway().open(_trig(bars, k), SPEC, bars.slice(0, k + 1))  # ENTRY の足がまだ無い
    assert isinstance(out, sim.SimResult) and out.outcome == "NO_DATA"


def test_poll_closes_same_as_full_sim():
    bars = _bars()
    rng = np.random.default_rng(7)
    ks = sorted(rng.choice(np.arange(500, len(bars) - 200), size=200, replace=False).tolist())
    n_closed = 0
    for n, k in enumerate(ks):
        trig = _trig(bars, k, "LONG" if n % 2 else "SHORT", n)
        full = sim.simulate(bars, trig, SPEC, COST_TAGS["x1"], PIP, cost_tag="x1")
        if full.outcome not in sim.CLOSED:
            continue
        gateway = _gateway()
        got = None
        for j in range(k + 1, k + 150):
            got = gateway.poll({"trig": trig, "spec": SPEC, "units": 1000}, bars.slice(0, j + 1))
            if got is not None:
                break
        fill, res = got
        assert (res.outcome, res.exit, res.pips, res.r) == (full.outcome, full.exit, full.pips,
                                                            full.r)
        assert fill.action == "CLOSE" and fill.units == 1000 and fill.actual_price == full.exit
        n_closed += 1
    assert n_closed > 150


def test_slice_window_same_result():
    bars = _bars()
    for k in range(1000, 1400, 13):
        trig = _trig(bars, k)
        args = (trig, SPEC, COST_TAGS["x1"], PIP)
        assert sim.simulate(bars, *args) == sim.simulate(bars.slice(k - 2, len(bars)), *args)


def test_stop_first_when_both():
    bars, k = _bars(), _noon_k()
    small = bars.slice(0, k + 2)
    small.h[k + 1] = small.o[k + 1] + 100 * PIP
    small.l[k + 1] = small.o[k + 1] - 100 * PIP
    trig = _trig(small, k)
    _fill, res = _gateway().open(trig, SPEC, small)
    assert res.outcome == "STOP"
    fill, res = _gateway().poll({"trig": trig, "spec": SPEC, "units": 1}, small)
    assert res.outcome == "STOP" and fill.expected_price == res.stop
