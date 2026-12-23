import dataclasses

from fx_monitor.execution.ledger import Ledger
from fx_monitor.execution.risk_gate import (GateLimits, GateResult, RiskState, evaluate,
                                            state_from_ledger)
from tests.execution.helpers import utc

# 2025-01-15 は水曜。NY 17:00 = 22:00Z
NOW = utc("2025-01-15T12:00")
TODAY = utc("2025-01-15T02:00")
YESTERDAY = utc("2025-01-14T21:00")
LAST_WEEK = utc("2025-01-10T12:00")


def _ledger(*closes, open_n=0):
    ledger = Ledger(None)
    for n, (t, r) in enumerate(closes):
        ledger.append("CLOSE", {"position_id": f"c{n}", "r": r, "pnl_account": 0.0,
                                "fill": {"fill_t": t + n}})
    for n in range(open_n):
        ledger.append("OPEN", {"position_id": f"o{n}"})
    return ledger


def _state(ledger, **kw):
    args = dict(spread_pips=0.6, base_spread_pips=0.6, s_event_block=False, data_ok=True)
    args.update(kw)
    return state_from_ledger(ledger, NOW, **args)


def _codes(result):
    return [b.code for b in result.blocks]


def test_daily_loss_from_ledger():
    state = _state(_ledger((TODAY, -1.0), (TODAY, -1.0)))
    assert state.r_today == -2.0
    assert evaluate(state).first_block == "DAILY_LOSS"
    state = _state(_ledger((YESTERDAY, -1.0), (YESTERDAY, -1.0)))
    assert state.r_today == 0.0 and evaluate(state).allow


def test_weekly_loss():
    state = _state(_ledger(*[(YESTERDAY, -1.0)] * 5))
    assert state.r_week == -5.0
    assert _codes(evaluate(state)) == ["WEEKLY_LOSS"]
    state = _state(_ledger(*[(LAST_WEEK, -1.0)] * 5))
    assert state.r_week == 0.0 and evaluate(state).allow


def test_consecutive_losses_today():
    state = _state(_ledger((TODAY, -1.0), (TODAY, -1.0), (TODAY, -1.0)))
    assert state.consecutive_losses_today == 3
    assert "CONSECUTIVE_LOSSES" in _codes(evaluate(state))
    state = _state(_ledger((TODAY, -1.0), (TODAY, 1.0), (TODAY, -1.0), (TODAY, -1.0)))
    assert state.consecutive_losses_today == 2
    assert "CONSECUTIVE_LOSSES" not in _codes(evaluate(state, GateLimits(daily_loss_r=-9.0)))


def test_all_reasons_recorded():
    result = evaluate(_state(_ledger(*[(TODAY, -1.0)] * 3, open_n=1)))
    assert len(result.blocks) == 3
    assert result.first_block == "DAILY_LOSS" and not result.allow


def test_spread_limit_in_pips():
    ledger = _ledger()
    assert _codes(evaluate(_state(ledger, spread_pips=2.0))) == ["SPREAD"]
    assert evaluate(_state(ledger, spread_pips=1.8)).allow
    assert _codes(evaluate(_state(ledger, spread_pips=None))) == ["SPREAD_MISSING"]
    assert _codes(evaluate(_state(ledger, data_ok=False))) == ["DATA"]


def test_event_block_and_unknown():
    ledger = _ledger()
    assert evaluate(_state(ledger, s_event_block=True)).first_block == "EVENT_S"
    result = evaluate(_state(ledger, s_event_block=None))
    assert _codes(result) == ["EVENT_UNKNOWN"]
    assert result.allow is True and result.first_block is None


def test_gate_can_only_hold():
    assert [f.name for f in dataclasses.fields(GateResult)] == ["allow", "first_block", "blocks"]
    assert "side" not in {f.name for f in dataclasses.fields(RiskState)}
