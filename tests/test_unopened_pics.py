"""開いていない絵の数え方(所有者 M676・M742)。王道の絵も数える。入った後の絵は別に数える。"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_counts_royal_road_pictures(tmp_path):
    sp = importlib.util.spec_from_file_location("up", ROOT / "scripts/unopened_pics.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    d = tmp_path / "docs/research/v7_scenes/step_zz"; d.mkdir(parents=True)
    for n in ("A_1.png", "A_2.png", "A_3_after.png"):
        (d / n).write_bytes(b"x")
    t = tmp_path / "research_pdca/v7_scenes/tables"; t.mkdir(parents=True)
    (t / "LOOK_X.csv").write_text("picture,match,note\ndocs/research/v7_scenes/step_zz/A_1.png,yes,見た\n", encoding="utf-8")
    m.R = str(tmp_path) + "/"
    assert m.main() == [("docs/research/v7_scenes/step_zz", 1, 2)] and m.after() == 1


def load(name):
    sp = importlib.util.spec_from_file_location(name, ROOT / f"scripts/{name}.py")
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


def test_redrawn_picture_counts_as_unopened(tmp_path, monkeypatch):
    """見た後に描き替わった絵は「開いていない」に戻る(FIX_HISTORY 250)。"""
    m = load("unopened_pics"); R = str(tmp_path) + "/"
    monkeypatch.setattr(m, "R", R); monkeypatch.setattr(m.pic_seen, "R", R)
    table = tmp_path / "docs/research/PIC_SEEN.csv"; monkeypatch.setattr(m.pic_seen, "TABLE", str(table))
    d = tmp_path / "docs/research/v7_scenes/step_zz"; d.mkdir(parents=True); p = d / "A_1.png"; p.write_bytes(b"old")
    t = tmp_path / "research_pdca/v7_scenes/tables"; t.mkdir(parents=True)
    (t / "LOOK_X.csv").write_text("picture,match,note\ndocs/research/v7_scenes/step_zz/A_1.png,yes,見た\n", encoding="utf-8")
    read = {"tool_name": "Read", "tool_input": {"file_path": str(p)}}
    assert m.pic_seen.hook(read) and m.main() == []
    p.write_bytes(b"new")
    assert m.main() == [("docs/research/v7_scenes/step_zz", 1, 1)]
    assert not m.pic_seen.hook({**read, "agent_id": "a1"}) and len(m.main()) == 1   # 係が開いた分は数えない
    assert m.pic_seen.hook(read) and m.main() == []


def test_hook_is_registered():
    assert "scripts/pic_seen.py" in (ROOT / ".claude/settings.json").read_text(encoding="utf-8")
