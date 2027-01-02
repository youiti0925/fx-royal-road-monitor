"""所有者の返事の後に、見せた紙・表・指紋の控えが替わっていたら、数える前に止まるか(FIX 393)。作り物の置き場だけを使う。"""
import importlib.util
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "research_pdca/v7_scenes/code"


def load(name, path):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


@pytest.fixture
def room(tmp_path, monkeypatch):
    """royal_count.py の shown() だけを取り出し、作り物の git の中で動かす(門を通さずに本体は読めない)。"""
    src = (CODE / "royal_count.py").read_text(encoding="utf-8")
    body = re.search(r"(?ms)^def shown\(.*?(?=^\S)", src).group(0)
    assert re.search(r"(?ms)^def gates\(.*?^    shown\(\)$.*?^def ", src)
    pack = load("okpack_for_test", CODE / "step_ok_pack.py")
    study = tmp_path / "oudo1"
    study.mkdir()
    lines = [f"- {n}: {pack.sha16(pack.DRAFT / n)}" for n in pack.PAPERS + pack.TABLES]
    lines += [f"- {n}: {pack.sha16(pack.TABDIR / n)}" for n in pack.TABLE_NAMES]
    (study / "DESIGN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    git = lambda *a, **k: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *a], cwd=tmp_path, check=True, **k)
    import os
    env = {**os.environ, "GIT_COMMITTER_DATE": "2027-01-02T10:00:00Z", "GIT_AUTHOR_DATE": "2027-01-02T10:00:00Z"}
    git("init", "-q"); git("add", "-A"); git("commit", "-qm", "x", env=env)
    ns = dict(ROOT=tmp_path, FOLDER=CODE.parent, STUDY=study, Path=Path, importlib=importlib, sys=sys)
    exec(body, ns)

    def run(said="2027-01-02T11:00:00Z"):
        (study / "OWNER_APPROVAL.md").write_text(f"timestamp: {said}\n", encoding="utf-8")
        ns["shown"]()
    return types.SimpleNamespace(run=run, design=study / "DESIGN.md")


def test_same_passes(room):
    room.run()


def test_reply_before_commit_stops(room):
    with pytest.raises(SystemExit):
        room.run("2027-01-02T09:00:00Z")


def test_changed_fingerprint_stops(room):
    text = room.design.read_text(encoding="utf-8")
    room.design.write_text(re.sub(r": [0-9a-f]{16}", ": " + "0" * 16, text, count=1), encoding="utf-8")
    with pytest.raises(SystemExit):
        room.run()


def test_design_rewritten_after_reply_stops(room):
    room.design.write_text(room.design.read_text(encoding="utf-8") + "足した行\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="返事より前"):
        room.run()
