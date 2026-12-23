import json

import pytest

from fx_monitor.execution.fills import ExecutionFill


def _fill(side, expected, actual, action="OPEN"):
    return ExecutionFill("EURUSD", side, action, expected, actual, 1000, expected,
                         expected + 0.00006, 0.6, "SIM-1", 100, 100, 100)


def test_slippage_sign():
    assert _fill("LONG", 1.10000, 1.10008).slippage_pips == pytest.approx(0.8)
    assert _fill("SHORT", 1.10000, 1.09998).slippage_pips == pytest.approx(0.2)
    assert _fill("LONG", 1.10000, 1.09995, "CLOSE").slippage_pips == pytest.approx(0.5)
    assert _fill("SHORT", 1.10000, 1.10005, "CLOSE").slippage_pips == pytest.approx(0.5)


def test_to_dict_round_trip():
    data = _fill("LONG", 1.1, 1.10008).to_dict()
    for key in ("slippage_pips", "latency_s", "spread_pips"):
        assert key in data
    assert json.loads(json.dumps(data)) == data and data["latency_s"] == 0
