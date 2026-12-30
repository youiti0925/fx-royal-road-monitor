import importlib.util
import subprocess
from pathlib import Path

spec = importlib.util.spec_from_file_location("handoff_gate", Path(__file__).resolve().parents[1] / "scripts/handoff_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def run(root, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *a], cwd=root, check=True, capture_output=True)


def save(root, name, text):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    run(root, "add", "-A")
    run(root, "commit", "-m", name)


def test_stops_when_handoff_is_older_or_unpushed(tmp_path):
    remote, work = tmp_path / "r.git", tmp_path / "w"
    remote.mkdir()
    work.mkdir()
    run(remote, "init", "--bare")
    run(work, "init", "-b", "x")
    run(work, "remote", "add", "origin", str(remote))
    save(work, gate.HANDOFF, "1")
    run(work, "push", "-u", "origin", "x")
    assert gate.problems(work) == []
    save(work, gate.WATCHED[0], "1")
    assert len(gate.problems(work)) == 2
    run(work, "push")
    assert len(gate.problems(work)) == 1
    save(work, gate.HANDOFF, "2")
    run(work, "push")
    assert gate.problems(work) == []


def test_registered_as_stop_hook():
    assert "handoff_gate.py" in (Path(__file__).resolve().parents[1] / ".claude/settings.json").read_text()
