"""事前登録した分析 (CYCLE2_PLAN 3.4・3.7・3.9)。小さい実データで形と決まりを確かめる (成績は見ない)。"""

import json

from fx_monitor.research.c2.analysis_c2 import finish_family, run_discovery_c2
from tests.helpers.c2 import build_small, built_h1, small_p_h1


def _summary():
    return json.loads((built_h1() / "discovery" / "summary.json").read_text(encoding="utf-8"))


def test_summary_has_8_families_and_mde():
    s = _summary()
    for i in range(1, 9):
        fam = s[f"F{i}"]
        assert fam["rows"], i
        assert fam["mde"] is None or {"m", "alpha", "mde_min"} <= set(fam["mde"])
    for key in ("profile_id", "funnel", "cells", "exploratory", "gates", "concentration",
                "coverage", "uneval_rate"):
        assert key in s


def test_f1_unmeasurable_not_counted():
    fam = _summary()["F1"]
    unmeasurable = [r for r in fam["rows"] if r["status"] == "UNMEASURABLE"]
    assert unmeasurable
    assert all(r["bh"] is None and r["p"] is None and r["verdict"] == "測定不能"
               for r in unmeasurable)
    assert fam["m"] == sum(1 for r in fam["rows"] if r["status"] == "OK")


def test_f7_sorted_and_stratified():
    rows = _summary()["F7"]["rows"]
    lows = [r["lo_a"] for r in rows]
    known = [x for x in lows if x is not None]
    assert known and known == sorted(known, reverse=True)
    assert lows[:len(known)] == known
    assert all({"sign_agree", "lift_long", "lift_short"} <= set(r) for r in rows)


def test_f6_only_covered_rows(tmp_path):
    empty = tmp_path / "owner"
    empty.mkdir()
    state = tmp_path / "p_h1"
    build_small(state / "discovery", owner=empty)
    s = run_discovery_c2(state, small_p_h1())
    assert all(r["verdict"] == "測定不能" and r["p"] is None for r in s["F6"]["rows"])
    assert s["coverage"]["share_of_trigger_rows"] == 0.0


def test_f4_has_placebo_slope():
    row = _summary()["F4"]["rows"][0]
    assert "slope" in row and "slope_placebo" in row
    assert row["slope"] is not None and row["slope_placebo"] is not None


def _row(diff, n1, n0, p=0.001):
    return {"diff": diff, "n1": n1, "n0": n0, "p": p, "lo_a": diff - 0.1, "hi_a": diff + 0.1}


def test_support_needs_bh_and_100():
    fam = finish_family([_row(0.2, 99, 200), _row(0.2, 100, 100), _row(-0.2, 100, 100),
                         _row(0.2, 100, 100, p=0.9), _row(0.2, 29, 100, p=None)])
    assert [r["verdict"] for r in fam["rows"]] == ["不支持", "支持", "不支持", "不支持", "件数不足"]
    assert fam["m"] == 4 and fam["n_supported"] == 1


def test_summary_stamped():
    directory = built_h1() / "discovery"
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    assert _summary()["_provenance"]["run_id"] == manifest["_provenance"]["run_id"]
    assert {"summary.json", "candidates.json"} <= set(manifest["files"])
    assert "coverage" in manifest and "quality" in manifest and "n_triggers" in manifest
