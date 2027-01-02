"""事前登録 (CYCLE2_PLAN 1.9)。"""

import hashlib
import json
from pathlib import Path

from fx_monitor.research.c2.prereg_c2 import (
    PREREG_DIR,
    check_prereg,
    prereg_files,
    prereg_hash,
)
from fx_monitor.tools import research2_prereg

ROOT = Path(__file__).resolve().parents[2]
_C1 = {
    "analysis_plan_c1.json": "8aeb60adee746af419f03a98584e3b70b38cbd28a171e2b544e39e20f4914799",
    "candidates_c1.json": "bb559405a6f55b9077cbd4b97f2f60467e64bfc9167827d170639530c37a99ca",
    "cost_c1.json": "5e393781c6e9b10e5cbaaee69eb3bb7f3b922baa2f29e0cf0e7ee6f57c396748",
    "exits_c1.json": "1cf563701c96235915edb5d5cd58b511b4a66e8dd167806dad25cf8c4d1ed100",
    "factors_c1.json": "1cec6363ae5e2d5e5dfc230a87e6834284b725a5cf45245142f553f418f13953",
    "splits_c1.json": "aa88ca5494ec49b59459597ea3418667b75e693e7ead33a5401d57e9920c6cef",
}


def test_prereg_files_match_generators():
    for name, text in prereg_files().items():
        path = ROOT / PREREG_DIR / name
        assert path.exists(), f"事前登録がありません: {name}"
        assert path.read_bytes() == text.encode("utf-8"), name


def test_plan_has_8_families():
    plan = json.loads(prereg_files()["analysis_plan_c2.json"])
    assert [f["id"] for f in plan["families"]] == [f"F{i}" for i in range(1, 9)]
    assert all(f["bh_q"] == 0.10 for f in plan["families"])
    assert plan["max_candidates"] == 3 and plan["min_cell"] == 30


def test_prereg_hash_changes_with_content(tmp_path, capsys):
    assert research2_prereg.main(["--write", "--dir", str(tmp_path)]) == 0
    assert research2_prereg.main(["--check", "--dir", str(tmp_path)]) == 0
    before = prereg_hash(tmp_path)
    path = tmp_path / "cost_c2.json"
    path.write_bytes(path.read_bytes().replace(b"0.5", b"0.6", 1))
    assert prereg_hash(tmp_path) != before
    assert check_prereg(tmp_path) == ["cost_c2.json"]
    assert research2_prereg.main(["--check", "--dir", str(tmp_path)]) == 1


def test_c1_prereg_untouched():
    directory = ROOT / "research_state/c1/prereg"
    found = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.glob("*.json")}
    assert found == _C1


def test_stage2_prereg_files():
    files = prereg_files()
    assert len(files) == 7
    for name in ("params_c2.json", "registry_c2.json"):
        assert (ROOT / PREREG_DIR / name).read_bytes() == files[name].encode("utf-8"), name
