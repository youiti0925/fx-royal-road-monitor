import json

from fx_monitor.research.analysis import run_discovery
from fx_monitor.research.report import render_report
from fx_monitor.research.table import file_sha256
from tests.helpers.research_small import build_small

FILES = ("triggers.csv.gz", "outcomes.csv.gz", "baseline.csv", "manifest.json")


def test_two_builds_identical_hashes(small_state, tmp_path):
    first = small_state[0]
    build_small(tmp_path)
    for name in FILES:
        assert file_sha256(tmp_path / "discovery" / name) == file_sha256(first / "discovery" / name)
    run_discovery(tmp_path)
    assert render_report(tmp_path) == render_report(first)


def test_manifest_has_no_wall_clock(small_state):
    manifest = json.loads((small_state[0] / "discovery/manifest.json").read_text(encoding="utf-8"))

    def keys(x):
        if isinstance(x, dict):
            for k, v in x.items():
                yield k
                yield from keys(v)

    banned = {"time", "timestamp", "created_at", "generated_at", "date", "elapsed", "duration",
              "seconds", "host", "hostname", "path", "cwd"}
    names = list(keys(manifest))
    assert not banned & {k.lower() for k in names}
    assert not any(k.startswith("/") for k in names)
    assert str(small_state[0]) not in json.dumps(manifest)
