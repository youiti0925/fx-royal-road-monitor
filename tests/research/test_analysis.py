from pathlib import Path

import numpy as np

from fx_monitor.research import analysis as A

ROOT = Path(__file__).resolve().parents[2]


def _row(**kw):
    base = {"dup_of": None, "overlap": 0, "outcome": "TARGET"}
    base.update(kw)
    return base


def test_main_rows_filter():
    rows = [_row(dup_of="x"), _row(overlap=1), _row(outcome="NO_ENTRY"),
            _row(outcome="UNEVALUABLE"), _row(outcome="TARGET"), _row(outcome="STOP")]
    assert A.main_rows(rows) == rows[-2:]


def test_funnel_adds_up(small_state):
    state, result, _ = small_state
    for exit_id in ("X_P10_10", "X_RR1"):
        rows = A.funnel(state / "discovery", exit_id)
        assert sum(r["total"] for r in rows) == result.n_triggers
        for r in rows:
            assert r["total"] == (r["dup"] + r["no_entry"] + r["unevaluable"] + r["no_data"]
                                  + r["overlap"] + r["main"])


def _synthetic():
    rng = np.random.default_rng(0)
    rows = []
    for day in range(20):
        for i in range(20):
            a = i % 2
            r = 1.0 if rng.random() < (0.7 if a else 0.5) else -1.0
            rows.append({"tf": "M5", "r": r, "pips": r * 10, "t_close_k": day * 100 + i,
                         "week_id": day // 5, "day_id": day, "f_a": a,
                         "f_b": int(rng.integers(0, 2)), "f_rare": int(day == 0 and i < 10)})
    return rows


def test_factor_lift_synthetic():
    results, n_tests = A.factor_tests(_synthetic(), ["f_a", "f_b"], 4.0, tfs=("M5",))
    a, b = results
    assert n_tests == 2
    assert a["diff"] > 0 and a["p"] < 0.05 and a["verdict"] == "支持"
    assert b["verdict"] == "不支持" and b["bh"] is False


def test_insufficient_cells_not_tested():
    results, n_tests = A.factor_tests(_synthetic(), ["f_a", "f_rare"], 4.0, tfs=("M5",))
    rare = results[1]
    assert rare["n1"] == 10 and rare["verdict"] == "件数不足"
    assert rare["p"] is None and rare["bh"] is None
    assert n_tests == 1


def _c(n, lo, exp=0.1):
    return {"n": n, "win_rate": 0.6, "breakeven": 0.5, "exp_r": exp, "exp_r_lo_w": lo,
            "exp_r_hi_w": 0.4}


def _summary(a_cell, b_rows, c_cell):
    return {"slot_a": {"M5": {"2": _c(500, -0.1), "3": a_cell, "4": _c(10, None)}},
            "H5": {"rows": b_rows},
            "cells": [{"tf": "M15", "kind": "B2_BREAK",
                       "exits": {"X_P10_10": {"x1": c_cell}}}]}


def test_select_candidates_rules():
    bad = _c(500, -0.1)
    factor = {"bh": True, "n1": 200, "n0": 200, "lo": 0.02, "cell1": _c(200, 0.03), "tf": "M5",
              "col": "f_bar_pin", "name_ja": "ピンバー"}
    assert A.select_candidates(_summary(bad, [dict(factor, bh=False)], bad)) == []
    only_a = A.select_candidates(_summary(_c(150, 0.05), [], bad))
    assert [c["slot"] for c in only_a] == ["A"]
    assert only_a[0]["filter"] == {"col": "c_groups_tech", "op": ">=", "value": 3}
    every = A.select_candidates(_summary(_c(150, 0.05), [factor], _c(150, 0.02)))
    assert [c["slot"] for c in every] == ["A", "B", "C"]
    assert every[2]["kinds"] == ["B2_BREAK"] and every[2]["filter"] is None


def test_plan_prereg_file_matches():
    path = ROOT / "research_state/c1/prereg/analysis_plan_c1.json"
    assert path.read_text(encoding="utf-8") == A.plan_json()
