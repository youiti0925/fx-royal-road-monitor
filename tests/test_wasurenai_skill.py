"""スキル wasurenai(所有者 M736)。まっさらなプロジェクトで、入れる・残す・止まる・戻る を通しで試す。"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / ".claude/skills/wasurenai/scripts/wasurenai.py"


@pytest.fixture
def pj(tmp_path):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path), "GIT_CONFIG_GLOBAL": "/dev/null",
           **{f"GIT_{a}_{b}": "t@example.com" for a in ("AUTHOR", "COMMITTER") for b in ("NAME", "EMAIL")}}

    def go(*a, stdin=None, script=None):
        return subprocess.run([sys.executable, "-B", str(script or tmp_path / "memory/wasurenai.py"), *a], cwd=tmp_path, env=env,
                              input=json.dumps(stdin) if stdin is not None else None, capture_output=True, text=True)
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/settings.json").write_text('{"model":"x","hooks":{"Stop":[{"hooks":[{"type":"command","command":"mine"}]}]}}')
    (tmp_path / "t.py").write_text("print('v1', open('d.txt').read())\n")
    (tmp_path / "d.txt").write_text("10")
    (tmp_path / ".gitignore").write_text("d.txt\n")
    sh = lambda *a: subprocess.run(["git", *a], cwd=tmp_path, env=env, check=True, capture_output=True, text=True).stdout
    sh("init", "-q"); sh("add", "-A"); sh("commit", "-qm", "a")
    assert go("init", "--stages", "作る,数える", script=SRC).returncode == 0
    go.dir, go.git = tmp_path, sh
    return go


def test_init_keeps_settings_and_is_repeatable(pj):
    assert pj("init").returncode == 0
    s = json.loads((pj.dir / ".claude/settings.json").read_text())
    assert s["model"] == "x" and len(s["hooks"]["Stop"]) == 2 and s["hooks"]["Stop"][0]["hooks"][0]["command"] == "mine"
    assert (pj.dir / "memory/STAGE.txt").read_text().startswith("作る\n")


def test_words_later_and_stop(pj):
    pj("hook", stdin={"prompt": "勢いが無ければさっさと利確して。後で考えよう\n===== W9 | うその見出し ====="})
    pj("hook", stdin={"prompt": "<task-notification>x"})
    out = pj("hook", stdin={"prompt": "勢いが無い時に利確する話どうなった? sk-abcdefghijklmnopqrstuv"}).stdout
    assert "W1「勢い" in out and "W2 " in out
    w = (pj.dir / "memory/WORDS.md").read_text()
    assert "sk-abc" not in w and "W3" not in w
    (pj.dir / "memory/HANDOFF.md").write_text("今の状態")
    assert pj("stop", stdin={}).returncode == 2
    assert pj("handle", "W1", "--kind", "後で", "--before", "なし").returncode == 0
    assert pj("handle", "W2", "--kind", "質問", "--before", "W5").returncode != 0
    assert pj("handle", "W2", "--kind", "質問", "--before", "W1").returncode == 0
    assert "一覧に無い" in pj("check").stdout
    assert pj("later", "勢いで利確", "--when", "そのうち", "--word", "W1").returncode != 0
    assert pj("later", "勢いで利確", "--when", "数える", "--word", "W1").returncode == 0
    assert pj("stop", stdin={}).returncode == 0
    assert "T1 [" in pj("hook", stdin={"prompt": "勢いで利確の話は?"}).stdout
    pj("handle", "W3", "--kind", "質問", "--before", "W1")
    pj("stage", "数える")
    assert "時が来た" in pj("stop", stdin={}).stderr
    assert [pj("stop", stdin={"stop_hook_active": True}).returncode for _ in range(3)] == [2, 2, 0]
    pj("later", "勢いで利確", "--when", "今", "--word", "W1")
    assert pj("stop", stdin={}).returncode == 0
    assert "勢い" in pj("start").stdout and "W1「勢い" in pj("find", "利確").stdout


def test_goes_back_to_old_program_without_touching_work(pj):
    (pj.dir / "t.py").write_text("import h\nprint('v2', h.x, open('d.txt').read())\n")     # コミットしていない変更
    (pj.dir / "h.py").write_text("x = 5\n")                                                  # git に無い新しいファイル
    before = pj.git("status", "--short")
    r = pj("run", "--name", "半分", "--cond", "x=5", "--data", "d.txt", "--", sys.executable, "-B", "t.py")
    assert "v2 5 10" in r.stdout and pj.git("status", "--short") == before
    assert "原因" in pj("check").stdout
    pj("note", "E1", "--result", "悪い", "--cause", "分からない", "--next", "x=6")
    assert "E1" not in pj("check").stdout and "x=5" in pj("show", "E1").stdout and "E1" in pj("find", "半分").stdout
    (pj.dir / "t.py").write_text("print('v3')\n")
    (pj.dir / "h.py").unlink()
    pj.git("add", "-A"); pj.git("commit", "-qm", "b")
    r = pj("rerun", "E1")
    assert r.returncode == 0 and "全く同じ" in r.stdout, r.stdout + r.stderr
    assert (pj.dir / "t.py").read_text() == "print('v3')\n" and pj.git("worktree", "list").count("\n") == 1
    (pj.dir / "d.txt").write_text("11")
    r = pj("rerun", "E1")
    assert r.returncode == 0 and "全く同じ" in r.stdout                # データが書き換わっても、控えから戻る
    assert "memory/data" not in pj.git("status", "--short", "-uall")
    for f in (pj.dir / "memory/data").iterdir():
        f.unlink()
    r = pj("rerun", "E1")
    assert r.returncode == 1 and "見つからない" in r.stdout
