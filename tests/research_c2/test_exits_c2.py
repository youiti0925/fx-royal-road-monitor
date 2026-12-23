"""プロファイル別の出口 (CYCLE2_PLAN 0B.3)。"""

import pytest

from fx_monitor.research import exits
from fx_monitor.research.c2.exits_c2 import EXITS_H1, EXITS_M5, exit_by_id_c2


def test_h1_exit_table():
    assert [e.exit_id for e in EXITS_H1] == [
        "X_H20_20", "X_H30_30", "X_HA10_10", "X_HA15_15", "X_HA10_20", "X_HA20_30",
        "X_HRR1", "X_HRR2", "X_HTIME24"]
    a = exit_by_id_c2("P_H1", "X_H20_20")
    assert (a.stop_mode, a.stop_val, a.target_mode, a.target_val, a.time_bars) \
        == ("PIPS", 20.0, "PIPS", 20.0, 48)
    b = exit_by_id_c2("P_H1", "X_HA20_30")
    assert (b.stop_mode, b.stop_val, b.target_mode, b.target_val, b.time_bars) \
        == ("ATR", 2.0, "ATR", 3.0, 48)
    with pytest.raises(KeyError):
        exit_by_id_c2("P_H1", "X_P10_10")


def test_m5_exits_are_c1():
    assert EXITS_M5 is exits.EXITS
