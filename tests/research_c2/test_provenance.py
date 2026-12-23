"""出どころの記録と照合 (CYCLE2_PLAN 1.3)。"""

import json

import pytest

from fx_monitor.research.c2.provenance import (
    ProvenanceError,
    append_jsonl_once,
    load_run,
    make_provenance,
    provenance_line,
    stamp,
    write_manifest,
)


def _prov(tmp_path, sha="abc", profile="P_M5"):
    src = tmp_path / "input.csv"
    src.write_text("x\n1\n", encoding="utf-8")
    return make_provenance(profile, "DISCOVERY", [src], "h" * 64, repo_root=tmp_path, sha=sha)


def _run(tmp_path, profile="P_M5", listed=("table.csv", "summary.json")):
    prov = _prov(tmp_path, profile=profile)
    out = tmp_path / "out"
    out.mkdir()
    (out / "table.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(stamp({"n": 1}, prov)), encoding="utf-8")
    write_manifest(out, prov, list(listed))
    return out, prov


def test_run_id_deterministic(tmp_path):
    a, b = _prov(tmp_path), _prov(tmp_path)
    assert a.run_id == b.run_id and len(a.run_id) == 16
    assert _prov(tmp_path, sha="abd").run_id != a.run_id
    assert a.run_id in provenance_line(a)


def test_load_run_requires_manifest(tmp_path):
    with pytest.raises(ProvenanceError, match="manifest"):
        load_run(tmp_path, profile_id="P_M5", split="DISCOVERY")


def test_load_run_detects_changed_file(tmp_path):
    out, prov = _run(tmp_path)
    assert load_run(out, profile_id="P_M5", split="DISCOVERY")["_provenance"]["run_id"] \
        == prov.run_id
    with open(out / "table.csv", "ab") as f:
        f.write(b"x")
    with pytest.raises(ProvenanceError, match="table.csv"):
        load_run(out, profile_id="P_M5", split="DISCOVERY")


def test_load_run_schema_and_profile_mismatch(tmp_path):
    out, _ = _run(tmp_path, profile="P_H1")
    with pytest.raises(ProvenanceError, match="profile_id"):
        load_run(out, profile_id="P_M5", split="DISCOVERY")
    with pytest.raises(ProvenanceError, match="split"):
        load_run(out, profile_id="P_H1", split="VALIDATION")
    path = out / "manifest.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"c2.1"', '"c2.0"'),
                    encoding="utf-8")
    with pytest.raises(ProvenanceError, match="schema_version"):
        load_run(out, profile_id="P_H1", split="DISCOVERY")


def test_load_run_run_id_mismatch(tmp_path):
    # summary.json を files に入れない: ハッシュの検査ではなく run_id の検査に当てる
    out, _ = _run(tmp_path, listed=("table.csv",))
    path = out / "summary.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["_provenance"]["run_id"] = "0" * 16
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ProvenanceError, match="run_id"):
        load_run(out, profile_id="P_M5", split="DISCOVERY")


def test_append_jsonl_once(tmp_path):
    path = tmp_path / "log" / "v.jsonl"
    keys = ("profile_id", "result")
    rec = {"profile_id": "P_M5", "result": "NO_CANDIDATE", "run_id": "1"}
    assert [append_jsonl_once(path, {**rec, "run_id": str(i)}, keys) for i in range(3)] \
        == [True, False, False]
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1
    assert append_jsonl_once(path, {**rec, "profile_id": "P_H1"}, keys)
    assert len(path.read_text(encoding="utf-8").splitlines()) == 2
