import numpy as np
import pytest

from fx_monitor.execution.risk import AccountSpec, plan_trade_structural, position_size

PIP = 0.0001


def _plan(account, side="LONG", entry=1.1000, stop=1.0980, target=1.1040):
    return plan_trade_structural(side, entry, stop, target, account, PIP)


def test_position_size_matches_legacy_formula():
    assert position_size(10000, 1.1000, 1.0980, 0.01) == pytest.approx(50000.0)
    with pytest.raises(ValueError):
        position_size(0, 1.1, 1.098)
    with pytest.raises(ValueError):
        position_size(10000, 1.1, 1.1)


def test_jpy_account_eurusd():
    plan = _plan(AccountSpec("JPY", 1_000_000, 0.005, 150.0))
    assert plan.rejected is None and plan.units == 16000
    assert plan.risk_account == pytest.approx(4800.0) and plan.risk_account <= 5000
    assert plan.risk_pips == pytest.approx(20.0)


def test_usd_account_eurusd():
    plan = _plan(AccountSpec("USD", 10_000, 0.005))
    assert plan.units == 25000
    assert plan.risk_account == pytest.approx(50.0)


def test_rounds_down_never_up():
    rng = np.random.default_rng(1)
    accepted = 0
    for _ in range(200):
        account = AccountSpec("JPY", float(rng.uniform(1e4, 5e6)),
                              float(rng.uniform(0.001, 0.01)), float(rng.uniform(100, 180)))
        stop = 1.1 - float(rng.uniform(5, 80)) * PIP
        plan = _plan(account, stop=stop)
        assert plan.risk_account <= account.balance * account.risk_pct + 1e-9
        assert plan.units % account.unit_step == 0
        accepted += plan.rejected is None
    assert accepted > 50


def test_rejects_risk_over_1pct():
    plan = _plan(AccountSpec("JPY", 1_000_000, 0.011, 150.0))
    assert plan.rejected == "RISK_PCT_GT_MAX" and plan.units == 0


def test_rejects_over_max_units():
    plan = _plan(AccountSpec("JPY", 100_000_000, 0.005, 150.0), stop=1.0998)
    assert plan.rejected == "UNITS_GT_MAX" and plan.units == 0


def test_rejects_below_step():
    plan = _plan(AccountSpec("JPY", 10_000, 0.005, 150.0), stop=1.0950)
    assert plan.rejected == "UNITS_LT_STEP" and plan.units == 0


def test_stop_side():
    account = AccountSpec("JPY", 1_000_000, 0.005, 150.0)
    assert _plan(account, stop=1.1010).rejected == "STOP_SIDE"
    assert _plan(account, side="SHORT", stop=1.0990).rejected == "STOP_SIDE"


def test_reward_to_risk():
    assert _plan(AccountSpec("USD", 10_000)).reward_to_risk == pytest.approx(2.0)
