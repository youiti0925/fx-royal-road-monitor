import json
import shutil

from fx_monitor.execution.rules import (BUILTIN_RULES, allowed_range, is_validated, load_rule,
                                        rule_matches)
from fx_monitor.research.c2.profiles import P_H1, P_M5
from fx_monitor.research.c2.provenance import Provenance, write_manifest
from fx_monitor.research.triggers import Trigger
from tests.helpers.c2 import built_h1


def _trig(**kw):
    args = dict(id="a", kind="LB1_TOUCH", tf="H1", k=1, t_close_k=1, side="LONG",
                source="REAL", object_id="o", family="f", level_type="l", origin="g",
                level_price=1.0, stop=0.9, atr_pips=10.0, timeout_t=2, dup_of=None, attrs=())
    args.update(kw)
    return Trigger(**args)


def test_rule_matches_representative_and_filter():
    rule = BUILTIN_RULES["PR_LINE_TOUCH_HTF_H1"]
    assert rule_matches(rule, _trig(), {"f_htf2_all": 1})
    assert not rule_matches(rule, _trig(), {"f_htf2_all": 0})
    assert not rule_matches(rule, _trig(), {"f_htf2_all": None})
    assert not rule_matches(rule, _trig(dup_of="x"), {"f_htf2_all": 1})
    assert not rule_matches(rule, _trig(source="PLACEBO"), {"f_htf2_all": 1})


def test_allowed_range_never_includes_lockbox():
    rule = BUILTIN_RULES["PR_LEVEL_RETEST_H1"]
    for validated in (False, True):
        assert allowed_range(rule, P_H1, validated)[1] == P_H1.t_validation_start
    other = load_rule("PR_LEVEL_RETEST_H1")
    cand = type(other)("candidate:P_H1:A", "P_H1", "H1", ("LB1_TOUCH",))
    assert allowed_range(cand, P_H1, False)[1] == P_H1.t_validation_start
    assert allowed_range(cand, P_H1, True)[1] == P_H1.t_lockbox_start
    assert allowed_range(cand, P_M5, True)[1] == P_M5.t_data_end


def test_candidate_rule_loads_and_needs_validation_record(tmp_path):
    state = tmp_path / "p_h1"
    shutil.copytree(built_h1() / "discovery", state / "discovery")
    directory = state / "discovery"
    path = directory / "candidates.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["candidates"] = [{"slot": "A", "desc_ja": "試験用", "tf": "H1", "kinds": "ALL",
                           "exit_id": "X_H20_20", "cost_tag": "x1",
                           "filters": [{"col": "c2_groups_tech", "op": ">=", "value": 2}]}]
    path.write_text(json.dumps(data), encoding="utf-8")
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    p = manifest["_provenance"]
    prov = Provenance(**{**p, "inputs": tuple(tuple(x) for x in p["inputs"])})
    write_manifest(directory, prov, list(manifest["files"]))
    rule = load_rule("candidate:P_H1:A", tmp_path)
    assert rule.filt == ("c2_groups_tech", ">=", 2) and "LEGACY_VOTE" not in rule.kinds
    assert is_validated(rule, tmp_path) is False
