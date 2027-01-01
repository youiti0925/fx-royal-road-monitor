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
