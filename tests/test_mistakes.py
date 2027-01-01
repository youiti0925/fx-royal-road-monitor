"""失敗の一覧(docs/research/MISTAKES.csv)の書き忘れを止める(所有者 M746)。コミットの前に動く。"""
import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("mistakes", ROOT / "scripts/mistakes.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)
GOOD = dict(id="F1", date="2027-01-01", route="王道", kind="もうけの数え方", what="利確を飛び越えた足を始値で数えた", effect="良く見えた(9 回)", found_by="AIの別の計算",
            cause="文を見ずに書いた", fix="利確の値段で数える", guard="scripts/x.py", ref="FIX 288", quote="得を多く見ていた")


def make(tmp, row=None, history="## 288. 直し\n- 間違いを直した。失敗の一覧: F1\n"):
    (tmp / "docs/research").mkdir(parents=True); (tmp / "scripts").mkdir(); (tmp / "scripts/x.py").write_text("")
    with (tmp / M.LIST).open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, M.COLS); w.writeheader(); w.writerow(dict(GOOD, **(row or {})))
    (tmp / M.HISTORY).write_text(history, encoding="utf-8")
    return tmp


def test_the_real_list_is_complete():
    assert M.problems(ROOT) == []


def test_good_list_passes(tmp_path):
    assert M.problems(make(tmp_path)) == []


def test_empty_column_is_caught(tmp_path):
    assert any("cause が空" in p for p in M.problems(make(tmp_path, {"cause": ""})))


def test_guard_that_does_not_exist_is_caught(tmp_path):
    assert any("止める物" in p for p in M.problems(make(tmp_path, {"guard": "tests/nai.py"})))


def test_fix_history_that_mentions_a_mistake_needs_a_row(tmp_path):
    assert any("直しの記録 288" in p for p in M.problems(make(tmp_path, history="## 288. 直し\n- 間違いを直した。\n")))


def test_link_to_a_row_that_does_not_exist_is_caught(tmp_path):
    assert any("F9 が一覧に無い" in p for p in M.problems(make(tmp_path, history="## 288. 直し\n- 間違い。失敗の一覧: F9\n")))


def test_old_sections_are_not_forced(tmp_path):
    assert M.problems(make(tmp_path, history="## 12. 直し\n- 間違いを直した。\n")) == []


def test_hook_shows_near_mistakes_and_never_blocks():
    r = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/mistakes.py"), "hook"], input=json.dumps({"tool_input": {"message": "利確の値段を始値で数える道具を直す"}}), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0 and "前にあった近い失敗" in json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
    r = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/mistakes.py"), "hook"], input="こわれた文", capture_output=True, text=True, timeout=30)
    assert r.returncode == 0


def test_add_gives_the_next_number_and_refuses_empty(tmp_path):
    make(tmp_path)
    full = [f"{k}={v}" for k, v in GOOD.items() if k not in ("id", "date")]
    assert M.add(full, tmp_path) == 0 and M.rows(tmp_path)[-1]["id"] == "F002" and M.problems(tmp_path) == []
    assert M.add([x for x in full if not x.startswith("cause=")], tmp_path) == 1 and len(M.rows(tmp_path)) == 2


def test_hook_is_connected():
    assert "scripts/mistakes.py" in (ROOT / ".claude/settings.json").read_text(encoding="utf-8")
