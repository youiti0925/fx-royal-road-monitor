"""第 2 周の入口 (CYCLE2_PLAN 3.8・3.9)。"""

import shutil
import subprocess
from pathlib import Path

from fx_monitor.research.c2.prereg_c2 import PREREG_DIR
from fx_monitor.tools import research2_build

ROOT = Path(__file__).resolve().parents[2]


def _git(repo, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                   cwd=repo, check=True, capture_output=True)


def test_build_refuses_dirty_prereg(tmp_path, capsys):
    shutil.copytree(ROOT / PREREG_DIR, tmp_path / PREREG_DIR)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("A = 1\n", encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", PREREG_DIR, "src")
    _git(tmp_path, "commit", "-qm", "init")
    with open(tmp_path / PREREG_DIR / "cost_c2.json", "a", encoding="utf-8") as f:
        f.write(" ")
    code = research2_build.main(["--profile", "P_H1", "--split", "DISCOVERY",
                                 "--repo-root", str(tmp_path)])
    assert code == 2
    assert "cost_c2.json" in capsys.readouterr().out
    assert not (tmp_path / "research_state/c2/p_h1").exists()


def test_validation_refused_without_candidates(tmp_path, capsys):
    code = research2_build.main(["--profile", "P_H1", "--split", "VALIDATION",
                                 "--state", str(tmp_path)])
    assert code == 2
    assert "候補がないので検証期間は開けません" in capsys.readouterr().out


def test_lockbox_not_a_choice():
    assert research2_build.main(["--profile", "P_H1", "--split", "LOCKBOX"]) == 2
