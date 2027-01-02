"""関門の効果 (CYCLE2_PLAN 3.5・3.9)。"""

import numpy as np
import pytest

from fx_monitor.research.c2.gate_effect import GATES, gate_effect

_GATE = ("G_X", "flag", "==", 0, "テスト")


def test_protected_and_cost():
    rows = [{"r": r, "flag": 0} for r in (-1.0, -1.0, 1.0, -0.5)]
    rows += [{"r": 0.2, "flag": 1} for _ in range(6)]
    g = gate_effect(rows, _GATE, np.arange(10))
    assert (g.n_total, g.n_skipped, g.protected_n, g.cost_n, g.kept_n) == (10, 4, 3, 1, 6)
    assert g.protected_r == 2.5 and g.cost_r == 1.0 and g.net_r == 1.5
    assert g.exp_kept == pytest.approx(0.2)
    assert g.lo_a is None and g.hi_a is None  # 見送りが 30 未満


def test_unknown_not_skipped():
    rows = [{"r": -1.0, "flag": None}, {"r": 1.0, "flag": 0}, {"r": 1.0, "flag": 1}]
    g = gate_effect(rows, _GATE, np.arange(3))
    assert g.n_unknown == 1 and g.n_skipped == 1 and g.kept_n == 2


def test_five_gates():
    assert len(GATES) == 5
    assert [g[0] for g in GATES] == ["G_EVENT_S", "G_HTF_NONE", "G_STOP_COST", "G_SESSION",
                                     "G_CONFL_LT2"]
