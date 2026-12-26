"""候補の関門と検証 (CYCLE2_PLAN 3.4・3.9)。"""

import shutil

import pytest

from fx_monitor.research.c2.analysis_c2 import (
    ValidationAlreadyRun,
    read_log,
    run_validation_c2,
    select_candidates_c2,
    verdict_validation_c2,
)
from fx_monitor.research.c2.profiles import P_H1
from fx_monitor.research.c2.provenance import make_provenance, write_manifest
from tests.helpers.c2 import build_small, built_h1, small_p_h1

_ROOT_HASH = "0" * 64


def _cell(**kw):
    base = {"n": 150, "lo_a": 0.02, "lo_b": 0.01, "exp_r": 0.1, "warnings": [],
            "exp_r_x2": 0.05, "exp_r_swap": 0.05}
    return {**base, **kw}


def _summary(cells=(), f7=()):
    return {"slot_a": {"H1": {}}, "F1": {"rows": []}, "F5": {"rows": []}, "F6": {"rows": []},
            "F7": {"rows": list(f7)},
            "cells": [{"tf": "H1", "kind": k, "cell": c} for k, c in cells]}


def test_gate_needs_both_blocks():
    assert select_candidates_c2(_summary([("B1_TOUCH", _cell(lo_b=-0.01))]), P_H1) == []
    got = select_candidates_c2(_summary([("B1_TOUCH", _cell())]), P_H1)
    assert [c["slot"] for c in got] == ["C"] and got[0]["kinds"] == ["B1_TOUCH"]
    for bad in (_cell(n=99), _cell(exp_r_x2=-0.01), _cell(exp_r_swap=-0.01)):
        assert select_candidates_c2(_summary([("B1_TOUCH", bad)]), P_H1) == []


def test_concentration_blocks_candidate():
    warned = _cell(warnings=[{"axis": "block_a", "bucket": "202503", "share": 0.7, "kind": "PNL"}])
    assert select_candidates_c2(_summary([("B1_TOUCH", warned)]), P_H1) == []


def test_max_three_and_legacy_excluded():
    cells = [(f"K{i}", _cell(lo_a=0.02 + i / 1000)) for i in range(10)]
    cells.append(("LEGACY_VOTE", _cell(lo_a=0.9)))
    f7 = [{"tf": "H1", "verdict": "支持", "lo_a": 0.05, "cell1": _cell(), "name_ja": "x",
           "col": "f_x", "filters": [{"col": "f_x", "op": "==", "value": 1}]}]
    summary = _summary(cells, f7)
    summary["slot_a"]["H1"] = {str(g): _cell() for g in (2, 3, 4, 5)}
    got = select_candidates_c2(summary, P_H1)
    assert len(got) == 3 and [c["slot"] for c in got] == ["A", "B", "C"]
    assert got[2]["kinds"] == ["K9"]


def _manifest_only(state):
    directory = state / "discovery"
    directory.mkdir(parents=True)
    prov = make_provenance("P_H1", "DISCOVERY", [], _ROOT_HASH, repo_root=state, sha="test")
    write_manifest(directory, prov, ())


def test_no_candidate_log_idempotent(tmp_path):
    _manifest_only(tmp_path)
    for _ in range(3):
        assert run_validation_c2(tmp_path, P_H1, [])["results"] == []
    assert len(read_log(tmp_path)) == 1
    assert not (tmp_path / "validation").exists()


def test_validation_once(tmp_path):
    state = tmp_path / "p_h1"
    shutil.copytree(built_h1(), state)
    profile = small_p_h1()
    build_small(state / "validation", split="VALIDATION")
    cand = [{"slot": "C", "desc_ja": "H1: B1_TOUCH", "tf": "H1", "kinds": ["B1_TOUCH"],
             "exit_id": "X_H20_20", "cost_tag": "x1", "filters": [], "discovery": {}}]
    out = run_validation_c2(state, profile, cand)
    assert out["results"][0]["cell"]["n"] > 0
    with pytest.raises(ValidationAlreadyRun, match="--force-revalidate"):
        run_validation_c2(state, profile, cand)
    run_validation_c2(state, profile, cand, force=True)
    assert [r["result"] for r in read_log(state)] == ["RUN", "RUN"]


def test_verdicts():
    def v(**kw):
        return verdict_validation_c2(_cell(**kw))

    assert v(n=29) == "件数不足"
    assert v(lo_a=0.1, lo_b=0.1) == "検証期間でも正"
    assert v(lo_b=-0.1) == "向きは同じ・未確定"
    assert v(exp_r=-0.1, lo_a=-0.2, lo_b=-0.2) == "再現せず"
