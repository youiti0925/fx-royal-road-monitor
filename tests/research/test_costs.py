from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fx_monitor.research.costs import (
    COST_AUTO,
    COST_X2,
    ZERO_COST,
    breakeven_win_rate_net,
    cost_table_json,
    round_trip_cost_pips,
    spread_pips,
)

ROOT = Path(__file__).resolve().parents[2]


def _t(text):
    return int(datetime.fromisoformat(text).timestamp())


def test_spread_priority():
    noon = _t("2026-11-04T12:00:00Z")
    assert spread_pips(noon, COST_AUTO) == 0.6
    assert spread_pips(_t("2026-11-04T03:00:00Z"), COST_AUTO) == 1.0
    assert spread_pips(_t("2026-11-04T22:00:00Z"), COST_AUTO) == 2.5
    assert spread_pips(_t("2026-11-08T23:30:00Z"), COST_AUTO) == 2.5
    assert spread_pips(noon, COST_X2) == 1.2
    assert spread_pips(noon, ZERO_COST) == 0.0


def test_round_trip_and_breakeven():
    noon = _t("2026-11-04T12:00:00Z")
    assert round_trip_cost_pips(COST_AUTO, noon, stop_exit=False) == 0.8
    assert round_trip_cost_pips(COST_AUTO, noon, stop_exit=True) == 1.3
    assert breakeven_win_rate_net(5, 5, 0.5) == 5.5 / 10.5
    assert breakeven_win_rate_net(10, 10, 0.5) == 10.5 / 20.5
    assert breakeven_win_rate_net(3, 3, 0.5) == 3.5 / 6.5


def test_cost_prereg_file_matches():
    text = (ROOT / "research_state/c1/prereg/cost_c1.json").read_text(encoding="utf-8")
    assert text == cost_table_json()
    assert '"assumption": true' in text
